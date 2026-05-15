from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
STATE_DIR = PROJECT_ROOT / ".freecad-state"
DEFAULT_MODEL_TYPE = "package_box"
DEFAULT_MODEL_NAME = "package_box"
DEFAULT_PARAMETERS = {
    "base_length": 20.0,
    "base_width": 20.0,
    "base_height": 5.0,
    "boss_length": 10.0,
    "boss_width": 10.0,
    "boss_height": 5.0,
    "top_round_radius": 2.0,
    "center_cut_length": 7.0,
    "center_cut_width": 7.0,
    "center_cut_depth": 7.0,
    "corner_hole_radius": 1.0,
    "corner_hole_offset_x": 1.5,
    "corner_hole_offset_y": 1.5,
    "corner_hole_depth": 5.0,
    "lid_length": 20.0,
    "lid_width": 20.0,
    "lid_height": 2.0,
}


@dataclass
class OutputOptions:
    root_dir: str = "output"
    use_timestamp_subdir: bool = True


@dataclass
class BuildConfig:
    model_type: str
    model_name: str
    preview: bool
    output: OutputOptions
    parameters: dict[str, float]


@dataclass
class BuildResult:
    output_dir: Path
    fcstd_path: Path
    step_path: Path
    preview_requested: bool
    preview_opened: bool


def _candidate_homes() -> list[Path]:
    return [PROJECT_ROOT / "freecad"]


def resolve_freecad_home(explicit: str | None = None) -> Path:
    if explicit:
        path = Path(explicit).expanduser().resolve()
        if (path / "bin" / "FreeCAD.pyd").exists():
            return path
        raise FileNotFoundError(f"FreeCAD home not found or incomplete at {path}")

    env_path = os.environ.get("FREECAD_HOME")
    if env_path:
        path = Path(env_path).expanduser().resolve()
        if (path / "bin" / "FreeCAD.pyd").exists():
            return path
        raise FileNotFoundError(f"FREECAD_HOME points to an invalid FreeCAD home: {path}")

    for candidate in _candidate_homes():
        if (candidate / "bin" / "FreeCAD.pyd").exists():
            return candidate

    raise FileNotFoundError(
        "Could not locate FreeCAD. Put portable FreeCAD under "
        f"{PROJECT_ROOT / 'freecad'} or set FREECAD_HOME."
    )


def resolve_freecad_gui(freecad_home: Path) -> Path | None:
    candidates = [freecad_home / "FreeCAD.exe", freecad_home / "bin" / "FreeCAD.exe"]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def load_config(config_path: Path) -> BuildConfig:
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    model_type = raw.get("model_type", DEFAULT_MODEL_TYPE)
    if model_type != DEFAULT_MODEL_TYPE:
        raise ValueError(f"Unsupported model_type: {model_type}")

    model_name = raw.get("model_name", DEFAULT_MODEL_NAME)
    preview = bool(raw.get("preview", os.name == "nt"))

    raw_output = raw.get("output", {})
    output = OutputOptions(
        root_dir=str(raw_output.get("root_dir", "output")),
        use_timestamp_subdir=bool(raw_output.get("use_timestamp_subdir", True)),
    )

    raw_params = raw.get("parameters", {})
    parameters = {key: float(raw_params.get(key, default)) for key, default in DEFAULT_PARAMETERS.items()}
    return BuildConfig(
        model_type=model_type,
        model_name=model_name,
        preview=preview,
        output=output,
        parameters=parameters,
    )


def build_output_dir(config: BuildConfig) -> Path:
    root_dir = Path(config.output.root_dir)
    if not root_dir.is_absolute():
        root_dir = PROJECT_ROOT / root_dir
    if config.output.use_timestamp_subdir:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return root_dir / f"{config.model_name}_{stamp}"
    return root_dir


def normalized_config_dict(config: BuildConfig, output_dir: Path) -> dict[str, object]:
    return {
        "model_type": config.model_type,
        "model_name": config.model_name,
        "preview": config.preview,
        "output": {
            "root_dir": config.output.root_dir,
            "use_timestamp_subdir": config.output.use_timestamp_subdir,
            "resolved_output_dir": str(output_dir),
        },
        "parameters": config.parameters,
    }


def _freecad_payload(config: BuildConfig) -> dict[str, object]:
    return {
        "model_type": config.model_type,
        "model_name": config.model_name,
        "parameters": config.parameters,
    }


def run_freecad_script(
    freecad_home: Path,
    script_path: Path,
    *,
    config: BuildConfig,
    output_dir: Path,
) -> subprocess.CompletedProcess[str]:
    output_dir.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["FREECAD_CONFIG_JSON"] = json.dumps(_freecad_payload(config))
    env["FREECAD_OUTPUT_DIR"] = str(output_dir)
    env["FREECAD_HOME"] = str(freecad_home)
    env["HOME"] = str(STATE_DIR)
    env["USERPROFILE"] = str(STATE_DIR)
    env["APPDATA"] = str(STATE_DIR / "AppData" / "Roaming")
    env["LOCALAPPDATA"] = str(STATE_DIR / "AppData" / "Local")

    bin_dir = freecad_home / "bin"
    mod_dir = freecad_home / "Mod"
    python_paths = [str(bin_dir), str(mod_dir)]
    existing_pythonpath = env.get("PYTHONPATH")
    if existing_pythonpath:
        python_paths.append(existing_pythonpath)
    env["PYTHONPATH"] = os.pathsep.join(python_paths)
    env["PATH"] = os.pathsep.join([str(bin_dir), env.get("PATH", "")])

    for path in [STATE_DIR, Path(env["APPDATA"]), Path(env["LOCALAPPDATA"])]:
        path.mkdir(parents=True, exist_ok=True)

    return subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(PROJECT_ROOT),
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )


def maybe_open_preview(freecad_home: Path, fcstd_path: Path, preview: bool) -> bool:
    if not preview or os.name != "nt":
        return False
    freecad_gui = resolve_freecad_gui(freecad_home)
    if freecad_gui is None or not fcstd_path.exists():
        return False
    subprocess.Popen([str(freecad_gui), str(fcstd_path)])
    return True


def generate_from_config(
    config_path: Path,
    *,
    freecad_home_arg: str | None = None,
    preview_override: bool | None = None,
) -> BuildResult:
    config = load_config(config_path)
    if preview_override is not None:
        config.preview = preview_override

    freecad_home = resolve_freecad_home(freecad_home_arg)
    output_dir = build_output_dir(config)
    output_dir.mkdir(parents=True, exist_ok=True)

    script_path = PROJECT_ROOT / "scripts" / "freecad_make_box.py"
    result = run_freecad_script(
        freecad_home,
        script_path,
        config=config,
        output_dir=output_dir,
    )
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    if result.returncode != 0:
        raise RuntimeError(f"FreeCAD generation failed with exit code {result.returncode}")

    fcstd_path = output_dir / f"{config.model_name}.FCStd"
    step_path = output_dir / f"{config.model_name}.step"

    normalized = normalized_config_dict(config, output_dir)
    (output_dir / "input.json").write_text(
        json.dumps(normalized, indent=2, ensure_ascii=True),
        encoding="utf-8",
    )

    preview_opened = maybe_open_preview(freecad_home, fcstd_path, config.preview)
    summary = {
        "model_name": config.model_name,
        "model_type": config.model_type,
        "output_dir": str(output_dir),
        "fcstd_path": str(fcstd_path),
        "step_path": str(step_path),
        "preview_requested": config.preview,
        "preview_opened": preview_opened,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }
    (output_dir / "run_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=True),
        encoding="utf-8",
    )

    return BuildResult(
        output_dir=output_dir,
        fcstd_path=fcstd_path,
        step_path=step_path,
        preview_requested=config.preview,
        preview_opened=preview_opened,
    )

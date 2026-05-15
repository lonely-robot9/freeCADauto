from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from freecad_automation.runner import generate_from_config


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate a FreeCAD package model from JSON config.")
    parser.add_argument("--config", default=str(PROJECT_ROOT / "configs" / "package_box.default.json"))
    parser.add_argument("--freecad-home", default=None)
    parser.add_argument("--preview", dest="preview", action="store_true")
    parser.add_argument("--no-preview", dest="preview", action="store_false")
    parser.set_defaults(preview=None)
    args = parser.parse_args()

    result = generate_from_config(
        Path(args.config).resolve(),
        freecad_home_arg=args.freecad_home,
        preview_override=args.preview,
    )
    print(f"Output directory: {result.output_dir}")
    raise SystemExit(0)

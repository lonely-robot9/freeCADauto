# FreeCAD Automation

This project generates a parameterized package model with FreeCAD while using
`uv` to manage the outer Python environment. The current workflow is designed
for Windows development with a portable FreeCAD bundle and is structured so it
can later be migrated to a Linux VM with minimal script changes.

## Features

- JSON-driven model parameters
- FreeCAD-based parametric package generation
- Automatic `FCStd` and `STEP` export
- Per-run output directories for reproducibility
- Resolved config snapshot and run summary for each build
- Optional automatic preview on Windows after generation

## Project layout

- `configs/package_box.default.json`: default package model configuration
- `scripts/build_box.py`: CLI entrypoint that reads JSON config
- `scripts/freecad_make_box.py`: FreeCAD-side geometry script
- `src/freecad_automation/runner.py`: config loading, output management, and FreeCAD launch
- `output/`: generated model folders
- `freecad/`: local portable FreeCAD bundle, intentionally not committed

## Requirements

- Windows with PowerShell for the current local workflow
- `uv`
- Python `3.11`
- A portable FreeCAD build extracted under `freecad/`, or `FREECAD_HOME` pointing to one

## Quick start

```powershell
$env:UV_CACHE_DIR = "$PWD\.uv-cache"
$env:TEMP = "$PWD\.tmp"
$env:TMP = "$PWD\.tmp"
uv venv --python 3.11
uv run python .\scripts\build_box.py --config .\configs\package_box.default.json
```

The command creates a timestamped output folder under `output/` containing:

- `package_box.FCStd`
- `package_box.step`
- `input.json`
- `run_summary.json`

## Default package model

The default configuration builds:

- a `20 x 20 x 5 cm` base body
- a centered `10 x 10 x 5 cm` upper boss
- `2 cm` rounded edges on the upper boss corner region
- a centered `7 x 7 x 7 cm` bottom-up cavity
- four corner holes with `1 cm` radius and `1.5 cm` offsets from each outer edge
- an independent `20 x 20 x 2 cm` lid under the main body

## CLI usage

```powershell
uv run python .\scripts\build_box.py --config .\configs\package_box.default.json
uv run python .\scripts\build_box.py --config .\configs\package_box.default.json --no-preview
uv run python .\scripts\build_box.py --config .\configs\package_box.default.json --freecad-home D:\Tools\FreeCAD
```

Arguments:

- `--config`: path to a JSON config file
- `--freecad-home`: optional override for the FreeCAD installation root
- `--preview`: force preview on after generation
- `--no-preview`: force preview off after generation

## Config behavior

- `model_type` currently supports only `package_box`
- all geometric parameters are provided in `cm`
- `preview` defaults to `true` on Windows
- each run stores the resolved config in `input.json`
- each run stores output paths and preview status in `run_summary.json`

See [docs/config-reference.md](docs/config-reference.md) for the full config structure.

## Git notes

The repository intentionally excludes:

- the portable FreeCAD bundle under `freecad/`
- downloaded archives under `downloads/`
- generated outputs under `output/`
- local cache and state directories

This keeps the repo focused on source, config, and documentation.

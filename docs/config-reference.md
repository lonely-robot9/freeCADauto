# Config Reference

The generator is driven by a JSON config file.

## Example

```json
{
  "model_type": "package_box",
  "model_name": "package_box",
  "preview": true,
  "output": {
    "root_dir": "output",
    "use_timestamp_subdir": true
  },
  "parameters": {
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
    "lid_height": 2.0
  }
}
```

## Top-level fields

- `model_type`: currently only `package_box` is supported
- `model_name`: base name for exported files
- `preview`: whether to auto-open the generated `FCStd` file after generation
- `output.root_dir`: root output folder
- `output.use_timestamp_subdir`: when `true`, create a unique run subfolder
- `parameters`: model dimensions in `cm`

## Parameters

- `base_length`, `base_width`, `base_height`: lower base block dimensions
- `boss_length`, `boss_width`, `boss_height`: centered upper block dimensions
- `top_round_radius`: round radius applied to the upper corner region
- `center_cut_length`, `center_cut_width`, `center_cut_depth`: bottom-up central cavity dimensions
- `corner_hole_radius`: radius for the four lower corner holes
- `corner_hole_offset_x`, `corner_hole_offset_y`: hole center offsets from the outer edges
- `corner_hole_depth`: hole depth along the positive Z direction
- `lid_length`, `lid_width`, `lid_height`: bottom lid dimensions

## Outputs

Each successful run writes:

- `<model_name>.FCStd`
- `<model_name>.step`
- `input.json`
- `run_summary.json`

`input.json` stores the resolved configuration that was actually used.
`run_summary.json` stores output paths, timestamps, and preview status.

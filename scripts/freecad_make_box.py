from __future__ import annotations

import json
import os
from pathlib import Path

import FreeCAD
import Import
import Part


def cm(value: str) -> float:
    return float(value) * 10.0


def is_close(value: float, target: float, tol: float = 1e-6) -> bool:
    return abs(value - target) < tol


def read_parameters() -> dict[str, float | str]:
    config = json.loads(os.environ["FREECAD_CONFIG_JSON"])
    parameters = {key: cm(str(value)) for key, value in config["parameters"].items()}
    parameters["model_name"] = str(config["model_name"])
    parameters["model_type"] = str(config["model_type"])
    return parameters


def build_base(params: dict[str, float | str]) -> Part.Shape:
    base_length = float(params["base_length"])
    base_width = float(params["base_width"])
    base_height = float(params["base_height"])
    return Part.makeBox(
        base_length,
        base_width,
        base_height,
        FreeCAD.Vector(-base_length / 2.0, -base_width / 2.0, 0.0),
    )


def build_boss(params: dict[str, float | str]) -> Part.Shape:
    boss_length = float(params["boss_length"])
    boss_width = float(params["boss_width"])
    boss_height = float(params["boss_height"])
    base_height = float(params["base_height"])
    return Part.makeBox(
        boss_length,
        boss_width,
        boss_height,
        FreeCAD.Vector(-boss_length / 2.0, -boss_width / 2.0, base_height),
    )


def fillet_boss_region(body: Part.Shape, params: dict[str, float | str]) -> Part.Shape:
    boss_length = float(params["boss_length"])
    boss_width = float(params["boss_width"])
    boss_height = float(params["boss_height"])
    base_height = float(params["base_height"])
    top_round_radius = float(params["top_round_radius"])
    top_z = base_height + boss_height
    half_boss_length = boss_length / 2.0
    half_boss_width = boss_width / 2.0

    fillet_edges: list[Part.Edge] = []
    for edge in body.Edges:
        start = edge.Vertexes[0].Point
        end = edge.Vertexes[1].Point
        dx = abs(start.x - end.x)
        dy = abs(start.y - end.y)
        dz = abs(start.z - end.z)

        on_boss_corner_xy = (
            is_close(abs(start.x), half_boss_length)
            and is_close(abs(end.x), half_boss_length)
            and is_close(abs(start.y), half_boss_width)
            and is_close(abs(end.y), half_boss_width)
        )
        is_vertical_edge = (
            dx < 1e-7
            and dy < 1e-7
            and dz > 1e-7
            and is_close(min(start.z, end.z), base_height)
            and is_close(max(start.z, end.z), top_z)
            and on_boss_corner_xy
        )
        is_top_perimeter_edge = (
            dz < 1e-7
            and is_close(start.z, top_z)
            and is_close(end.z, top_z)
            and (
                (
                    is_close(abs(start.y), half_boss_width)
                    and is_close(abs(end.y), half_boss_width)
                    and max(abs(start.x), abs(end.x)) <= half_boss_length + 1e-6
                )
                or (
                    is_close(abs(start.x), half_boss_length)
                    and is_close(abs(end.x), half_boss_length)
                    and max(abs(start.y), abs(end.y)) <= half_boss_width + 1e-6
                )
            )
        )
        if is_vertical_edge or is_top_perimeter_edge:
            fillet_edges.append(edge)
    if fillet_edges:
        return body.makeFillet(top_round_radius, fillet_edges)
    return body


def build_center_cut(params: dict[str, float | str]) -> Part.Shape:
    cut_length = float(params["center_cut_length"])
    cut_width = float(params["center_cut_width"])
    cut_depth = float(params["center_cut_depth"])
    return Part.makeBox(
        cut_length,
        cut_width,
        cut_depth,
        FreeCAD.Vector(-cut_length / 2.0, -cut_width / 2.0, 0.0),
    )


def build_corner_holes(params: dict[str, float | str]) -> list[Part.Shape]:
    base_length = float(params["base_length"])
    base_width = float(params["base_width"])
    radius = float(params["corner_hole_radius"])
    offset_x = float(params["corner_hole_offset_x"])
    offset_y = float(params["corner_hole_offset_y"])
    depth = float(params["corner_hole_depth"])

    x_center = base_length / 2.0 - offset_x
    y_center = base_width / 2.0 - offset_y
    centers = [
        FreeCAD.Vector(sign_x * x_center, sign_y * y_center, 0.0)
        for sign_x in (-1.0, 1.0)
        for sign_y in (-1.0, 1.0)
    ]
    return [
        Part.makeCylinder(radius, depth, center, FreeCAD.Vector(0.0, 0.0, 1.0))
        for center in centers
    ]


def build_lid(params: dict[str, float | str]) -> Part.Shape:
    lid_length = float(params["lid_length"])
    lid_width = float(params["lid_width"])
    lid_height = float(params["lid_height"])
    return Part.makeBox(
        lid_length,
        lid_width,
        lid_height,
        FreeCAD.Vector(-lid_length / 2.0, -lid_width / 2.0, -lid_height),
    )


def main() -> int:
    params = read_parameters()
    if str(params["model_type"]) != "package_box":
        raise ValueError(f"Unsupported model_type: {params['model_type']}")
    output_dir = Path(os.environ["FREECAD_OUTPUT_DIR"])
    output_dir.mkdir(parents=True, exist_ok=True)
    model_name = str(params["model_name"])

    doc = FreeCAD.newDocument("PackageModel")
    base = build_base(params)
    boss = build_boss(params)
    body = base.fuse(boss)
    body = fillet_boss_region(body, params)
    body = body.cut(build_center_cut(params))
    for hole in build_corner_holes(params):
        body = body.cut(hole)
    lid = build_lid(params)

    body_object = doc.addObject("Part::Feature", "Body")
    body_object.Shape = body
    lid_object = doc.addObject("Part::Feature", "Lid")
    lid_object.Shape = lid
    doc.recompute()

    fcstd_path = output_dir / f"{model_name}.FCStd"
    step_path = output_dir / f"{model_name}.step"

    doc.saveAs(str(fcstd_path))
    Import.export([body_object, lid_object], str(step_path))

    print(f"Wrote {fcstd_path}")
    print(f"Wrote {step_path}")

    FreeCAD.closeDocument(doc.Name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

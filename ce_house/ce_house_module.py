from __future__ import annotations

from pathlib import Path

import ezdxf
from build123d import *
from cadpy.assembly import AssemblyHelper


# Origin: house envelope center at floor plane. X left/right, Y front/rear, +Z up.
# Units: millimeters.

HOUSE_WIDTH = 8000.0
HOUSE_DEPTH = 10000.0
HALF_W = HOUSE_WIDTH / 2.0
HALF_D = HOUSE_DEPTH / 2.0
WALL_H = 2700.0
EXT_WALL = 200.0
PARTITION = 150.0
SLAB_THICKNESS = 120.0

ECE_STEP = "models/ece_fire_detection/ece_fire_detection_module.step"
ME_STEP = "models/me_backup_genset/me_backup_genset_module.step"

DETECTOR_ORIGIN_Z = WALL_H - 5.0
GENSET_CENTER = (0.0, 5925.0, 0.0)

ROOMS = {
    "living_kitchen": {
        "polygon": [(-3800.0, -4800.0), (-700.0, -4800.0), (-700.0, -800.0), (-3800.0, -800.0)],
        "centroid": (-2250.0, -2800.0),
    },
    "hallway": {
        "polygon": [(-700.0, -4800.0), (700.0, -4800.0), (700.0, 4800.0), (-700.0, 4800.0)],
        "centroid": (0.0, 0.0),
    },
    "bath": {
        "polygon": [(-3800.0, -800.0), (-700.0, -800.0), (-700.0, 1200.0), (-3800.0, 1200.0)],
        "centroid": (-2250.0, 200.0),
    },
    "bedroom_1": {
        "polygon": [(700.0, -4800.0), (3800.0, -4800.0), (3800.0, -1200.0), (700.0, -1200.0)],
        "centroid": (2250.0, -3000.0),
    },
    "bedroom_2": {
        "polygon": [(700.0, -1200.0), (3800.0, -1200.0), (3800.0, 1800.0), (700.0, 1800.0)],
        "centroid": (2250.0, 300.0),
    },
    "bedroom_3": {
        "polygon": [(700.0, 1800.0), (3800.0, 1800.0), (3800.0, 4800.0), (700.0, 4800.0)],
        "centroid": (2250.0, 3300.0),
    },
}

UTILITY_PAD_POLYGON = [(-1200.0, 5000.0), (1200.0, 5000.0), (1200.0, 6850.0), (-1200.0, 6850.0)]
SERVICE_CLEARANCE_POLYGON = UTILITY_PAD_POLYGON

EXTERIOR_OPENINGS = {
    "front": [
        {"name": "front_door", "span": (-3400.0, -2400.0), "bottom": 0.0, "top": 2100.0, "kind": "door"},
        {"name": "living_front_window", "span": (-2100.0, -900.0), "bottom": 900.0, "top": 1900.0, "kind": "window"},
        {"name": "bedroom_1_front_window", "span": (1800.0, 3000.0), "bottom": 900.0, "top": 1900.0, "kind": "window"},
    ],
    "rear": [
        {"name": "bedroom_3_rear_window", "span": (1800.0, 3000.0), "bottom": 900.0, "top": 1900.0, "kind": "window"},
    ],
    "left": [
        {"name": "living_left_window", "span": (-3600.0, -2200.0), "bottom": 900.0, "top": 1900.0, "kind": "window"},
        {"name": "bath_left_window", "span": (-200.0, 900.0), "bottom": 1300.0, "top": 2100.0, "kind": "window"},
    ],
    "right": [
        {"name": "bedroom_1_right_window", "span": (-3600.0, -2400.0), "bottom": 900.0, "top": 1900.0, "kind": "window"},
        {"name": "bedroom_2_right_window", "span": (-200.0, 1000.0), "bottom": 900.0, "top": 1900.0, "kind": "window"},
        {"name": "bedroom_3_right_window", "span": (2500.0, 3700.0), "bottom": 900.0, "top": 1900.0, "kind": "window"},
    ],
}

DOORS_DXF = [
    ("front_door", (-3400.0, -5000.0), (-2400.0, -5000.0)),
    ("living_hall_door", (-700.0, -2050.0), (-700.0, -1150.0)),
    ("bath_hall_door", (-700.0, 100.0), (-700.0, 900.0)),
    ("bedroom_1_door", (700.0, -3250.0), (700.0, -2400.0)),
    ("bedroom_2_door", (700.0, -125.0), (700.0, 725.0)),
    ("bedroom_3_door", (700.0, 2825.0), (700.0, 3675.0)),
]


def loc(x: float, y: float, z: float, rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> Location:
    return Location((x, y, z), (rx, ry, rz))


def label(shape, label_text: str, color: Color | None = None):
    shape.label = label_text
    if color is not None:
        shape.color = color
    return shape


def box_between(label_text: str, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, color: Color):
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    cz = (z0 + z1) / 2.0
    return label(loc(cx, cy, cz) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), label_text, color)


def wall_y_with_openings(name: str, y0: float, y1: float, x_min: float, x_max: float, openings: list[dict]):
    parts = []
    color = Color(0.76, 0.75, 0.69, 1.0)
    sorted_openings = sorted(openings, key=lambda item: item["span"][0])
    cursor = x_min
    for opening in sorted_openings:
        x0, x1 = opening["span"]
        if x0 > cursor:
            parts.append(box_between(f"exterior_wall:{name}:solid_{len(parts)+1}", cursor, x0, y0, y1, 0.0, WALL_H, color))
        if opening["bottom"] > 0:
            parts.append(box_between(f"exterior_wall:{name}:{opening['name']}:sill", x0, x1, y0, y1, 0.0, opening["bottom"], color))
        if opening["top"] < WALL_H:
            parts.append(box_between(f"exterior_wall:{name}:{opening['name']}:lintel", x0, x1, y0, y1, opening["top"], WALL_H, color))
        cursor = x1
    if cursor < x_max:
        parts.append(box_between(f"exterior_wall:{name}:solid_{len(parts)+1}", cursor, x_max, y0, y1, 0.0, WALL_H, color))
    return parts


def wall_x_with_openings(name: str, x0: float, x1: float, y_min: float, y_max: float, openings: list[dict]):
    parts = []
    color = Color(0.76, 0.75, 0.69, 1.0)
    sorted_openings = sorted(openings, key=lambda item: item["span"][0])
    cursor = y_min
    for opening in sorted_openings:
        y0, y1 = opening["span"]
        if y0 > cursor:
            parts.append(box_between(f"exterior_wall:{name}:solid_{len(parts)+1}", x0, x1, cursor, y0, 0.0, WALL_H, color))
        if opening["bottom"] > 0:
            parts.append(box_between(f"exterior_wall:{name}:{opening['name']}:sill", x0, x1, y0, y1, 0.0, opening["bottom"], color))
        if opening["top"] < WALL_H:
            parts.append(box_between(f"exterior_wall:{name}:{opening['name']}:lintel", x0, x1, y0, y1, opening["top"], WALL_H, color))
        cursor = y1
    if cursor < y_max:
        parts.append(box_between(f"exterior_wall:{name}:solid_{len(parts)+1}", x0, x1, cursor, y_max, 0.0, WALL_H, color))
    return parts


def partition_x_segments(name: str, x_center: float, y_min: float, y_max: float, doors: list[tuple[float, float]]):
    parts = []
    cursor = y_min
    x0 = x_center - PARTITION / 2.0
    x1 = x_center + PARTITION / 2.0
    color = Color(0.82, 0.81, 0.76, 1.0)
    for y0, y1 in sorted(doors):
        if y0 > cursor:
            parts.append(box_between(f"partition:{name}:solid_{len(parts)+1}", x0, x1, cursor, y0, 0.0, WALL_H, color))
        if 2100.0 < WALL_H:
            parts.append(box_between(f"partition:{name}:door_lintel_{len(parts)+1}", x0, x1, y0, y1, 2100.0, WALL_H, color))
        cursor = y1
    if cursor < y_max:
        parts.append(box_between(f"partition:{name}:solid_{len(parts)+1}", x0, x1, cursor, y_max, 0.0, WALL_H, color))
    return parts


def partition_y_segments(name: str, y_center: float, x_min: float, x_max: float, doors: list[tuple[float, float]] | None = None):
    parts = []
    cursor = x_min
    y0 = y_center - PARTITION / 2.0
    y1 = y_center + PARTITION / 2.0
    color = Color(0.82, 0.81, 0.76, 1.0)
    for x0, x1 in sorted(doors or []):
        if x0 > cursor:
            parts.append(box_between(f"partition:{name}:solid_{len(parts)+1}", cursor, x0, y0, y1, 0.0, WALL_H, color))
        parts.append(box_between(f"partition:{name}:door_lintel_{len(parts)+1}", x0, x1, y0, y1, 2100.0, WALL_H, color))
        cursor = x1
    if cursor < x_max:
        parts.append(box_between(f"partition:{name}:solid_{len(parts)+1}", cursor, x_max, y0, y1, 0.0, WALL_H, color))
    return parts


def make_house_parts():
    parts = [
        box_between("floor_slab:house", -HALF_W, HALF_W, -HALF_D, HALF_D, -SLAB_THICKNESS, 0.0, Color(0.62, 0.62, 0.58, 1.0)),
        box_between("utility_pad:genset_service_clearance", -1200.0, 1200.0, 5000.0, 6850.0, -80.0, 0.0, Color(0.45, 0.48, 0.45, 1.0)),
    ]
    parts += wall_y_with_openings("front", -5000.0, -4800.0, -4000.0, 4000.0, EXTERIOR_OPENINGS["front"])
    parts += wall_y_with_openings("rear", 4800.0, 5000.0, -4000.0, 4000.0, EXTERIOR_OPENINGS["rear"])
    parts += wall_x_with_openings("left", -4000.0, -3800.0, -4800.0, 4800.0, EXTERIOR_OPENINGS["left"])
    parts += wall_x_with_openings("right", 3800.0, 4000.0, -4800.0, 4800.0, EXTERIOR_OPENINGS["right"])
    parts += partition_x_segments("living_and_bath_to_hall", -700.0, -4800.0, 1200.0, [(-2050.0, -1150.0), (100.0, 900.0)])
    parts += partition_x_segments("hall_to_bedrooms", 700.0, -4800.0, 4800.0, [(-3250.0, -2400.0), (-125.0, 725.0), (2825.0, 3675.0)])
    parts += partition_y_segments("living_to_bath", -800.0, -3800.0, -700.0)
    parts += partition_y_segments("bedroom_1_to_2", -1200.0, 700.0, 3800.0)
    parts += partition_y_segments("bedroom_2_to_3", 1800.0, 700.0, 3800.0)

    for room_name, room in ROOMS.items():
        cx, cy = room["centroid"]
        parts.append(label(loc(cx, cy, WALL_H - 20.0) * Cylinder(radius=45.0, height=12.0), f"room_centroid:{room_name}", Color(0.1, 0.25, 0.85, 1.0)))
    return parts


def detector_at(room_name: str, centroid: tuple[float, float]):
    detector = import_step(ECE_STEP)
    detector = loc(centroid[0], centroid[1], DETECTOR_ORIGIN_Z, rx=180.0) * detector
    return label(detector, f"detector:{room_name}", Color(0.92, 0.92, 0.88, 1.0))


def genset_import():
    genset = import_step(ME_STEP)
    genset = loc(*GENSET_CENTER) * genset
    return label(genset, "backup_genset:on_rear_utility_pad", Color(0.2, 0.2, 0.2, 1.0))


def gen_step():
    asm = AssemblyHelper("ce_smart_home_host")
    for part in make_house_parts():
        asm.add(part, part.label)
    for room_name, room in ROOMS.items():
        asm.add(detector_at(room_name, room["centroid"]), f"detector:{room_name}")
    asm.add(genset_import(), "backup_genset:on_rear_utility_pad")
    return asm.build()


def _add_closed_polyline(msp, layer: str, points):
    msp.add_lwpolyline(list(points), close=True, dxfattribs={"layer": layer})


def _add_rect(msp, layer: str, x0: float, y0: float, x1: float, y1: float):
    _add_closed_polyline(msp, layer, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def _add_partition_rects_x(msp, x_center: float, y_min: float, y_max: float, doors: list[tuple[float, float]]):
    cursor = y_min
    x0 = x_center - PARTITION / 2.0
    x1 = x_center + PARTITION / 2.0
    for y0, y1 in sorted(doors):
        if y0 > cursor:
            _add_rect(msp, "partitions", x0, cursor, x1, y0)
        cursor = y1
    if cursor < y_max:
        _add_rect(msp, "partitions", x0, cursor, x1, y_max)


def gen_dxf():
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    for layer, color in (
        ("outline", 7),
        ("walls", 8),
        ("partitions", 9),
        ("doors", 3),
        ("windows", 4),
        ("rooms", 2),
        ("detectors", 1),
        ("genset_footprint", 6),
        ("service_clearance", 5),
        ("utility_pad", 94),
        ("centroids", 140),
    ):
        doc.layers.add(layer, color=color)
    msp = doc.modelspace()
    _add_closed_polyline(msp, "outline", [(-4000.0, -5000.0), (4000.0, -5000.0), (4000.0, 5000.0), (-4000.0, 5000.0)])
    _add_rect(msp, "walls", -4000.0, -5000.0, 4000.0, -4800.0)
    _add_rect(msp, "walls", -4000.0, 4800.0, 4000.0, 5000.0)
    _add_rect(msp, "walls", -4000.0, -4800.0, -3800.0, 4800.0)
    _add_rect(msp, "walls", 3800.0, -4800.0, 4000.0, 4800.0)
    _add_partition_rects_x(msp, -700.0, -4800.0, 1200.0, [(-2050.0, -1150.0), (100.0, 900.0)])
    _add_partition_rects_x(msp, 700.0, -4800.0, 4800.0, [(-3250.0, -2400.0), (-125.0, 725.0), (2825.0, 3675.0)])
    _add_rect(msp, "partitions", -3800.0, -875.0, -700.0, -725.0)
    _add_rect(msp, "partitions", 700.0, -1275.0, 3800.0, -1125.0)
    _add_rect(msp, "partitions", 700.0, 1725.0, 3800.0, 1875.0)
    _add_closed_polyline(msp, "utility_pad", UTILITY_PAD_POLYGON)
    _add_closed_polyline(msp, "service_clearance", SERVICE_CLEARANCE_POLYGON)
    _add_closed_polyline(msp, "genset_footprint", [(-600.0, 5600.0), (600.0, 5600.0), (600.0, 6250.0), (-600.0, 6250.0)])
    for room_name, room in ROOMS.items():
        _add_closed_polyline(msp, "rooms", room["polygon"])
        cx, cy = room["centroid"]
        msp.add_circle((cx, cy), 90.0, dxfattribs={"layer": "detectors"})
        msp.add_circle((cx, cy), 20.0, dxfattribs={"layer": "centroids"})
    for name, p0, p1 in DOORS_DXF:
        msp.add_line(p0, p1, dxfattribs={"layer": "doors"})
    for side, openings in EXTERIOR_OPENINGS.items():
        for opening in openings:
            if opening["kind"] != "window":
                continue
            a, b = opening["span"]
            if side in ("front", "rear"):
                y = -5000.0 if side == "front" else 5000.0
                msp.add_line((a, y), (b, y), dxfattribs={"layer": "windows"})
            else:
                x = -4000.0 if side == "left" else 4000.0
                msp.add_line((x, a), (x, b), dxfattribs={"layer": "windows"})
    return doc


def interface_data():
    return {
        "module": "CE structure and floor plan",
        "cad_units": "mm",
        "step_path": "models/ce_house/ce_house_module.step",
        "glb_path": "models/ce_house/ce_house_massing.glb",
        "dxf_path": "models/ce_house/ce_house_module.dxf",
        "coordinate_system": {
            "origin": "house envelope center at floor plane",
            "x": "left/right; negative is left",
            "y": "front/rear; negative is front",
            "z": "up",
        },
        "envelope_mm": {"width": HOUSE_WIDTH, "depth": HOUSE_DEPTH, "wall_height": WALL_H},
        "wall_assumptions_mm": {"exterior": EXT_WALL, "partition": PARTITION},
        "bounding_box_mm": {
            "min": [-4000.0, -5000.0, -120.0],
            "max": [4000.0, 6850.0, 2700.0],
            "size": [8000.0, 11850.0, 2820.0],
            "status": "confirmed by CAD inspect",
        },
        "room_polygons": ROOMS,
        "detector_placements": [
            {
                "room": room_name,
                "step_path": ECE_STEP,
                "world_origin": [room["centroid"][0], room["centroid"][1], DETECTOR_ORIGIN_Z],
                "rotation_degrees": [180.0, 0.0, 0.0],
                "ceiling_mount_datum_world_z": WALL_H,
            }
            for room_name, room in ROOMS.items()
        ],
        "genset_placement": {
            "step_path": ME_STEP,
            "world_origin": list(GENSET_CENTER),
            "footprint_polygon_world_mm": [(-600.0, 5600.0), (600.0, 5600.0), (600.0, 6250.0), (-600.0, 6250.0)],
            "service_clearance_polygon_world_mm": UTILITY_PAD_POLYGON,
        },
        "unknowns": [
            "Structural capacity UNKNOWN",
            "Building-code, egress, accessibility, ventilation, fire rating, waterproofing, and energy compliance UNKNOWN",
            "Door/window products, lintels, materials, and foundations UNKNOWN",
        ],
    }


if __name__ == "__main__":
    import json

    output = Path(__file__).with_name("ce_house_interface.json")
    output.write_text(json.dumps(interface_data(), indent=2) + "\n", encoding="utf-8")

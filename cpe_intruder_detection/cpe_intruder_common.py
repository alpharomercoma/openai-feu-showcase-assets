from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import ezdxf
from build123d import *
from cadpy.assembly import AssemblyHelper


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
CE_INTERFACE = ROOT / "models/ce_house/ce_house_interface.json"
ECE_INTERFACE = ROOT / "models/ece_fire_detection/ece_fire_detection_interface.json"

WALL_H = 2700.0
PIR_CUBE = 50.0
PIR_Z = 2150.0
CONTACT_Z = 1450.0
KEYPAD_CENTER = (-520.0, -4550.0, 1400.0)
FOOTPRINT_LOCK = [(-4000.0, -5000.0), (4000.0, -5000.0), (4000.0, 6850.0), (-4000.0, 6850.0)]

MISSING_ROOM_PATCHES = {
    "upper_left_rear_room": {
        "polygon": [(-3800.0, 1200.0), (-700.0, 1200.0), (-700.0, 4800.0), (-3800.0, 4800.0)],
        "centroid": (-2250.0, 3000.0),
        "basis": "Inferred from CE exterior walls and partition endpoints; absent from CE interface room_polygons and CE DXF rooms layer.",
    }
}

EXTERIOR_OPENINGS = {
    "front": [
        {"name": "front_door", "span": (-3400.0, -2400.0), "kind": "door"},
        {"name": "living_front_window", "span": (-2100.0, -900.0), "kind": "window"},
        {"name": "bedroom_1_front_window", "span": (1800.0, 3000.0), "kind": "window"},
    ],
    "rear": [
        {"name": "bedroom_3_rear_window", "span": (1800.0, 3000.0), "kind": "window"},
    ],
    "left": [
        {"name": "living_left_window", "span": (-3600.0, -2200.0), "kind": "window"},
        {"name": "bath_left_window", "span": (-200.0, 900.0), "kind": "window"},
    ],
    "right": [
        {"name": "bedroom_1_right_window", "span": (-3600.0, -2400.0), "kind": "window"},
        {"name": "bedroom_2_right_window", "span": (-200.0, 1000.0), "kind": "window"},
        {"name": "bedroom_3_right_window", "span": (2500.0, 3700.0), "kind": "window"},
    ],
}

LAYERS = {
    "cpe_footprint": 8,
    "cpe_pir": 1,
    "cpe_pir_coverage": 3,
    "cpe_contacts": 5,
    "cpe_keypad": 6,
    "cpe_detector_zones": 140,
    "cpe_zone_links": 7,
}


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def loc(x: float, y: float, z: float, rz: float = 0.0):
    return Location((x, y, z), (0.0, 0.0, rz))


def label(shape, label_text: str, color: Color | None = None):
    shape.label = label_text
    if color is not None:
        shape.color = color
    return shape


def box_at(label_text: str, width: float, depth: float, height: float, x: float, y: float, z: float, color: Color, rz: float = 0.0):
    return label(loc(x, y, z, rz) * Box(width, depth, height), label_text, color)


def cyl_at(label_text: str, radius: float, height: float, x: float, y: float, z: float, color: Color):
    return label(loc(x, y, z) * Cylinder(radius=radius, height=height), label_text, color)


def cyl_oriented_y(label_text: str, radius: float, height: float, x: float, y: float, z: float, color: Color):
    shape = loc(x, y, z) * Location((0, 0, 0), (90.0, 0.0, 0.0)) * Cylinder(radius=radius, height=height)
    return label(shape, label_text, color)


def make_pir_module():
    parts = []
    shell_color = Color(0.91, 0.91, 0.86, 1.0)
    lens_color = Color(0.78, 0.9, 1.0, 0.86)
    board_color = Color(0.05, 0.35, 0.13, 1.0)

    parts.append(box_at("pir_housing:rounded_wedge_main_body", 54.0, 38.0, 52.0, 0.0, 4.0, 32.0, shell_color))
    parts.append(cyl_oriented_y("pir_housing:rounded_top_cap", 27.0, 38.0, 0.0, 4.0, 58.0, shell_color))
    parts.append(box_at("pir_housing:front_bezel_taper_upper", 46.0, 8.0, 18.0, 0.0, -19.0, 45.0, shell_color))
    parts.append(box_at("pir_housing:front_bezel_taper_lower", 40.0, 8.0, 18.0, 0.0, -21.0, 25.0, shell_color))

    parts.append(cyl_oriented_y("fresnel_lens:dome_base", 18.0, 8.0, 0.0, -25.0, 39.0, lens_color))
    facet_specs = [
        ("center", 0.0, 0.0, 12.0, 16.0),
        ("upper_left", -10.0, 6.0, 8.0, 12.0),
        ("upper_right", 10.0, 6.0, 8.0, 12.0),
        ("lower_left", -10.0, -7.0, 8.0, 12.0),
        ("lower_right", 10.0, -7.0, 8.0, 12.0),
        ("top", 0.0, 13.0, 9.0, 6.0),
        ("bottom", 0.0, -15.0, 9.0, 6.0),
    ]
    for name, x, z_off, width, height in facet_specs:
        parts.append(box_at(f"fresnel_lens:segmented_faceted_panel:{name}", width, 4.0, height, x, -30.0, 39.0 + z_off, lens_color))
    for index, x in enumerate((-14.0, -7.0, 0.0, 7.0, 14.0), start=1):
        parts.append(box_at(f"fresnel_lens:vertical_prism_rib:{index}", 1.3, 4.6, 31.0, x, -32.0, 39.0, Color(0.68, 0.84, 0.98, 0.9)))
    for index, z in enumerate((27.0, 34.0, 42.0, 49.0), start=1):
        parts.append(box_at(f"fresnel_lens:horizontal_prism_rib:{index}", 34.0, 4.7, 1.2, 0.0, -32.5, z, Color(0.68, 0.84, 0.98, 0.9)))

    parts.append(cyl_oriented_y("status_led:small_indicator_below_lens", 2.4, 3.0, 0.0, -30.0, 15.0, Color(0.0, 0.8, 0.18, 1.0)))

    parts.append(cyl_at("ball_joint:socket_ball", 12.0, 14.0, 0.0, 29.0, 35.0, Color(0.24, 0.24, 0.26, 1.0)))
    parts.append(cyl_oriented_y("ball_joint:neck_to_housing", 5.0, 18.0, 0.0, 18.0, 35.0, Color(0.2, 0.2, 0.22, 1.0)))
    parts.append(box_at("corner_bracket:wall_plate_x", 4.0, 76.0, 82.0, -37.0, 18.0, 41.0, Color(0.22, 0.22, 0.24, 1.0)))
    parts.append(box_at("corner_bracket:wall_plate_y", 76.0, 4.0, 82.0, 0.0, 55.0, 41.0, Color(0.22, 0.22, 0.24, 1.0)))
    parts.append(box_at("corner_bracket:corner_spine", 9.0, 9.0, 84.0, -36.0, 54.0, 42.0, Color(0.16, 0.16, 0.18, 1.0)))
    for index, (x, y, z) in enumerate(((-37, -8, 22), (-37, 42, 64), (-22, 55, 22), (28, 55, 64)), start=1):
        parts.append(box_at(f"bracket_mount_hole_marker:{index}:unknown_fastener", 7.0, 1.5, 7.0, x, y, z, Color(0.04, 0.04, 0.04, 1.0)))

    parts.append(cyl_oriented_y("pcb:round_board_inside", 22.0, 1.6, 0.0, 8.0, 36.0, board_color))
    parts.append(cyl_oriented_y("pyroelectric_sensor:to5_can_centered_behind_lens", 5.0, 5.5, 0.0, -8.0, 39.0, Color(0.72, 0.72, 0.66, 1.0)))
    parts.append(cyl_oriented_y("pyroelectric_sensor:black_window", 3.0, 1.0, 0.0, -11.5, 39.0, Color(0.02, 0.02, 0.025, 1.0)))
    passive_specs = [
        ("r1", -12.0, 9.0, 47.0, 5.0, 2.0),
        ("r2", 12.0, 9.0, 47.0, 5.0, 2.0),
        ("c1", -13.0, 9.0, 27.0, 4.0, 3.0),
        ("c2", 13.0, 9.0, 27.0, 4.0, 3.0),
    ]
    for name, x, y, z, w, h in passive_specs:
        parts.append(box_at(f"passive_body:{name}:package_unknown", w, 2.2, h, x, y - 2.0, z, Color(0.72, 0.66, 0.48, 1.0)))
    parts.append(box_at("connector:board_edge_unknown_pitch", 15.0, 6.0, 8.0, 0.0, 12.0, 17.0, Color(0.05, 0.25, 0.65, 1.0)))
    return Compound(children=parts)


def make_pir_step():
    asm = AssemblyHelper("cpe_pir_corner_module")
    for part in make_pir_module().children:
        asm.add(part, part.label)
    return asm.build()


def make_contact_pair_module():
    parts = []
    parts.append(box_at("contact_sensor_body:40x12_depth_unknown", 40.0, 12.0, 10.0, -24.0, 0.0, 5.0, Color(0.95, 0.95, 0.9, 1.0)))
    parts.append(box_at("contact_magnet_body:40x12_depth_unknown", 40.0, 12.0, 10.0, 24.0, 0.0, 5.0, Color(0.9, 0.9, 0.86, 1.0)))
    parts.append(box_at("contact_sensor_mount_pad:adhesive_unknown", 42.0, 14.0, 1.5, -24.0, 0.0, -0.75, Color(0.16, 0.16, 0.16, 1.0)))
    parts.append(box_at("contact_magnet_mount_pad:adhesive_unknown", 42.0, 14.0, 1.5, 24.0, 0.0, -0.75, Color(0.16, 0.16, 0.16, 1.0)))
    parts.append(box_at("reed_switch_marker:internal_unknown", 22.0, 2.0, 1.2, -24.0, -6.5, 5.0, Color(0.05, 0.25, 0.65, 1.0)))
    return Compound(children=parts)


def make_contact_pair_step():
    asm = AssemblyHelper("cpe_contact_pair_module")
    for part in make_contact_pair_module().children:
        asm.add(part, part.label)
    return asm.build()


def make_keypad_module():
    parts = []
    parts.append(box_at("keypad_backplate:wall_mount", 78.0, 6.0, 118.0, 0.0, 3.0, 59.0, Color(0.18, 0.18, 0.2, 1.0)))
    parts.append(box_at("keypad_housing:conceptual", 72.0, 18.0, 112.0, 0.0, -6.0, 59.0, Color(0.82, 0.84, 0.84, 1.0)))
    parts.append(box_at("keypad_display:unknown", 48.0, 2.0, 18.0, 0.0, -16.0, 92.0, Color(0.05, 0.12, 0.16, 1.0)))
    for row in range(4):
        for col in range(3):
            parts.append(box_at(f"keypad_button:{row+1}_{col+1}", 11.0, 3.0, 8.0, -18.0 + col * 18.0, -17.5, 62.0 - row * 14.0, Color(0.12, 0.12, 0.14, 1.0)))
    for index, z in enumerate((22.0, 96.0), start=1):
        parts.append(cyl_at(f"keypad_mount_hole_marker:{index}:unknown_fastener", 3.0, 1.2, 0.0, -18.5, z, Color(0.03, 0.03, 0.03, 1.0)))
    return Compound(children=parts)


def make_keypad_step():
    asm = AssemblyHelper("cpe_wall_keypad_module")
    for part in make_keypad_module().children:
        asm.add(part, part.label)
    return asm.build()


def complete_room_polygons(ce: dict):
    rooms = {
        name: {
            "polygon": [tuple(point) for point in room["polygon"]],
            "centroid": tuple(room["centroid"]),
            "source": "ce_interface",
        }
        for name, room in ce["room_polygons"].items()
    }
    for name, room in MISSING_ROOM_PATCHES.items():
        rooms.setdefault(
            name,
            {
                "polygon": list(room["polygon"]),
                "centroid": tuple(room["centroid"]),
                "source": "inferred_from_ce_geometry",
                "basis": room["basis"],
            },
        )
    return rooms


def room_bbox(room: dict):
    xs = [p[0] for p in room["polygon"]]
    ys = [p[1] for p in room["polygon"]]
    return min(xs), min(ys), max(xs), max(ys)


def pir_corner_for_room(room: dict):
    x0, y0, x1, y1 = room_bbox(room)
    return (x0 + 170.0, y1 - 170.0)


def opening_midpoint(side: str, span: tuple[float, float]):
    a, b = span
    mid = (a + b) / 2.0
    if side == "front":
        return (mid, -5000.0)
    if side == "rear":
        return (mid, 5000.0)
    if side == "left":
        return (-4000.0, mid)
    if side == "right":
        return (4000.0, mid)
    raise ValueError(side)


def opening_rz(side: str):
    return {"front": 0.0, "rear": 180.0, "left": -90.0, "right": 90.0}[side]


def contact_locations():
    rows = []
    for side, openings in EXTERIOR_OPENINGS.items():
        for opening in openings:
            x, y = opening_midpoint(side, opening["span"])
            rows.append({
                "name": opening["name"],
                "kind": opening["kind"],
                "side": side,
                "point": (x, y),
                "rz": opening_rz(side),
            })
    return rows


def zone_rows():
    ce = read_json(CE_INTERFACE)
    rooms = complete_room_polygons(ce)
    rows = []
    for idx, (room_name, room) in enumerate(rooms.items(), start=1):
        x, y = pir_corner_for_room(room)
        rows.append({
            "zone_id": f"PIR-{idx:02d}",
            "zone_type": "PIR motion",
            "source": room_name,
            "x_mm": x,
            "y_mm": y,
            "z_mm": PIR_Z,
            "step_path": "models/cpe_intruder_detection/cpe_pir_corner_module.step",
            "status": "conceptual geometry only; coverage not validated",
        })
    for idx, opening in enumerate(contact_locations(), start=1):
        x, y = opening["point"]
        rows.append({
            "zone_id": f"CNT-{idx:02d}",
            "zone_type": f"{opening['kind']} contact",
            "source": opening["name"],
            "x_mm": x,
            "y_mm": y,
            "z_mm": CONTACT_Z,
            "step_path": "models/cpe_intruder_detection/cpe_contact_pair_module.step",
            "status": "conceptual geometry only; switch behavior not validated",
        })
    for idx, detector in enumerate(ce["detector_placements"], start=1):
        rows.append({
            "zone_id": f"FIRE-{idx:02d}",
            "zone_type": "monitored fire detector",
            "source": detector["room"],
            "x_mm": detector["world_origin"][0],
            "y_mm": detector["world_origin"][1],
            "z_mm": detector["world_origin"][2],
            "step_path": detector["step_path"],
            "status": "monitored zone registration only; detector behavior not validated",
        })
    rows.append({
        "zone_id": "CTRL-01",
        "zone_type": "keypad control",
        "source": "front entry hallway",
        "x_mm": KEYPAD_CENTER[0],
        "y_mm": KEYPAD_CENTER[1],
        "z_mm": KEYPAD_CENTER[2],
        "step_path": "models/cpe_intruder_detection/cpe_wall_keypad_module.step",
        "status": "conceptual control point only; firmware/RF not validated",
    })
    return rows


def placed_module_assembly():
    ce = read_json(CE_INTERFACE)
    rooms = complete_room_polygons(ce)
    asm = AssemblyHelper("cpe_intruder_detection_placements")
    pir = make_pir_module()
    contact = make_contact_pair_module()
    keypad = make_keypad_module()
    for idx, (room_name, room) in enumerate(rooms.items(), start=1):
        x, y = pir_corner_for_room(room)
        asm.add(loc(x, y, PIR_Z) * pir, f"pir:{idx:02d}:{room_name}")
    for idx, opening in enumerate(contact_locations(), start=1):
        x, y = opening["point"]
        asm.add(loc(x, y, CONTACT_Z, opening["rz"]) * contact, f"contact:{idx:02d}:{opening['name']}")
    asm.add(loc(*KEYPAD_CENTER) * keypad, "keypad:front_entry")
    return asm.build()


def polyline_arc(center: tuple[float, float], radius: float, start_deg: float, end_deg: float, steps: int = 16):
    cx, cy = center
    return [
        (cx + math.cos(math.radians(start_deg + (end_deg - start_deg) * i / steps)) * radius,
         cy + math.sin(math.radians(start_deg + (end_deg - start_deg) * i / steps)) * radius)
        for i in range(steps + 1)
    ]


def add_closed_poly(msp, layer: str, points):
    msp.add_lwpolyline(list(points), close=True, dxfattribs={"layer": layer})


def rect_points(center: tuple[float, float], size: tuple[float, float]):
    cx, cy = center
    sx, sy = size
    return [(cx - sx / 2, cy - sy / 2), (cx + sx / 2, cy - sy / 2), (cx + sx / 2, cy + sy / 2), (cx - sx / 2, cy + sy / 2)]


def gen_dxf():
    ce = read_json(CE_INTERFACE)
    rooms = complete_room_polygons(ce)
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    for layer, color in LAYERS.items():
        doc.layers.add(layer, color=color)
    msp = doc.modelspace()
    add_closed_poly(msp, "cpe_footprint", FOOTPRINT_LOCK)
    for idx, (room_name, room) in enumerate(rooms.items(), start=1):
        x, y = pir_corner_for_room(room)
        add_closed_poly(msp, "cpe_pir", rect_points((x, y), (110.0, 110.0)))
        sector = [(x, y)] + polyline_arc((x, y), 1400.0, -90.0, 0.0) + [(x, y)]
        add_closed_poly(msp, "cpe_pir_coverage", sector)
    for opening in contact_locations():
        x, y = opening["point"]
        if opening["side"] in ("front", "rear"):
            add_closed_poly(msp, "cpe_contacts", rect_points((x - 42.0, y), (50.0, 90.0)))
            add_closed_poly(msp, "cpe_contacts", rect_points((x + 42.0, y), (50.0, 90.0)))
        else:
            add_closed_poly(msp, "cpe_contacts", rect_points((x, y - 42.0), (90.0, 50.0)))
            add_closed_poly(msp, "cpe_contacts", rect_points((x, y + 42.0), (90.0, 50.0)))
    add_closed_poly(msp, "cpe_keypad", rect_points((KEYPAD_CENTER[0], KEYPAD_CENTER[1]), (140.0, 90.0)))
    for detector in ce["detector_placements"]:
        x, y = detector["world_origin"][:2]
        add_closed_poly(msp, "cpe_detector_zones", polyline_arc((x, y), 130.0, 0.0, 360.0, steps=24))
    return doc


def write_zone_map():
    path = OUT_DIR / "cpe_zone_map.csv"
    rows = zone_rows()
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["zone_id", "zone_type", "source", "x_mm", "y_mm", "z_mm", "step_path", "status"])
        writer.writeheader()
        writer.writerows(rows)
    return path


def write_interface():
    ce = read_json(CE_INTERFACE)
    ece = read_json(ECE_INTERFACE)
    rooms = complete_room_polygons(ce)
    interface = {
        "module": "CPE intruder-detection and control",
        "cad_units": "mm",
        "step_paths": {
            "pir_corner_module": "models/cpe_intruder_detection/cpe_pir_corner_module.step",
            "contact_pair_module": "models/cpe_intruder_detection/cpe_contact_pair_module.step",
            "wall_keypad_module": "models/cpe_intruder_detection/cpe_wall_keypad_module.step",
            "placements": "models/cpe_intruder_detection/cpe_intruder_placements.step",
        },
        "glb_path": "models/cpe_intruder_detection/cpe_intruder_placements.glb",
        "dxf_path": "models/cpe_intruder_detection/cpe_intruder_placements.dxf",
        "zone_map_csv": "models/cpe_intruder_detection/cpe_zone_map.csv",
        "source_interfaces": {
            "ce": "models/ce_house/ce_house_interface.json",
            "ece": "models/ece_fire_detection/ece_fire_detection_interface.json",
        },
        "room_basis": {
            "ce_exported_rooms": len(ce["room_polygons"]),
            "completed_rooms_used_for_pir": len(rooms),
            "inferred_rooms": [name for name, room in rooms.items() if room.get("source") != "ce_interface"],
        },
        "placement_counts": {
            "pir": len(rooms),
            "contacts": len(contact_locations()),
            "monitored_fire_detectors": len(ce["detector_placements"]),
            "keypads": 1,
            "zones_total": len(zone_rows()),
        },
        "bounding_boxes_mm": {
            "pir_corner_module": {"min": [-40.5, -34.85, 0.0], "max": [38.0, 58.5, 84.924503], "size": [78.5, 93.35, 84.924503], "status": "confirmed by CAD inspect"},
            "contact_pair_module": {"min": [-45.0, -7.5, -1.5], "max": [45.0, 7.0, 10.0], "size": [90.0, 14.5, 11.5], "status": "confirmed by CAD inspect"},
            "wall_keypad_module": {"min": [-39.0, -21.491611, 0.0], "max": [39.0, 6.0, 118.0], "size": [78.0, 27.491611, 118.0], "status": "confirmed by CAD inspect"},
            "placements": {"min": [-4007.5, -5007.5, 1400.0], "max": [4007.5, 5007.5, 2212.0], "size": [8015.0, 10015.0, 812.0], "status": "confirmed by CAD inspect"},
        },
        "datums": {
            "shared_origin": ce["coordinate_system"]["origin"],
            "pir_local_corner_mount_datum": {"origin": [-25.0, 25.0, 31.0], "description": "inside 90 degree bracket corner spine center; orientation per placed room corner"},
            "contact_pair_local_center": {"origin": [0.0, 0.0, 4.25], "description": "midpoint between sensor and magnet envelopes"},
            "keypad_wall_mount_datum": {"origin": [0.0, 6.0, 59.0], "normal": [0.0, 1.0, 0.0], "description": "rear wall-facing backplate face"},
            "keypad_center": list(KEYPAD_CENTER),
            "ece_detector_step_path": ece["step_path"],
        },
        "footprint_polygons_mm": {
            "pir_corner_module": [[-40.5, -34.85], [38.0, -34.85], [38.0, 58.5], [-40.5, 58.5]],
            "contact_pair_module": [[-45.0, -7.5], [45.0, -7.5], [45.0, 7.0], [-45.0, 7.0]],
            "wall_keypad_module": [[-39.0, -21.491611], [39.0, -21.491611], [39.0, 6.0], [-39.0, 6.0]],
        },
        "required_clearances": {
            "pir_symbolic_coverage_arc": "90 degree symbolic plan arc only; no validated coverage",
            "contact_gap": "UNKNOWN; geometry shows contact pair envelope only",
            "keypad_service_clearance": "UNKNOWN",
        },
        "unknowns": [
            "Conceptual geometry only: PIR coverage, contact switching, firmware, RF, alarm logic, tamper detection, and code compliance are not validated.",
            "Materials, mounting fasteners, contact sensor depth, keypad electronics, power, wiring, and communication protocol UNKNOWN.",
        ],
    }
    (OUT_DIR / "cpe_intruder_interface.json").write_text(json.dumps(interface, indent=2) + "\n", encoding="utf-8")
    return interface

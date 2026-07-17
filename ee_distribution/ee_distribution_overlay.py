from __future__ import annotations

import csv
import json
import math
import re
from pathlib import Path

import ezdxf


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
CE_INTERFACE = ROOT / "models/ce_house/ce_house_interface.json"
ME_INTERFACE = ROOT / "models/me_backup_genset/me_backup_genset_interface.json"

ARCH_ONLY_DXF = OUT_DIR / "ee_architecture_only.dxf"
ELEC_ONLY_DXF = OUT_DIR / "ee_electrical_only.dxf"
COMBINED_DXF = OUT_DIR / "ee_combined_overlay.dxf"
LEGACY_DXF = OUT_DIR / "ee_distribution_overlay.dxf"

PANEL_CENTER = (0.0, -4550.0)
PANEL_SIZE = (450.0, 700.0)
PANEL_DATUM_NORMAL = (0.0, 1.0)
SERVICE_ENTRANCE = (0.0, -4800.0)
TRANSFER_CENTER = (650.0, -4550.0)
TRANSFER_SIZE = (420.0, 520.0)
FOOTPRINT_LOCK = [(-4000.0, -5000.0), (4000.0, -5000.0), (4000.0, 6850.0), (-4000.0, 6850.0)]
HOUSE_FOOTPRINT = [(-4000.0, -5000.0), (4000.0, -5000.0), (4000.0, 5000.0), (-4000.0, 5000.0)]
EXTERIOR_INNER_FACES = {
    "front": {"axis": "y", "value": -4800.0, "range": (-3800.0, 3800.0), "normal": (0.0, 1.0)},
    "rear": {"axis": "y", "value": 4800.0, "range": (-3800.0, 3800.0), "normal": (0.0, -1.0)},
    "left": {"axis": "x", "value": -3800.0, "range": (-4800.0, 4800.0), "normal": (1.0, 0.0)},
    "right": {"axis": "x", "value": 3800.0, "range": (-4800.0, 4800.0), "normal": (-1.0, 0.0)},
}

ARCH_LAYERS = {
    "arch_room_fills": 8,
    "arch_base_outline": 8,
    "arch_base_walls": 8,
    "arch_base_partitions": 8,
    "arch_base_doors": 8,
    "arch_base_windows": 8,
    "arch_base_rooms": 8,
    "arch_base_detectors": 8,
    "arch_base_centroids": 8,
    "arch_base_utility_pad": 8,
    "arch_base_service_clearance": 8,
    "arch_base_genset_footprint": 8,
    "arch_footprint_lock": 8,
}

CIRCUIT_ID_RE = re.compile(r"^(?:L\d+|CO\d+|D\d+|ATS)$")
CIRCUIT_ID_ORDER = {"L": 0, "CO": 1, "D": 2, "ATS": 3}

MISSING_ROOM_PATCHES = {
    "upper_left_rear_room": {
        "polygon": [(-3800.0, 1200.0), (-700.0, 1200.0), (-700.0, 4800.0), (-3800.0, 4800.0)],
        "centroid": (-2250.0, 3000.0),
        "basis": "Inferred from CE exterior walls and partition endpoints; absent from CE interface room_polygons and CE DXF rooms layer.",
        "access_point": (-700.0, 3000.0),
    }
}

ELEC_LAYERS = {
    "ee_panel": 1,
    "ee_service_entrance": 1,
    "ee_transfer_switch": 2,
    "ee_breakers": 3,
    "ee_luminaires": 30,
    "ee_switches": 6,
    "ee_outlets": 4,
    "ee_detectors": 140,
    "ee_genset_tie": 10,
    "ee_L1_lighting": 30,
    "ee_L2_lighting": 30,
    "ee_CO1_outlets": 4,
    "ee_CO2_outlets": 4,
    "ee_CO3_outlets": 4,
    "ee_D1_detector_power": 140,
    "ee_home_run_arrows": 7,
    "ee_legend_symbols": 7,
    "ee_circuit_labels": 7,
    "ee_title_block": 8,
}

GLYPHS = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "A": ("111", "101", "111", "101", "101"),
    "C": ("111", "100", "100", "100", "111"),
    "D": ("110", "101", "101", "101", "110"),
    "E": ("111", "100", "110", "100", "111"),
    "G": ("111", "100", "101", "101", "111"),
    "H": ("101", "101", "111", "101", "101"),
    "I": ("111", "010", "010", "010", "111"),
    "L": ("100", "100", "100", "100", "111"),
    "N": ("101", "111", "111", "111", "101"),
    "O": ("111", "101", "101", "101", "111"),
    "P": ("111", "101", "111", "100", "100"),
    "R": ("111", "101", "111", "110", "101"),
    "S": ("111", "100", "111", "001", "111"),
    "T": ("111", "010", "010", "010", "010"),
    "U": ("101", "101", "101", "101", "111"),
    "V": ("101", "101", "101", "101", "010"),
    "W": ("101", "101", "111", "111", "101"),
    "Y": ("101", "101", "010", "010", "010"),
    " ": ("000", "000", "000", "000", "000"),
    "-": ("000", "000", "111", "000", "000"),
}

ROUTE_WIDTHS = {
    "ee_L1_lighting": 35.0,
    "ee_L2_lighting": 35.0,
    "ee_CO1_outlets": 45.0,
    "ee_CO2_outlets": 45.0,
    "ee_CO3_outlets": 45.0,
    "ee_D1_detector_power": 30.0,
    "ee_genset_tie": 85.0,
}

CIRCUITS = [
    {
        "circuit_id": "L1",
        "load": "lighting",
        "room_or_area": "living_kitchen, hallway, bath",
        "va": 600,
        "demand_factor": 1.0,
        "breaker": "UNKNOWN / draft 15 A placeholder",
        "conductor": "UNKNOWN / draft 14 AWG copper placeholder",
        "grounding": "UNKNOWN",
        "notes": "Illustrative lighting circuit only; not code-compliant.",
    },
    {
        "circuit_id": "L2",
        "load": "lighting",
        "room_or_area": "bedrooms",
        "va": 900,
        "demand_factor": 1.0,
        "breaker": "UNKNOWN / draft 15 A placeholder",
        "conductor": "UNKNOWN / draft 14 AWG copper placeholder",
        "grounding": "UNKNOWN",
        "notes": "Illustrative bedroom lighting circuit.",
    },
    {
        "circuit_id": "CO1",
        "load": "convenience outlets",
        "room_or_area": "living_kitchen",
        "va": 1800,
        "demand_factor": 1.0,
        "breaker": "UNKNOWN / draft 20 A placeholder",
        "conductor": "UNKNOWN / draft 12 AWG copper placeholder",
        "grounding": "UNKNOWN",
        "notes": "Convenience outlets at one per 3.5 m nominal wall spacing.",
    },
    {
        "circuit_id": "CO2",
        "load": "convenience outlets",
        "room_or_area": "bedrooms, hallway",
        "va": 1800,
        "demand_factor": 1.0,
        "breaker": "UNKNOWN / draft 20 A placeholder",
        "conductor": "UNKNOWN / draft 12 AWG copper placeholder",
        "grounding": "UNKNOWN",
        "notes": "Convenience outlets at one per 3.5 m nominal wall spacing.",
    },
    {
        "circuit_id": "CO3",
        "load": "bath convenience outlet",
        "room_or_area": "bath",
        "va": 1200,
        "demand_factor": 1.0,
        "breaker": "UNKNOWN / draft 20 A GFCI placeholder",
        "conductor": "UNKNOWN / draft 12 AWG copper placeholder",
        "grounding": "UNKNOWN",
        "notes": "GFCI mention is draft companion data only.",
    },
    {
        "circuit_id": "D1",
        "load": "detector power run",
        "room_or_area": "all detectors",
        "va": 300,
        "demand_factor": 1.0,
        "breaker": "UNKNOWN",
        "conductor": "UNKNOWN",
        "grounding": "UNKNOWN",
        "notes": "Detector power/control behavior UNKNOWN.",
    },
    {
        "circuit_id": "ATS",
        "load": "genset transfer feed",
        "room_or_area": "genset electrical-output datum to transfer switch to panel",
        "va": 6600,
        "demand_factor": 1.0,
        "breaker": "UNKNOWN",
        "conductor": "UNKNOWN",
        "grounding": "UNKNOWN",
        "notes": "Illustrative transfer feed from ME datum; no rating validation.",
    },
]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def rect_points(center: tuple[float, float], size: tuple[float, float]):
    cx, cy = center
    sx, sy = size
    return [
        (cx - sx / 2.0, cy - sy / 2.0),
        (cx + sx / 2.0, cy - sy / 2.0),
        (cx + sx / 2.0, cy + sy / 2.0),
        (cx - sx / 2.0, cy + sy / 2.0),
    ]


def add_closed_poly(msp, layer: str, points):
    msp.add_lwpolyline(list(points), close=True, dxfattribs={"layer": layer})


def add_glyph_label(msp, layer: str, text: str, origin: tuple[float, float], cell: float = 35.0):
    x0, y0 = origin
    cursor = x0
    for char in text.upper():
        glyph = GLYPHS.get(char, GLYPHS[" "])
        for row_idx, row in enumerate(glyph):
            for col_idx, bit in enumerate(row):
                if bit == "1":
                    cx = cursor + col_idx * cell + cell / 2.0
                    cy = y0 - row_idx * cell - cell / 2.0
                    add_closed_poly(msp, layer, rect_points((cx, cy), (cell * 0.82, cell * 0.82)))
        cursor += 4.0 * cell
    return cursor - x0


def segment_ribbon_points(start: tuple[float, float], end: tuple[float, float], width: float):
    sx, sy = start
    ex, ey = end
    dx = ex - sx
    dy = ey - sy
    length = math.hypot(dx, dy)
    if length == 0:
        return None
    nx = -dy / length * width / 2.0
    ny = dx / length * width / 2.0
    return [
        (sx + nx, sy + ny),
        (ex + nx, ey + ny),
        (ex - nx, ey - ny),
        (sx - nx, sy - ny),
    ]


def architecture_line_ribbon_points(start: tuple[float, float], end: tuple[float, float], width: float):
    sx, sy = start
    ex, ey = end
    if abs(sy - ey) < 1e-6 and abs(sy + 5000.0) < 1e-6:
        return [(sx, sy), (ex, ey), (ex, ey + width), (sx, sy + width)]
    if abs(sy - ey) < 1e-6 and abs(sy - 5000.0) < 1e-6:
        return [(sx, sy), (ex, ey), (ex, ey - width), (sx, sy - width)]
    if abs(sx - ex) < 1e-6 and abs(sx + 4000.0) < 1e-6:
        return [(sx, sy), (ex, ey), (ex + width, ey), (sx + width, sy)]
    if abs(sx - ex) < 1e-6 and abs(sx - 4000.0) < 1e-6:
        return [(sx, sy), (ex, ey), (ex - width, ey), (sx - width, sy)]
    return segment_ribbon_points(start, end, width)


def add_route(msp, layer: str, points):
    width = ROUTE_WIDTHS.get(layer, 35.0)
    for start, end in zip(points, points[1:]):
        ribbon = segment_ribbon_points(tuple(start), tuple(end), width)
        if ribbon is not None:
            add_closed_poly(msp, layer, ribbon)


def add_home_run_arrow(msp, layer: str, from_point: tuple[float, float], to_point: tuple[float, float]):
    fx, fy = from_point
    tx, ty = to_point
    dx = tx - fx
    dy = ty - fy
    length = math.hypot(dx, dy)
    if length == 0:
        return
    ux = dx / length
    uy = dy / length
    px = -uy
    py = ux
    tip = (tx, ty)
    back = (tx - ux * 160.0, ty - uy * 160.0)
    add_closed_poly(msp, layer, [(tip), (back[0] + px * 70.0, back[1] + py * 70.0), (back[0] - px * 70.0, back[1] - py * 70.0)])


def circle_as_poly(center: tuple[float, float], radius: float, sides: int = 24):
    cx, cy = center
    return [(cx + math.cos(2.0 * math.pi * i / sides) * radius, cy + math.sin(2.0 * math.pi * i / sides) * radius) for i in range(sides)]


def room_bbox(room: dict):
    pts = room["polygon"]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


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
        if name not in rooms:
            rooms[name] = {
                "polygon": list(room["polygon"]),
                "centroid": tuple(room["centroid"]),
                "source": "inferred_from_ce_geometry",
                "basis": room["basis"],
                "access_point": room["access_point"],
            }
    return rooms


def add_room_fills(msp, rooms: dict):
    for room in rooms.values():
        add_closed_poly(msp, "arch_room_fills", room["polygon"])


def point_in_room(point: tuple[float, float], room: dict, tol: float = 1e-6):
    x, y = point
    x0, y0, x1, y1 = room_bbox(room)
    return x0 - tol <= x <= x1 + tol and y0 - tol <= y <= y1 + tol


def new_doc(layers: dict[str, int]):
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    for layer, color in layers.items():
        if layer not in doc.layers:
            doc.layers.add(layer, color=color)
    return doc


def arch_layer(source_layer: str):
    return {
        "outline": "arch_base_outline",
        "walls": "arch_base_walls",
        "partitions": "arch_base_partitions",
        "doors": "arch_base_doors",
        "windows": "arch_base_windows",
        "rooms": "arch_room_fills",
        "detectors": "arch_base_detectors",
        "centroids": "arch_base_centroids",
        "utility_pad": "arch_base_utility_pad",
        "service_clearance": "arch_base_service_clearance",
        "genset_footprint": "arch_base_genset_footprint",
    }.get(source_layer, "arch_base_outline")


def copy_ce_plan_geometry(msp, ce: dict):
    source = ezdxf.readfile(ROOT / ce["dxf_path"])
    for entity in source.modelspace():
        layer = arch_layer(entity.dxf.layer)
        if entity.dxftype() == "TEXT":
            continue
        if entity.dxftype() == "LWPOLYLINE":
            pts = [(p[0], p[1]) for p in entity.get_points()]
            if entity.closed:
                add_closed_poly(msp, layer, pts)
            else:
                for start, end in zip(pts, pts[1:]):
                    ribbon = segment_ribbon_points(start, end, 30.0)
                    if ribbon is not None:
                        add_closed_poly(msp, layer, ribbon)
        elif entity.dxftype() == "LINE":
            start = (entity.dxf.start.x, entity.dxf.start.y)
            end = (entity.dxf.end.x, entity.dxf.end.y)
            ribbon = architecture_line_ribbon_points(start, end, 35.0)
            if ribbon is not None:
                add_closed_poly(msp, layer, ribbon)
        elif entity.dxftype() == "CIRCLE":
            center = (entity.dxf.center.x, entity.dxf.center.y)
            add_closed_poly(msp, layer, circle_as_poly(center, entity.dxf.radius))
    add_closed_poly(msp, "arch_footprint_lock", FOOTPRINT_LOCK)


def door_lines_from_ce(ce: dict):
    source = ezdxf.readfile(ROOT / ce["dxf_path"])
    doors = []
    for entity in source.modelspace().query('LINE[layer=="doors"]'):
        start = (entity.dxf.start.x, entity.dxf.start.y)
        end = (entity.dxf.end.x, entity.dxf.end.y)
        mid = ((start[0] + end[0]) / 2.0, (start[1] + end[1]) / 2.0)
        doors.append({"start": start, "end": end, "mid": mid})
    return doors


def detector_points(ce: dict):
    return [(item["room"], tuple(item["world_origin"][:2])) for item in ce["detector_placements"]]


def genset_plan_point(ce: dict, me: dict):
    genset_origin = ce["genset_placement"]["world_origin"]
    local = me["named_datums"]["electrical_output_datum"]["origin"]
    return (genset_origin[0] + local[0], genset_origin[1] + local[1])


def route_from_panel(point: tuple[float, float]):
    px, py = PANEL_CENTER
    x, y = point
    spine_x = 0.0
    return [(px, py), (spine_x, py), (spine_x, y), (x, y)]


def lighting_circuit(room_name: str):
    return "ee_L2_lighting" if room_name.startswith("bedroom") else "ee_L1_lighting"


def lighting_circuit_id(room_name: str):
    return "L2" if room_name.startswith("bedroom") else "L1"


def outlet_circuit(room_name: str):
    if room_name == "living_kitchen":
        return "ee_CO1_outlets"
    if room_name == "bath":
        return "ee_CO3_outlets"
    return "ee_CO2_outlets"


def outlet_circuit_id(room_name: str):
    return {"ee_CO1_outlets": "CO1", "ee_CO2_outlets": "CO2", "ee_CO3_outlets": "CO3"}[outlet_circuit(room_name)]


def circuit_layer_for_id(circuit_id: str):
    if circuit_id.startswith("L"):
        return "ee_L1_lighting"
    if circuit_id.startswith("CO"):
        return "ee_CO1_outlets"
    if circuit_id.startswith("D"):
        return "ee_D1_detector_power"
    if circuit_id == "ATS":
        return "ee_genset_tie"
    return "ee_circuit_labels"


def circuit_sort_key(circuit_id: str):
    if circuit_id == "ATS":
        return (CIRCUIT_ID_ORDER["ATS"], 0, circuit_id)
    prefix = "CO" if circuit_id.startswith("CO") else circuit_id[:1]
    suffix = circuit_id[len(prefix):]
    return (CIRCUIT_ID_ORDER.get(prefix, 99), int(suffix) if suffix.isdigit() else 999, circuit_id)


def circuit_ids_from_plan_labels(electrical: dict):
    ids = {
        item["text"]
        for item in electrical.get("labels", [])
        if CIRCUIT_ID_RE.fullmatch(str(item.get("text", "")))
    }
    return sorted(ids, key=circuit_sort_key)


def outlet_label_origin(point: tuple[float, float], circuit: str):
    x, y = point
    width = len(circuit) * 4.0 * 24.0
    if abs(x - 3800.0) < 1e-6:
        return (x - width - 120.0, y + 130.0)
    if abs(x + 3800.0) < 1e-6:
        return (x + 115.0, y + 130.0)
    if abs(y - 4800.0) < 1e-6:
        return (x + 115.0, y - 90.0)
    return (x + 115.0, y + 135.0)


def outlet_points_for_room(room_name: str, room: dict):
    x0, y0, x1, y1 = room_bbox(room)
    points = []
    for face in EXTERIOR_INNER_FACES.values():
        axis = face["axis"]
        value = face["value"]
        lower, upper = face["range"]
        if axis == "y" and (abs(y0 - value) < 1e-6 or abs(y1 - value) < 1e-6):
            start = max(x0 + 350.0, lower)
            end = min(x1 - 350.0, upper)
            if end <= start:
                continue
            length = end - start
            count = max(1, math.ceil(length / 3500.0))
            for idx in range(count):
                t = (idx + 0.5) / count
                points.append((start + length * t, value))
        elif axis == "x" and (abs(x0 - value) < 1e-6 or abs(x1 - value) < 1e-6):
            start = max(y0 + 350.0, lower)
            end = min(y1 - 350.0, upper)
            if end <= start:
                continue
            length = end - start
            count = max(1, math.ceil(length / 3500.0))
            for idx in range(count):
                t = (idx + 0.5) / count
                points.append((value, start + length * t))
    return [{"room": room_name, "point": point, "circuit_layer": outlet_circuit(room_name)} for point in points]


def switch_point_for_door(room_name: str, room: dict, door: dict):
    cx, cy = room["centroid"]
    sx, sy = door["start"]
    ex, ey = door["end"]
    mx, my = door["mid"]
    if abs(sx - ex) < abs(sy - ey):
        x = sx
        y = sy - 150.0 if abs(sy - cy) < abs(ey - cy) else ey + 150.0
    else:
        x = sx - 150.0 if abs(sx - cx) < abs(ex - cx) else ex + 150.0
        y = sy
    x0, y0, x1, y1 = room_bbox(room)
    x = min(max(x, x0), x1)
    y = min(max(y, y0), y1)
    return (x, y)


def switch_points_for_rooms(ce: dict):
    rooms = complete_room_polygons(ce)
    switches = []
    doors = door_lines_from_ce(ce)
    for room_name, room in rooms.items():
        cx, cy = room["centroid"]
        candidates = []
        for door in doors:
            mx, my = door["mid"]
            if point_in_room((mx, my), room, tol=1.0):
                candidates.append(door)
        if not candidates:
            access_point = room.get("access_point")
            if access_point is None:
                continue
            switches.append({"room": room_name, "point": tuple(access_point), "circuit_layer": lighting_circuit(room_name), "basis": "inferred CE access/opening"})
            continue
        door = min(candidates, key=lambda item: math.hypot(item["mid"][0] - cx, item["mid"][1] - cy))
        switches.append({"room": room_name, "point": switch_point_for_door(room_name, room, door), "circuit_layer": lighting_circuit(room_name)})
    return switches


def add_legend(msp, electrical: dict):
    legend_origin = (4300.0, 6500.0)
    circuit_ids = circuit_ids_from_plan_labels(electrical)
    block_height = max(2300.0, 760.0 + len(circuit_ids) * 230.0 + 1100.0)
    center_y = 6500.0 - block_height / 2.0 + 180.0
    add_closed_poly(msp, "ee_title_block", rect_points((5450.0, center_y), (2100.0, block_height)))
    add_glyph_label(msp, "ee_title_block", "EE LEGEND", (4500.0, 6500.0), cell=42.0)
    for idx, code in enumerate(circuit_ids):
        y = legend_origin[1] - 350.0 - idx * 230.0
        layer = circuit_layer_for_id(code)
        add_closed_poly(msp, layer, rect_points((legend_origin[0] + 130.0, y), (260.0, 70.0)))
        add_glyph_label(msp, layer, code, (legend_origin[0] + 360.0, y + 70.0), cell=30.0)
    symbol_y = legend_origin[1] - 520.0 - len(circuit_ids) * 230.0
    add_closed_poly(msp, "ee_luminaires", circle_as_poly((5200.0, symbol_y), 80.0, sides=20))
    add_glyph_label(msp, "ee_legend_symbols", "LUM", (5350.0, symbol_y + 70.0), cell=28.0)
    add_closed_poly(msp, "ee_outlets", rect_points((5200.0, symbol_y - 250.0), (150.0, 90.0)))
    add_glyph_label(msp, "ee_legend_symbols", "OUTLET", (5350.0, symbol_y - 180.0), cell=28.0)
    add_closed_poly(msp, "ee_switches", circle_as_poly((5200.0, symbol_y - 500.0), 70.0, sides=16))
    add_glyph_label(msp, "ee_legend_symbols", "SWITCH", (5350.0, symbol_y - 430.0), cell=28.0)
    add_closed_poly(msp, "ee_panel", rect_points((5200.0, symbol_y - 750.0), (150.0, 210.0)))
    add_glyph_label(msp, "ee_legend_symbols", "PANEL", (5350.0, symbol_y - 680.0), cell=28.0)


def add_electrical_geometry(msp, ce: dict, me: dict):
    rooms = complete_room_polygons(ce)
    output_point = genset_plan_point(ce, me)
    electrical = {
        "luminaires": [],
        "switches": [],
        "outlets": [],
        "detector_runs": [],
        "home_runs": [],
        "labels": [],
    }

    add_closed_poly(msp, "ee_panel", rect_points(PANEL_CENTER, PANEL_SIZE))
    add_glyph_label(msp, "ee_circuit_labels", "PANEL", (PANEL_CENTER[0] - 170.0, PANEL_CENTER[1] + 540.0), cell=24.0)
    electrical["labels"].append({"text": "PANEL", "point": [PANEL_CENTER[0] - 170.0, PANEL_CENTER[1] + 540.0]})
    add_closed_poly(msp, "ee_service_entrance", circle_as_poly(SERVICE_ENTRANCE, 110.0, sides=20))
    add_closed_poly(msp, "ee_transfer_switch", rect_points(TRANSFER_CENTER, TRANSFER_SIZE))
    add_glyph_label(msp, "ee_circuit_labels", "ATS", (TRANSFER_CENTER[0] - 95.0, TRANSFER_CENTER[1] + 390.0), cell=28.0)
    electrical["labels"].append({"text": "ATS", "point": [TRANSFER_CENTER[0] - 95.0, TRANSFER_CENTER[1] + 390.0]})
    for idx in range(8):
        y = PANEL_CENTER[1] - 260.0 + idx * 75.0
        add_closed_poly(msp, "ee_breakers", rect_points((PANEL_CENTER[0], y), (320.0, 42.0)))

    for room_name, room in rooms.items():
        centroid = tuple(room["centroid"])
        layer = lighting_circuit(room_name)
        circuit_id = lighting_circuit_id(room_name)
        add_closed_poly(msp, "ee_luminaires", circle_as_poly(centroid, 130.0, sides=24))
        add_route(msp, layer, route_from_panel(centroid))
        add_home_run_arrow(msp, "ee_home_run_arrows", centroid, PANEL_CENTER)
        add_glyph_label(msp, layer, circuit_id, (centroid[0] + 180.0, centroid[1] + 120.0), cell=32.0)
        electrical["labels"].append({"text": circuit_id, "point": [centroid[0] + 180.0, centroid[1] + 120.0], "room": room_name})
        electrical["luminaires"].append({"room": room_name, "point": list(centroid), "circuit": circuit_id})
        electrical["home_runs"].append({"type": "lighting", "room": room_name, "to_panel": list(PANEL_CENTER)})

    for switch in switch_points_for_rooms(ce):
        point = switch["point"]
        add_closed_poly(msp, "ee_switches", circle_as_poly(point, 80.0, sides=16))
        electrical["switches"].append({"room": switch["room"], "point": list(point), "basis": "beside imported CE door opening"})

    for room_name, room in rooms.items():
        for outlet in outlet_points_for_room(room_name, room):
            point = outlet["point"]
            layer = outlet["circuit_layer"]
            add_closed_poly(msp, "ee_outlets", rect_points(point, (150.0, 90.0)))
            add_route(msp, layer, route_from_panel(point))
            add_home_run_arrow(msp, "ee_home_run_arrows", point, PANEL_CENTER)
            circuit = {"ee_CO1_outlets": "CO1", "ee_CO2_outlets": "CO2", "ee_CO3_outlets": "CO3"}[layer]
            label_origin = outlet_label_origin(point, circuit)
            add_glyph_label(msp, layer, circuit, label_origin, cell=24.0)
            electrical["labels"].append({"text": circuit, "point": list(label_origin), "room": room_name})
            electrical["outlets"].append({"room": room_name, "point": list(point), "circuit": circuit, "spacing_rule": "one per 3.5 m nominal wall length"})

    for room_name, point in detector_points(ce):
        add_closed_poly(msp, "ee_detectors", circle_as_poly(point, 100.0, sides=20))
        add_route(msp, "ee_D1_detector_power", route_from_panel(point))
        add_home_run_arrow(msp, "ee_home_run_arrows", point, PANEL_CENTER)
        add_glyph_label(msp, "ee_D1_detector_power", "D1", (point[0] - 245.0, point[1] - 145.0), cell=24.0)
        electrical["labels"].append({"text": "D1", "point": [point[0] - 245.0, point[1] - 145.0], "room": room_name})
        electrical["detector_runs"].append({"room": room_name, "endpoint": list(point), "circuit": "D1"})

    add_route(msp, "ee_genset_tie", [output_point, (output_point[0], TRANSFER_CENTER[1]), TRANSFER_CENTER, PANEL_CENTER])
    add_closed_poly(msp, "ee_genset_tie", circle_as_poly(output_point, 110.0, sides=20))
    add_glyph_label(msp, "ee_genset_tie", "ATS", (output_point[0] + 160.0, output_point[1] + 120.0), cell=26.0)
    electrical["labels"].append({"text": "ATS", "point": [output_point[0] + 160.0, output_point[1] + 120.0]})

    add_legend(msp, electrical)

    return electrical


def gen_architecture_dxf():
    ce = read_json(CE_INTERFACE)
    doc = new_doc(ARCH_LAYERS)
    add_room_fills(doc.modelspace(), complete_room_polygons(ce))
    copy_ce_plan_geometry(doc.modelspace(), ce)
    return doc


def gen_electrical_dxf():
    ce = read_json(CE_INTERFACE)
    me = read_json(ME_INTERFACE)
    doc = new_doc({**ARCH_LAYERS, **ELEC_LAYERS})
    add_room_fills(doc.modelspace(), complete_room_polygons(ce))
    add_closed_poly(doc.modelspace(), "arch_footprint_lock", FOOTPRINT_LOCK)
    add_electrical_geometry(doc.modelspace(), ce, me)
    return doc


def gen_combined_dxf():
    ce = read_json(CE_INTERFACE)
    me = read_json(ME_INTERFACE)
    doc = new_doc({**ARCH_LAYERS, **ELEC_LAYERS})
    add_room_fills(doc.modelspace(), complete_room_polygons(ce))
    copy_ce_plan_geometry(doc.modelspace(), ce)
    add_electrical_geometry(doc.modelspace(), ce, me)
    return doc


def gen_dxf():
    return gen_combined_dxf()


def load_rows():
    rows = []
    for circuit in CIRCUITS:
        demand_va = circuit["va"] * circuit["demand_factor"]
        rows.append({**circuit, "demand_va": demand_va})
    return rows


def write_companion_files():
    ce = read_json(CE_INTERFACE)
    me = read_json(ME_INTERFACE)
    complete_rooms = complete_room_polygons(ce)
    missing_rooms = [name for name, room in complete_rooms.items() if room.get("source") != "ce_interface"]
    rows = load_rows()
    total_connected = sum(row["va"] for row in rows if row["circuit_id"] != "ATS")
    total_demand = sum(row["demand_va"] for row in rows if row["circuit_id"] != "ATS")
    demand_kva = total_demand / 1000.0
    genset_kva = 8.0
    output_point = genset_plan_point(ce, me)
    electrical_facts = add_electrical_geometry(new_doc(ELEC_LAYERS).modelspace(), ce, me)

    with (OUT_DIR / "ee_load_schedule.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["circuit_id", "load", "room_or_area", "va", "demand_factor", "demand_va", "breaker", "conductor", "grounding", "notes"],
        )
        writer.writeheader()
        writer.writerows(rows)

    meanings = {
        "L1": "Lighting circuit for living_kitchen, hallway, bath, upper_left_rear_room",
        "L2": "Lighting circuit for bedrooms",
        "CO1": "Living/kitchen convenience outlets",
        "CO2": "Bedroom, hallway, and upper_left_rear_room convenience outlets",
        "CO3": "Bath convenience outlet",
        "D1": "Detector power/control run",
        "ATS": "Genset output datum to transfer switch to panel",
    }
    legend = [
        {"code": code, "layer": circuit_layer_for_id(code), "meaning": meanings.get(code, "Circuit label scanned from plan geometry")}
        for code in circuit_ids_from_plan_labels(electrical_facts)
    ]
    (OUT_DIR / "ee_symbol_legend.json").write_text(json.dumps(legend, indent=2) + "\n", encoding="utf-8")

    check = f"""# EE Genset Size Check

Status: DRAFT illustrative companion artifact only. This does not validate code compliance, conductor ampacity, overcurrent protection, voltage drop, fault current, grounding, transfer-switch rating, selective coordination, or generator suitability.

- Draft connected load excluding transfer feed mirror: {total_connected:.0f} VA
- Draft demand load excluding transfer feed mirror: {total_demand:.0f} VA
- Draft demand: {demand_kva:.2f} kVA
- Conceptual genset class: {genset_kva:.2f} kVA
- Draft comparison: {'demand is below 8 kVA class' if demand_kva <= genset_kva else 'demand exceeds 8 kVA class'}

UNKNOWN:
- Service voltage, phase, frequency, grounding, neutral switching, transfer equipment rating, breaker series, conductor type, raceway fill, installation method, ambient correction, and applicable code basis.
"""
    (OUT_DIR / "ee_genset_size_check.md").write_text(check, encoding="utf-8")

    interface = {
        "module": "EE electrical distribution overlay",
        "cad_units": "mm",
        "dxf_paths": {
            "architecture_only": "models/ee_distribution/ee_architecture_only.dxf",
            "electrical_only": "models/ee_distribution/ee_electrical_only.dxf",
            "combined_overlay": "models/ee_distribution/ee_combined_overlay.dxf",
            "legacy_combined": "models/ee_distribution/ee_distribution_overlay.dxf",
        },
        "source_plan_dxf": ce["dxf_path"],
        "architecture_base": {
            "origin": ce["coordinate_system"]["origin"],
            "footprint_polygon": [list(p) for p in FOOTPRINT_LOCK],
            "wall_datums": "UNKNOWN; CE interface did not return explicit wall datum records, so wall/opening geometry was imported from the CE plan DXF.",
            "text_entities_imported": False,
            "ce_exported_room_polygon_count": len(ce["room_polygons"]),
            "ee_completed_room_polygon_count": len(complete_rooms),
            "missing_room_patches": missing_rooms,
        },
        "panel_datum": {
            "center": list(PANEL_CENTER),
            "normal": list(PANEL_DATUM_NORMAL),
            "size": list(PANEL_SIZE),
            "description": "Draft main panel at front entry/hall side.",
        },
        "service_entrance": {"center": list(SERVICE_ENTRANCE)},
        "transfer_switch": {"center": list(TRANSFER_CENTER), "size": list(TRANSFER_SIZE)},
        "genset_output_plan_point": list(output_point),
        "genset_step_path": me["step_path"],
        "circuits": rows,
        "legend_path": "models/ee_distribution/ee_symbol_legend.json",
        "electrical_facts": electrical_facts,
        "device_counts": {
            "ce_exported_rooms": len(ce["room_polygons"]),
            "ee_rendered_rooms": len(complete_rooms),
            "detectors": len(detector_points(ce)),
            "circuits_including_transfer": len(rows),
        },
        "unknowns": [
            "This is a draft illustrative overlay, not code-compliant electrical design.",
            "Voltage, phase, grounding, conductor ampacity, raceway fill, overcurrent coordination, fault current, voltage drop, transfer switching, and permitting are UNKNOWN.",
            "Explicit CE wall datums were not present in the CE interface; imported CE DXF geometry is the locked architectural base.",
            "upper_left_rear_room is inferred from CE wall/partition geometry because CE's exported room_polygons and DXF rooms layer omit that enclosed cell.",
        ],
    }
    (OUT_DIR / "ee_distribution_interface.json").write_text(json.dumps(interface, indent=2) + "\n", encoding="utf-8")
    return None


def write_dxf_views():
    gen_architecture_dxf().saveas(ARCH_ONLY_DXF)
    gen_electrical_dxf().saveas(ELEC_ONLY_DXF)
    gen_combined_dxf().saveas(COMBINED_DXF)
    gen_combined_dxf().saveas(LEGACY_DXF)


if __name__ == "__main__":
    write_dxf_views()
    write_companion_files()

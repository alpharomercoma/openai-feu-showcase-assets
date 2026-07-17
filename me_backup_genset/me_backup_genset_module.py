from __future__ import annotations

from math import cos, radians, sin

from build123d import *
from cadpy.assembly import AssemblyHelper


# Origin: skid footprint center on floor plane.
# XY: skid footprint. +X from radiator end toward electrical/control end. +Z up.

SKID_LENGTH = 1200.0
SKID_WIDTH = 650.0
FLOOR_Z = 0.0


def loc(x: float, y: float, z: float, rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> Location:
    return Location((x, y, z), (rx, ry, rz))


def label(shape, label_text: str, color: Color | None = None):
    shape.label = label_text
    if color is not None:
        shape.color = color
    return shape


def box_at(label_text: str, size: tuple[float, float, float], center: tuple[float, float, float], color: Color, rz: float = 0.0):
    return label(loc(center[0], center[1], center[2], rz=rz) * Box(*size), label_text, color)


def cyl_z(label_text: str, radius: float, height: float, center: tuple[float, float, float], color: Color):
    return label(loc(*center) * Cylinder(radius=radius, height=height), label_text, color)


def cyl_x(label_text: str, radius: float, length: float, center: tuple[float, float, float], color: Color):
    return label(loc(center[0], center[1], center[2], ry=90) * Cylinder(radius=radius, height=length), label_text, color)


def cyl_y(label_text: str, radius: float, length: float, center: tuple[float, float, float], color: Color):
    return label(loc(center[0], center[1], center[2], rx=90) * Cylinder(radius=radius, height=length), label_text, color)


def make_skid_frame():
    steel = Color(0.18, 0.2, 0.2, 1.0)
    parts = [
        box_at("skid_frame:left_longitudinal_rail", (SKID_LENGTH, 60, 70), (0, -275, 45), steel),
        box_at("skid_frame:right_longitudinal_rail", (SKID_LENGTH, 60, 70), (0, 275, 45), steel),
        box_at("skid_frame:front_crossmember", (70, SKID_WIDTH, 60), (-565, 0, 45), steel),
        box_at("skid_frame:rear_crossmember", (70, SKID_WIDTH, 60), (565, 0, 45), steel),
        box_at("skid_frame:center_crossmember", (70, SKID_WIDTH - 120, 50), (0, 0, 55), steel),
        box_at("skid_frame:engine_mount_plate", (360, 300, 18), (-120, -70, 105), Color(0.25, 0.27, 0.27, 1.0)),
        box_at("skid_frame:alternator_mount_plate", (300, 260, 18), (255, -45, 105), Color(0.25, 0.27, 0.27, 1.0)),
    ]
    return parts


def make_av_mounts():
    parts = []
    for index, (x, y) in enumerate(((-435, -235), (-435, 235), (435, -235), (435, 235)), start=1):
        parts.append(cyl_z(f"av_mount:{index}:rubber_body", 38, 45, (x, y, 30.5), Color(0.02, 0.02, 0.02, 1.0)))
        parts.append(cyl_z(f"av_mount:{index}:top_washer", 42, 8, (x, y, 57), Color(0.55, 0.55, 0.52, 1.0)))
        parts.append(cyl_z(f"av_mount:{index}:bottom_washer", 42, 8, (x, y, 4), Color(0.55, 0.55, 0.52, 1.0)))
    return parts


def make_engine():
    dark = Color(0.1, 0.12, 0.13, 1.0)
    alum = Color(0.62, 0.64, 0.63, 1.0)
    parts = [
        box_at("engine:block_crankcase", (300, 230, 190), (-135, -55, 215), dark),
        cyl_z("engine:cylinder_barrel", 70, 210, (-160, -55, 405), alum),
        cyl_z("engine:cylinder_head", 84, 55, (-160, -55, 537.5), alum),
        cyl_z("engine:piston_body_visible", 48, 34, (-160, -55, 420), Color(0.72, 0.72, 0.68, 1.0)),
        cyl_x("engine:crankshaft_stub_to_alternator", 28, 150, (65, -55, 225), Color(0.48, 0.48, 0.46, 1.0)),
        cyl_x("engine:flywheel_coupling_disc", 82, 42, (20, -55, 225), Color(0.16, 0.16, 0.16, 1.0)),
        box_at("engine:intake_manifold_stub", (70, 38, 38), (-250, -180, 310), alum),
        box_at("engine:oil_sump", (260, 210, 55), (-135, -55, 92.5), Color(0.08, 0.08, 0.08, 1.0)),
    ]
    for index, z in enumerate((335, 370, 455, 490), start=1):
        parts.append(cyl_z(f"engine:cylinder_cooling_fin_{index}", 82, 8, (-160, -55, z), Color(0.45, 0.47, 0.46, 1.0)))
    return parts


def make_alternator():
    copper = Color(0.8, 0.42, 0.16, 1.0)
    parts = [
        cyl_x("alternator:stator_housing", 115, 260, (250, -55, 225), Color(0.18, 0.2, 0.23, 1.0)),
        cyl_x("alternator:rotor_body", 65, 285, (250, -55, 225), Color(0.72, 0.72, 0.68, 1.0)),
        cyl_x("alternator:output_shaft_stub", 25, 380, (250, -55, 225), Color(0.45, 0.45, 0.43, 1.0)),
        cyl_x("alternator:rear_end_bell", 118, 38, (399, -55, 225), Color(0.24, 0.27, 0.3, 1.0)),
        cyl_x("alternator:front_end_bell", 118, 38, (101, -55, 225), Color(0.24, 0.27, 0.3, 1.0)),
        cyl_x("alternator:visible_winding_band", 119, 18, (250, -55, 225), copper),
    ]
    return parts


def make_fuel_system():
    parts = [
        box_at("fuel_tank:25l_rectangular_envelope", (430, 230, 250), (60, 210, 255), Color(0.72, 0.18, 0.12, 1.0)),
        cyl_z("fuel_tank:filler_neck", 32, 45, (-95, 210, 402.5), Color(0.5, 0.08, 0.06, 1.0)),
        cyl_z("fuel_tank:filler_cap", 40, 15, (-95, 210, 432.5), Color(0.08, 0.08, 0.08, 1.0)),
        cyl_y("fuel_line:vertical_drop_from_tank", 8, 150, (-150, 107, 160), Color(0.03, 0.03, 0.03, 1.0)),
        cyl_x("fuel_line:run_to_engine", 8, 220, (-250, 38, 160), Color(0.03, 0.03, 0.03, 1.0)),
        cyl_y("fuel_line:engine_inlet_stub", 8, 92, (-360, -8, 160), Color(0.03, 0.03, 0.03, 1.0)),
    ]
    return parts


def make_radiator_and_fan():
    parts = [
        box_at("radiator:core_finned_block", (80, 390, 420), (-470, 0, 360), Color(0.12, 0.14, 0.15, 1.0)),
        box_at("radiator:left_side_tank", (70, 40, 450), (-470, -225, 360), Color(0.18, 0.18, 0.17, 1.0)),
        box_at("radiator:right_side_tank", (70, 40, 450), (-470, 225, 360), Color(0.18, 0.18, 0.17, 1.0)),
        cyl_x("fan:shroud_ring", 155, 24, (-410, 0, 360), Color(0.04, 0.04, 0.045, 1.0)),
        cyl_x("fan:hub", 38, 34, (-392, 0, 360), Color(0.08, 0.08, 0.09, 1.0)),
    ]
    for index, angle in enumerate((0, 60, 120, 180, 240, 300), start=1):
        y = 58 * cos(radians(angle))
        z = 360 + 58 * sin(radians(angle))
        parts.append(label(loc(-380, y, z, rx=angle) * Box(12, 120, 26), f"fan:blade_{index}", Color(0.03, 0.03, 0.035, 1.0)))
    for index, y in enumerate((-150, -75, 0, 75, 150), start=1):
        parts.append(box_at(f"radiator:fin_band_{index}", (84, 8, 410), (-515, y, 360), Color(0.36, 0.38, 0.38, 1.0)))
    return parts


def make_exhaust():
    parts = [
        cyl_y("exhaust:manifold_stub", 24, 130, (-160, -160, 505), Color(0.32, 0.3, 0.28, 1.0)),
        cyl_x("exhaust:pipe_run_to_muffler", 22, 330, (-10, -225, 505), Color(0.32, 0.3, 0.28, 1.0)),
        cyl_x("exhaust:muffler_can", 72, 260, (250, -225, 505), Color(0.28, 0.28, 0.27, 1.0)),
        cyl_x("exhaust:outlet_stub", 24, 130, (445, -225, 505), Color(0.32, 0.3, 0.28, 1.0)),
        cyl_z("exhaust:rain_cap_unknown", 36, 12, (515, -225, 535), Color(0.18, 0.18, 0.17, 1.0)),
    ]
    return parts


def make_control_box():
    parts = [
        box_at("control_box:enclosure", (230, 120, 190), (470, 205, 330), Color(0.12, 0.16, 0.2, 1.0)),
        box_at("control_box:front_panel", (235, 8, 170), (470, 143, 330), Color(0.04, 0.05, 0.06, 1.0)),
        cyl_y("control_box:gauge_1", 22, 10, (420, 137, 365), Color(0.9, 0.9, 0.84, 1.0)),
        cyl_y("control_box:gauge_2", 22, 10, (470, 137, 365), Color(0.9, 0.9, 0.84, 1.0)),
        cyl_y("control_box:emergency_stop_button", 18, 12, (525, 136, 300), Color(0.85, 0.02, 0.02, 1.0)),
        cyl_y("control_box:start_button", 12, 12, (430, 136, 295), Color(0.0, 0.55, 0.08, 1.0)),
        box_at("control_box:terminal_lug_block", (85, 18, 40), (530, 134, 405), Color(0.72, 0.55, 0.18, 1.0)),
    ]
    return parts


def gen_step():
    asm = AssemblyHelper("me_backup_genset")
    for part in (
        make_skid_frame()
        + make_av_mounts()
        + make_engine()
        + make_alternator()
        + make_fuel_system()
        + make_radiator_and_fan()
        + make_exhaust()
        + make_control_box()
    ):
        asm.add(part, part.label)
    return asm.build()

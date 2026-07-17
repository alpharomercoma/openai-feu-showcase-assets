from __future__ import annotations

from math import cos, radians, sin

from build123d import *
from cadpy.assembly import AssemblyHelper


# Origin: PCB center, XY in PCB plane, +Z toward the room-facing dome.
# The ceiling/base mounting datum is the XY plane at CEILING_Z.

PCB_RADIUS = 25.0
PCB_THICKNESS = 1.6
PCB_Z = 0.0

BASE_RADIUS = 34.0
BASE_PLATE_THICKNESS = 2.5
BASE_WALL_HEIGHT = 8.0
BASE_WALL_THICKNESS = 2.5
CEILING_Z = -5.0

DOME_RADIUS = 34.0
DOME_HEIGHT = 26.0
DOME_WALL = 2.5
DOME_Z_MIN = 3.0
DOME_SPHERE_RADIUS = (DOME_RADIUS * DOME_RADIUS + DOME_HEIGHT * DOME_HEIGHT) / (2.0 * DOME_HEIGHT)
DOME_SPHERE_CENTER_Z = DOME_Z_MIN + DOME_HEIGHT - DOME_SPHERE_RADIUS

BOSS_BOLT_CIRCLE_RADIUS = 24.0
BOSS_RADIUS = 4.2
M4_CLEARANCE_DIAMETER = 4.5

BOARD_TOP_Z = PCB_Z + PCB_THICKNESS / 2.0


def loc(x: float, y: float, z: float, rz: float = 0.0):
    return Location((x, y, z), (0, 0, rz))


def label(shape, label_text: str, color: Color | None = None):
    shape.label = label_text
    if color is not None:
        shape.color = color
    return shape


def cylinder_at(
    label_text: str,
    radius: float,
    height: float,
    x: float,
    y: float,
    z: float,
    color: Color,
):
    return label(loc(x, y, z) * Cylinder(radius=radius, height=height), label_text, color)


def box_at(
    label_text: str,
    width: float,
    depth: float,
    height: float,
    x: float,
    y: float,
    z: float,
    color: Color,
    rz: float = 0.0,
):
    return label(loc(x, y, z, rz) * Box(width, depth, height), label_text, color)


def radial_position(radius: float, angle_deg: float, z: float) -> tuple[float, float, float]:
    a = radians(angle_deg)
    return radius * cos(a), radius * sin(a), z


def make_pcb():
    pcb = Cylinder(radius=PCB_RADIUS, height=PCB_THICKNESS)
    return label(pcb, "pcb:50mm_round", Color(0.05, 0.35, 0.13, 1.0))


def make_chamber_parts():
    cx, cy = -12.0, 8.5
    z_shell = BOARD_TOP_Z + 5.0
    parts = []
    shell = Cylinder(radius=10.5, height=9.0) - Cylinder(radius=8.2, height=9.8)
    parts.append(label(loc(cx, cy, z_shell) * shell, "photoelectric_smoke_chamber:outer_labyrinth_shell", Color(0.04, 0.04, 0.04, 1.0)))
    parts.append(cylinder_at("photoelectric_smoke_chamber:top_lip", 10.5, 0.8, cx, cy, BOARD_TOP_Z + 9.9, Color(0.02, 0.02, 0.02, 1.0)))
    parts.append(cylinder_at("photoelectric_smoke_chamber:center_column", 2.8, 8.0, cx, cy, BOARD_TOP_Z + 5.0, Color(0.02, 0.02, 0.02, 1.0)))

    for index, angle in enumerate((15, 75, 135, 195, 255, 315), start=1):
        bx, by, bz = radial_position(5.6, angle, BOARD_TOP_Z + 5.0)
        parts.append(
            box_at(
                f"photoelectric_smoke_chamber:labyrinth_baffle_{index}",
                1.2,
                8.2,
                7.5,
                cx + bx,
                cy + by,
                bz,
                Color(0.01, 0.01, 0.01, 1.0),
                rz=angle,
            )
        )

    ir_led = loc(cx - 6.2, cy, BOARD_TOP_Z + 3.0, 0) * Location((0, 0, 0), (0, 90, 0)) * Cylinder(radius=1.6, height=5.0)
    diode = loc(cx + 6.2, cy + 1.5, BOARD_TOP_Z + 3.0, 0) * Location((0, 0, 0), (0, 90, 25)) * Cylinder(radius=1.4, height=4.0)
    parts.append(label(ir_led, "ir_led_body:through_hole_radial", Color(0.92, 0.08, 0.02, 1.0)))
    parts.append(label(diode, "photodiode_body:through_hole_radial", Color(0.12, 0.12, 0.18, 1.0)))
    return parts


def make_electronics_parts():
    parts = []
    parts.append(box_at("mcu:qfn_unknown_package", 6.0, 6.0, 0.9, 7.0, 3.0, BOARD_TOP_Z + 0.45, Color(0.02, 0.02, 0.025, 1.0)))
    parts.append(box_at("comparator:unknown_package", 5.0, 4.0, 1.2, 8.5, -5.5, BOARD_TOP_Z + 0.6, Color(0.03, 0.03, 0.035, 1.0)))
    parts.append(cylinder_at("piezo_buzzer:16mm:underside", 8.0, 3.2, 0.0, -5.0, -2.7, Color(0.07, 0.07, 0.08, 1.0)))
    parts.append(cylinder_at("status_led:unknown_package", 1.6, 2.4, 14.0, 12.0, BOARD_TOP_Z + 1.2, Color(0.0, 0.85, 0.15, 1.0)))
    parts.append(box_at("thermistor:unknown_package", 3.2, 2.0, 2.4, -18.5, 8.5, BOARD_TOP_Z + 1.2, Color(0.14, 0.09, 0.02, 1.0)))
    parts.append(box_at("screw_terminal:2_pin_unknown_pitch", 10.5, 8.0, 7.0, 8.0, 18.0, BOARD_TOP_Z + 3.5, Color(0.05, 0.35, 0.7, 1.0)))

    holder = Box(36.0, 18.0, 5.0) - Cylinder(radius=8.7, height=38.0).rotate(Axis.X, 90)
    parts.append(label(loc(2.5, -14.0, BOARD_TOP_Z + 2.5, 0) * holder, "cr123a_holder:envelope_unknown", Color(0.13, 0.13, 0.13, 1.0)))
    parts.append(box_at("cr123a_holder:positive_contact", 1.0, 16.0, 4.0, 21.0, -14.0, BOARD_TOP_Z + 2.8, Color(0.75, 0.65, 0.35, 1.0)))
    parts.append(box_at("cr123a_holder:negative_contact", 1.0, 16.0, 4.0, -16.0, -14.0, BOARD_TOP_Z + 2.8, Color(0.75, 0.65, 0.35, 1.0)))

    passive_specs = [
        ("r1_0603", -18, -4, 1.6, 0.8, 0.45),
        ("r2_0603", -15, -4, 1.6, 0.8, 0.45),
        ("r3_0603", -12, -4, 1.6, 0.8, 0.45),
        ("c1_0603", -18, -7, 1.6, 0.8, 0.45),
        ("c2_0603", -15, -7, 1.6, 0.8, 0.45),
        ("c3_0805", -12, -7, 2.0, 1.25, 0.55),
        ("r4_0805", 15, -9, 2.0, 1.25, 0.55),
        ("c4_0805", 18, -9, 2.0, 1.25, 0.55),
        ("r5_0603", 14, -13, 1.6, 0.8, 0.45),
        ("r6_0603", 17, -13, 1.6, 0.8, 0.45),
    ]
    for name, x, y, w, d, h in passive_specs:
        parts.append(box_at(f"passive_body:{name}", w, d, h, x, y, BOARD_TOP_Z + h / 2.0, Color(0.74, 0.69, 0.55, 1.0)))
    return parts


def make_base_parts():
    parts = []
    base_plate = Cylinder(radius=BASE_RADIUS, height=BASE_PLATE_THICKNESS)
    parts.append(label(loc(0, 0, CEILING_Z + BASE_PLATE_THICKNESS / 2.0) * base_plate, "enclosure_base:ceiling_plate", Color(0.86, 0.86, 0.82, 1.0)))

    wall = Cylinder(radius=BASE_RADIUS, height=BASE_WALL_HEIGHT) - Cylinder(radius=BASE_RADIUS - BASE_WALL_THICKNESS, height=BASE_WALL_HEIGHT + 1.0)
    parts.append(label(loc(0, 0, CEILING_Z + BASE_PLATE_THICKNESS + BASE_WALL_HEIGHT / 2.0) * wall, "enclosure_base:side_wall", Color(0.86, 0.86, 0.82, 1.0)))

    for index, angle in enumerate((45, 135, 225, 315), start=1):
        x, y, _ = radial_position(BOSS_BOLT_CIRCLE_RADIUS, angle, 0)
        boss = Cylinder(radius=BOSS_RADIUS, height=4.0) - Cylinder(radius=M4_CLEARANCE_DIAMETER / 2.0, height=5.0)
        parts.append(label(loc(x, y, -3.0) * boss, f"m4_boss:{index}", Color(0.82, 0.82, 0.78, 1.0)))
    return parts


def make_dome_parts():
    parts = []
    outer_sphere = loc(0, 0, DOME_SPHERE_CENTER_Z) * Sphere(radius=DOME_SPHERE_RADIUS)
    inner_sphere = loc(0, 0, DOME_SPHERE_CENTER_Z) * Sphere(radius=DOME_SPHERE_RADIUS - DOME_WALL)
    outer_cap = outer_sphere & loc(0, 0, DOME_Z_MIN) * Box(80.0, 80.0, DOME_HEIGHT, align=(Align.CENTER, Align.CENTER, Align.MIN))
    inner_cap = inner_sphere & loc(0, 0, DOME_Z_MIN - 0.2) * Box(80.0, 80.0, DOME_HEIGHT - DOME_WALL, align=(Align.CENTER, Align.CENTER, Align.MIN))
    dome = outer_cap - inner_cap

    for angle in range(0, 360, 30):
        x, y, z = radial_position(29.5, angle, DOME_Z_MIN + 8.0)
        cutter = loc(x, y, z, angle) * Box(10.0, 2.0, 4.0)
        dome = dome - cutter
    parts.append(label(dome, "enclosure_dome:vented_shell", Color(0.92, 0.92, 0.88, 0.92)))

    skirt = Cylinder(radius=BASE_RADIUS, height=2.5) - Cylinder(radius=BASE_RADIUS - 2.2, height=3.0)
    parts.append(label(loc(0, 0, DOME_Z_MIN + 1.25) * skirt, "enclosure_dome:snap_skirt", Color(0.9, 0.9, 0.86, 1.0)))
    return parts


def gen_step():
    asm = AssemblyHelper("ece_fire_detection_module")
    asm.add(make_pcb(), "pcb")
    for part in make_chamber_parts():
        asm.add(part, part.label)
    for part in make_electronics_parts():
        asm.add(part, part.label)
    for part in make_base_parts():
        asm.add(part, part.label)
    for part in make_dome_parts():
        asm.add(part, part.label)
    return asm.build()

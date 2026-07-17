from __future__ import annotations

import csv
import json
from pathlib import Path


OUT_DIR = Path(__file__).resolve().parent

BBOX_SIZE = [1200.0, 650.0, 585.0]

BOM_ROWS = [
    ("ITEM", "QTY", "DESCRIPTION", "CAD_LABEL", "ENVELOPE_OR_SIZE", "MATERIAL", "STATUS"),
    ("SKID", "1", "Welded skid frame with rails/crossmembers", "skid_frame:*", "1200 x 650 mm assumed footprint", "steel UNKNOWN grade", "assumed"),
    ("AV", "4", "Anti-vibration mount stacks", "av_mount:*", "38 mm rubber body with washers assumed", "rubber/steel UNKNOWN", "representative"),
    ("ENG", "1", "Single-cylinder engine block/crankcase", "engine:block_crankcase", "300 x 230 x 190 mm assumed", "UNKNOWN", "representative"),
    ("CYL", "1", "Cylinder barrel and head", "engine:cylinder_*", "70-84 mm radius bodies, 265 mm stack assumed", "UNKNOWN", "representative"),
    ("PST", "1", "Visible piston body", "engine:piston_body_visible", "48 mm radius x 34 mm assumed", "UNKNOWN", "internal geometry UNKNOWN"),
    ("CRK", "1", "Crankshaft stub and flywheel/coupling", "engine:crankshaft_stub_to_alternator / engine:flywheel_coupling_disc", "representative cylinders", "steel UNKNOWN", "representative"),
    ("ALT", "1", "Alternator stator/rotor/end bells", "alternator:*", "260 mm long stator housing assumed", "UNKNOWN", "windings/ratings UNKNOWN"),
    ("FTK", "1", "25 L fuel tank envelope", "fuel_tank:25l_rectangular_envelope", "430 x 230 x 250 mm, 24.7 L gross envelope", "UNKNOWN", "25 L requested"),
    ("FLN", "1", "Fuel line path", "fuel_line:*", "8 mm radius representative tube segments", "UNKNOWN", "routing representative"),
    ("RAD", "1", "Radiator core and side tanks", "radiator:*", "80 x 470 x 450 mm assumed", "UNKNOWN", "thermal capacity UNKNOWN"),
    ("FAN", "1", "Fan shroud, hub, six blades", "fan:*", "310 mm representative diameter", "UNKNOWN", "airflow UNKNOWN"),
    ("EXH", "1", "Exhaust pipe, muffler, outlet, cap", "exhaust:*", "representative 22-72 mm radius bodies", "UNKNOWN", "emissions/acoustics UNKNOWN"),
    ("CTL", "1", "Control box and panel hardware", "control_box:*", "230 x 120 x 190 mm assumed", "UNKNOWN", "controls/wiring UNKNOWN"),
]

SIZING_NOTE = """# ME Backup Genset Draft Sizing Note

Status: companion mechanical artifact only. CAD validates geometry, placement, bounding box, and visible clearances only. It does not validate engine output, alternator performance, vibration, structural strength, cooling, exhaust, emissions, fuel safety, acoustics, or code compliance.

## Class

- Conceptual class: 8 kVA backup genset.
- Real power estimate, if assuming 0.8 power factor: about 6.4 kW.
- Power factor, voltage, frequency, phase count, alternator winding, governor, and control ratings: UNKNOWN.

## Fuel

- Tank: 25 L requested.
- Draft fuel consumption assumption: about 2.5 L/h at roughly 75% load for planning massing only.
- Draft runtime from that assumption: about 10 h.
- Actual fuel consumption, tank usable volume, fuel type, venting, fire separation, fill/spill details, and certification: UNKNOWN.

## Clearances

- Returned service clearance: 600 mm rectangle around the skid footprint.
- Service-clearance rectangle: 2400 x 1850 mm centered at skid origin.
- Radiator airflow clearance, exhaust hot-zone clearance, combustion-air needs, fuel-code setbacks, and acoustic clearances: UNKNOWN.

## Geometry Assumptions

- Skid footprint: 1200 x 650 mm.
- Coordinate origin: skid center on floor plane.
- Electrical output datum: control/alternator side at [530, 134, 405] mm with +X normal.
- Model is representative solids for layout coordination only.
"""

INTERFACE = {
    "module": "ME backup genset",
    "cad_units": "mm",
    "step_path": "models/me_backup_genset/me_backup_genset_module.step",
    "stl_path": "models/me_backup_genset/me_backup_genset_module.stl",
    "bounding_box_mm": {
        "min": [-600.0, -325.0, 0.0],
        "max": [600.0, 325.0, 585.0],
        "size": BBOX_SIZE,
        "status": "confirmed by CAD inspect",
    },
    "named_datums": {
        "skid_center": {
            "origin": [0.0, 0.0, 0.0],
            "axes": {"x": [1.0, 0.0, 0.0], "y": [0.0, 1.0, 0.0], "z": [0.0, 0.0, 1.0]},
        },
        "floor_mount_plane": {
            "plane": "XY",
            "origin": [0.0, 0.0, 0.0],
            "normal": [0.0, 0.0, 1.0],
            "description": "Skid footprint floor plane for CE host placement.",
        },
        "electrical_output_datum": {
            "origin": [530.0, 134.0, 405.0],
            "normal": [1.0, 0.0, 0.0],
            "description": "Representative output lug block on control panel; electrical rating UNKNOWN.",
        },
    },
    "footprint_polygon_mm": [
        [-600.0, -325.0],
        [600.0, -325.0],
        [600.0, 325.0],
        [-600.0, 325.0],
    ],
    "required_clearances_mm": {
        "service_clearance_rect": {
            "min": [-1200.0, -925.0],
            "max": [1200.0, 925.0],
            "size": [2400.0, 1850.0],
            "basis": "600 mm added to each side of the 1200 x 650 mm skid footprint",
        },
        "radiator_airflow": "UNKNOWN; not CAD-validated",
        "exhaust_hot_zone": "UNKNOWN; not CAD-validated",
        "fuel_service": "UNKNOWN; not CAD-validated",
    },
    "mounting_points": [
        {"name": "av_mount_1", "center": [-435.0, -235.0, 0.0]},
        {"name": "av_mount_2", "center": [-435.0, 235.0, 0.0]},
        {"name": "av_mount_3", "center": [435.0, -235.0, 0.0]},
        {"name": "av_mount_4", "center": [435.0, 235.0, 0.0]},
    ],
    "unknowns": [
        "Engine internals, exact displacement, compression, governor, starter, lubrication, and mounts UNKNOWN",
        "Alternator windings, insulation, voltage, phase, frequency, AVR, and terminals UNKNOWN",
        "Materials, fasteners, weld details, structural capacity, vibration, thermal behavior, emissions, acoustics, and code compliance UNKNOWN",
    ],
}


def write_outputs() -> None:
    with (OUT_DIR / "me_backup_genset_bom.csv").open("w", newline="", encoding="utf-8") as handle:
        csv.writer(handle).writerows(BOM_ROWS)
    (OUT_DIR / "me_backup_genset_sizing_note.md").write_text(SIZING_NOTE, encoding="utf-8")
    (OUT_DIR / "me_backup_genset_interface.json").write_text(json.dumps(INTERFACE, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    write_outputs()

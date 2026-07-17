from __future__ import annotations

import csv
import json
from pathlib import Path


OUT_DIR = Path(__file__).resolve().parent

SCHEMATIC = """# ECE Fire-Detection Module Schematic

Status: companion design artifact only. This file does not validate circuit behavior, alarm performance, regulatory compliance, battery runtime, or detector sensitivity.

Power:
- J1.1 / B1+ -> VBAT
- J1.2 / B1- -> GND
- VBAT -> U1 VDD, U2 VCC, LED1 anode resistor, BZ1 positive drive
- GND -> U1 VSS, U2 GND, sensor returns

Smoke sensing:
- U1 GPIO_IR -> R1 -> D1 IR LED -> GND
- Q1 photodiode cathode -> U2 comparator input plus
- Q1 photodiode anode -> GND
- R2/R3 form comparator threshold divider from VBAT to GND into U2 input minus
- U2 output -> U1 GPIO_SMOKE

Heat sensing:
- TH1 thermistor and R4 form divider between VBAT and GND
- Divider midpoint -> U1 ADC_HEAT

Indicators and alarm:
- U1 GPIO_LED -> R5 -> LED1 -> GND
- U1 GPIO_BUZZ -> driver node -> BZ1 piezo buzzer -> GND

External/maintenance:
- J1 two-pin screw terminal provides battery/external supply connection only in this geometric brief.

UNKNOWN:
- Exact MCU, comparator, photodiode, IR LED, piezo driver topology, terminal pitch, battery-holder part number, thresholds, and all certified detector performance parameters.
"""

NETLIST = {
    "status": "companion design artifact only; electrical behavior not CAD-validated",
    "nets": {
        "VBAT": ["J1.1", "B1.POS", "U1.VDD", "U2.VCC", "R2.1", "R4.1", "BZ1.1"],
        "GND": ["J1.2", "B1.NEG", "U1.VSS", "U2.GND", "D1.K", "Q1.A", "R3.2", "TH1.2", "LED1.K", "BZ1.2"],
        "IR_DRIVE": ["U1.GPIO_IR", "R1.1"],
        "IR_LED_A": ["R1.2", "D1.A"],
        "PHOTO_SENSE": ["Q1.K", "U2.IN_PLUS"],
        "SMOKE_THRESHOLD": ["R2.2", "R3.1", "U2.IN_MINUS"],
        "SMOKE_DIGITAL": ["U2.OUT", "U1.GPIO_SMOKE"],
        "HEAT_DIVIDER": ["R4.2", "TH1.1", "U1.ADC_HEAT"],
        "STATUS_LED": ["U1.GPIO_LED", "R5.1"],
        "STATUS_LED_A": ["R5.2", "LED1.A"],
        "BUZZER_DRIVE": ["U1.GPIO_BUZZ", "BZ1.1"],
    },
    "unknowns": [
        "Exact MCU pinout UNKNOWN",
        "Exact comparator pinout UNKNOWN",
        "Exact values and thresholds UNKNOWN",
        "Piezo driver circuit UNKNOWN",
    ],
}

BOM_ROWS = [
    ("REF", "QTY", "DESCRIPTION", "PACKAGE_OR_ENVELOPE", "CAD_LABEL", "MATERIAL", "STATUS"),
    ("PCB1", "1", "50 mm round populated PCB", "50 mm dia x 1.6 mm", "pcb:50mm_round", "FR4 UNKNOWN grade", "specified diameter"),
    ("CH1", "1", "Photoelectric smoke chamber shell", "21 mm dia x 9 mm assumed", "photoelectric_smoke_chamber:outer_labyrinth_shell", "black plastic UNKNOWN", "assumed"),
    ("CHB1-6", "6", "Internal labyrinth baffle bodies", "1.2 x 8.2 x 7.5 mm assumed", "photoelectric_smoke_chamber:labyrinth_baffle_*", "black plastic UNKNOWN", "assumed"),
    ("D1", "1", "IR LED body", "UNKNOWN radial body envelope", "ir_led_body:through_hole_radial", "UNKNOWN", "package UNKNOWN"),
    ("Q1", "1", "Photodiode body", "UNKNOWN radial body envelope", "photodiode_body:through_hole_radial", "UNKNOWN", "package UNKNOWN"),
    ("U1", "1", "MCU", "QFN UNKNOWN size; 6 x 6 x 0.9 mm CAD envelope", "mcu:qfn_unknown_package", "UNKNOWN", "package UNKNOWN"),
    ("U2", "1", "Comparator", "UNKNOWN; 5 x 4 x 1.2 mm CAD envelope", "comparator:unknown_package", "UNKNOWN", "package UNKNOWN"),
    ("R/C", "10", "0603/0805 passive bodies", "0603 and 0805 CAD envelopes", "passive_body:*", "ceramic/resistive UNKNOWN", "values UNKNOWN"),
    ("BZ1", "1", "Piezo buzzer, PCB underside", "16 mm dia x 3.2 mm assumed", "piezo_buzzer:16mm:underside", "UNKNOWN", "diameter specified"),
    ("LED1", "1", "Status LED", "UNKNOWN; 3.2 mm dia CAD envelope", "status_led:unknown_package", "UNKNOWN", "package UNKNOWN"),
    ("TH1", "1", "Thermistor for heat", "UNKNOWN; 3.2 x 2.0 x 2.4 mm CAD envelope", "thermistor:unknown_package", "UNKNOWN", "package UNKNOWN"),
    ("J1", "1", "2-pin screw terminal", "UNKNOWN pitch; 10.5 x 8 x 7 mm CAD envelope", "screw_terminal:2_pin_unknown_pitch", "UNKNOWN", "pitch UNKNOWN"),
    ("B1", "1", "CR123A battery holder", "UNKNOWN holder; 36 x 18 x 5 mm CAD envelope", "cr123a_holder:envelope_unknown", "UNKNOWN", "part number UNKNOWN"),
    ("BASE", "1", "Ceiling base and side wall", "68 mm dia assumed", "enclosure_base:*", "plastic UNKNOWN", "assumed"),
    ("DOME", "1", "Vented dome shell", "68 mm dia x 26 mm cap assumed", "enclosure_dome:vented_shell", "plastic UNKNOWN", "assumed"),
    ("BOSS", "4", "M4 mounting bosses", "M4 clearance 4.5 mm, 48 mm bolt circle assumed", "m4_boss:*", "plastic UNKNOWN", "M4 specified; layout assumed"),
]

INTERFACE = {
    "module": "ECE fire-detection module",
    "cad_units": "mm",
    "step_path": "models/ece_fire_detection/ece_fire_detection_module.step",
    "stl_path": "models/ece_fire_detection/ece_fire_detection_module.stl",
    "bounding_box_mm": {
        "min": [-34.0, -33.904929, -5.0],
        "max": [34.0, 33.904929, 29.0],
        "size": [68.0, 67.809858, 34.0],
    },
    "named_datums": {
        "pcb_center": {"origin": [0.0, 0.0, 0.0], "normal": [0.0, 0.0, 1.0]},
        "ceiling_mount_datum": {
            "plane": "XY",
            "origin": [0.0, 0.0, -5.0],
            "normal": [0.0, 0.0, -1.0],
            "description": "Back face of ceiling base plate; mate to CE ceiling host.",
        },
        "room_facing_axis": {"origin": [0.0, 0.0, 0.0], "direction": [0.0, 0.0, 1.0]},
    },
    "mounting_points": [
        {"name": "m4_boss_1", "center": [16.970563, 16.970563, -5.0], "clearance_diameter": 4.5},
        {"name": "m4_boss_2", "center": [-16.970563, 16.970563, -5.0], "clearance_diameter": 4.5},
        {"name": "m4_boss_3", "center": [-16.970563, -16.970563, -5.0], "clearance_diameter": 4.5},
        {"name": "m4_boss_4", "center": [16.970563, -16.970563, -5.0], "clearance_diameter": 4.5},
    ],
    "connector_position": {
        "name": "J1_2_pin_screw_terminal",
        "center": [8.0, 18.0, 4.3],
        "envelope_mm": [10.5, 8.0, 7.0],
        "orientation": "+Y board edge, wire entry UNKNOWN",
    },
    "footprint_polygon_mm": [
        [34.0, 0.0],
        [24.041631, 24.041631],
        [0.0, 34.0],
        [-24.041631, 24.041631],
        [-34.0, 0.0],
        [-24.041631, -24.041631],
        [0.0, -34.0],
        [24.041631, -24.041631],
    ],
    "required_clearances_mm": {
        "radial_keepout_from_module_center": 36.0,
        "room_side_depth_from_ceiling_mount_datum": 34.0,
        "connector_service_keepout": {"center": [8.0, 23.0, 4.3], "size": [14.0, 14.0, 10.0], "status": "assumed"},
        "smoke_vent_external_clearance": "UNKNOWN; detector airflow/code clearance not CAD-validated",
    },
    "unknowns": [
        "Exact component manufacturers and packages UNKNOWN unless stated",
        "Electrical behavior, sensitivity, alarm audibility, thermal behavior, and code compliance not validated by CAD",
        "Material and manufacturing process UNKNOWN",
    ],
}


def write_outputs() -> None:
    (OUT_DIR / "ece_fire_detection_schematic.md").write_text(SCHEMATIC, encoding="utf-8")
    (OUT_DIR / "ece_fire_detection_netlist.json").write_text(json.dumps(NETLIST, indent=2) + "\n", encoding="utf-8")
    (OUT_DIR / "ece_fire_detection_interface.json").write_text(json.dumps(INTERFACE, indent=2) + "\n", encoding="utf-8")
    with (OUT_DIR / "ece_fire_detection_bom.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerows(BOM_ROWS)


if __name__ == "__main__":
    write_outputs()

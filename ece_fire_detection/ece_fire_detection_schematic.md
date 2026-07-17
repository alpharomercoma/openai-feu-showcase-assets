# ECE Fire-Detection Module Schematic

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

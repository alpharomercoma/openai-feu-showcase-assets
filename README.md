# FEU Showcase Assets — Multidisciplinary Engineering Models

CAD models and companion engineering artifacts for a single-family house
showcase, with one asset package per engineering discipline. All packages
share the same house envelope (8 m × 10 m footprint, 2.7 m wall height),
the same coordinate system (origin at the house envelope center on the
floor plane, Z up), and millimeter units.

## Repository layout

| Folder | Discipline | Contents |
|---|---|---|
| `ce_house/` | Civil Engineering | House structure and floor plan: STEP solid, GLB massing, DXF module drawing, parametric Python source |
| `cpe_intruder_detection/` | Computer Engineering | Intruder detection system: contact pair, PIR corner, and wall keypad sensor modules, whole-house placement model, zone map |
| `ece_fire_detection/` | Electronics Engineering | Fire detection module: detector geometry (STEP/STL), BOM, netlist, schematic notes |
| `ee_distribution/` | Electrical Engineering | Power distribution overlay: architecture / electrical / combined DXF layers, load schedule, symbol legend, geometry audits |
| `me_backup_genset/` | Mechanical Engineering | Backup generator set: genset module (STEP/STL), BOM, draft sizing note (8 kVA class) |

## File conventions

Each package follows the same pattern:

- `*_module.py` — parametric Python CAD source (STEP-first workflow); the
  geometry is regenerated from this script.
- `*_module.step` — the authoritative solid model exported from the source.
- `*.glb` / `*.stl` — secondary visual / mesh exports of the same geometry.
- `*.dxf` — 2D drawings and overlays.
- `*_interface.json` — the package's interface contract: units, coordinate
  system, envelope and bounding box, room polygons, and file paths that
  downstream packages rely on.
- `*_snapshot_job.json` — snapshot/render job definition for the CAD viewer
  (output goes to the git-ignored `snapshots/` directory).
- `*_bom.csv`, `*_schematic.md`, `*_sizing_note.md`, `*_audit.json` —
  discipline-specific companion artifacts (bills of materials, schematic
  and sizing notes, geometry audit reports).

## Scope

The CAD artifacts validate geometry, placement, bounding boxes, and visible
clearances only. Companion notes (sizing, schematics, load schedules) are
conceptual drafts — they do not constitute validated engineering design or
code-compliance analysis.

## Miscellaneous

- `install.ps1` — Windows installer script for the Codex CLI (tooling used
  alongside these assets).
- `alpha.zip` (git-ignored) — packaging archive bundling the same five
  asset folders.

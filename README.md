# 3d-print-skill

A Claude Code skill for 3D printing workflows. Searches for real specs before modeling, generates manifold-safe output for Bambu Studio, PrusaSlicer, and Cura.

## The problem it solves

AI-assisted modeling has two failure modes: fabricated dimensions, and non-manifold geometry. This skill enforces a workflow that avoids both — search first, build with `manifold3d`, validate before slicing.

## Install

```bash
pip install manifold3d trimesh numpy requests

ln -sf /path/to/3d-print-skill ~/.claude/skills/3d-print
```

After installing, Claude Code picks up the skill automatically. Say "3D print a lens cap" or "make a printable bracket" and the workflow starts.

## Workflow

**1. Search for real specs**
```bash
python3 scripts/search_specs.py "Canon EF 40mm f2.8 outer diameter"
```
Results are cached to `specs_cache.json` for 30 days.

**2. Generate the model**
```bash
python3 scripts/generate_model.py \
  --outer-diameter 67.5 \
  --inner-diameter 58.0 \
  --height 8.0 \
  --name lens_ring \
  --output output/
```
Outputs `lens_ring.3mf` (primary) and `lens_ring.stl` (fallback).

**3. Validate**
```bash
python3 scripts/validate_mesh.py output/lens_ring.stl
```
Checks: watertight, consistent normals, positive volume, no degenerate faces, no duplicates, reasonable size.

**4. Slice**
Import the `.3mf` into Bambu Studio / PrusaSlicer / Cura. Expected: 0 errors.

## Presets

```bash
python3 scripts/generate_model.py --preset cube    # 20mm calibration cube
python3 scripts/generate_model.py --preset tube    # hollow cylinder
python3 scripts/generate_model.py --preset bracket # box with through-hole
```

## Why manifold3d

`numpy-stl` and raw STL boolean operations don't guarantee watertight output. `manifold3d` does — mathematically. This eliminates the "244 non-manifold edges" class of errors in Bambu Studio.

## Reference files

| File | Contents |
|------|----------|
| `references/formats.md` | STL vs 3MF vs STEP |
| `references/tolerances.md` | FDM accuracy, shrinkage, fit clearances |
| `references/design-rules.md` | Manifold rules, wall thickness, overhang limits |

Key tolerances for FDM (0.4mm nozzle, PLA/PETG):
- Holes: add +0.1–0.2mm radius compensation
- Press fit: reduce mating hole by 0.1–0.3mm
- Sliding fit: add +0.2mm clearance per side
- Max overhang without supports: 45° (PETG), 50° (PLA)
- Min wall: 1.2mm (3 perimeters)

## Calibration

Print `assets/calibration_cube.scad` first. Measure with calipers, calculate your printer's actual hole compensation, update `references/tolerances.md` with real values.

## Dependencies

```
manifold3d   — guaranteed manifold boolean operations
trimesh      — mesh validation and repair
numpy        — geometry math
requests     — spec search
```

## License

MIT

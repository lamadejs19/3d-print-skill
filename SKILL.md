---
name: 3d-print
version: 0.1.0
description: Search-first 3D printing workflow — finds real specs before modeling, generates manifold-safe models for Bambu Studio / PrusaSlicer / Cura / Fusion 360
triggers:
  - "3D print"
  - "create STL"
  - "generate model for printing"
  - "design for 3D printing"
  - "make a 3D printable"
  - "print this part"
  - "3d printable"
  - "slicer"
  - "FDM"
  - "print bracket"
  - "print mount"
  - "print enclosure"
---

# 3D Print Skill

## Purpose

Generate physically accurate, print-ready 3D models without fabricating dimensions.
Always search for real specs first. Never guess measurements.

---

## Workflow

### Step 1 — Search for real specs
```bash
python3 scripts/search_specs.py "Canon EF 40mm f2.8 lens outer diameter"
```
Result is cached to `specs_cache.json`. Use returned dimensions in Step 2.

### Step 2 — Generate the model
```bash
python3 scripts/generate_model.py \
  --outer-diameter 67.5 \
  --name "lens_cap" \
  --output output/
```
Produces `output/lens_cap.3mf` (primary) and `output/lens_cap.stl` (fallback).

### Step 3 — Validate the mesh
```bash
python3 scripts/validate_mesh.py output/lens_cap.stl
```
Must pass all checks before sending to slicer.

### Step 4 — Slice
Import `.3mf` into Bambu Studio / PrusaSlicer / Cura.
Expected: 0 non-manifold errors, 0 open edges.

---

## Reference Files

| File | Contents |
|------|----------|
| `references/formats.md` | STL vs 3MF vs STEP — when to use each |
| `references/tolerances.md` | FDM accuracy, shrinkage, fit clearances |
| `references/design-rules.md` | Manifold rules, wall thickness, overhang limits |

---

## Key Constraints

- **No fabricated dimensions** — always run `search_specs.py` first
- **manifold3d for generation** — guarantees no non-manifold edges
- **3MF primary output** — ISO/IEC 25422:2025, manifold-safe, Bambu/Prusa/Cura compatible
- **Validate before slicing** — `validate_mesh.py` must pass

---

## Common Errors

| Error | Cause | Fix |
|-------|-------|-----|
| "244 non-manifold edges" in Bambu | STL generated with numpy-stl or bad boolean | Regenerate with `manifold3d` |
| Hole too tight | FDM shrinks holes | Add +0.1–0.2mm compensation (see tolerances.md) |
| Part snaps during press fit | No interference margin | Use 0.1–0.3mm interference (see tolerances.md) |
| Overhangs fail | >45° without supports | Redesign or add supports in slicer |

---

## Install

```bash
ln -sf /Users/edwinj/Edwin/second-brain/01-projects/3d-print-skill \
       ~/.claude/skills/3d-print
```

## Dependencies

```bash
pip install manifold3d trimesh numpy requests
```

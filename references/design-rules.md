# 3D Printing Design Rules

## Manifold Requirements

A mesh must be **manifold (watertight)** to slice correctly.

### Definition
A manifold mesh satisfies:
1. **Watertight** — every edge is shared by exactly 2 faces (no holes/gaps)
2. **Consistent normals** — all face normals point outward
3. **No self-intersections** — faces don't pass through other faces
4. **No duplicate vertices** — all vertices are unique
5. **No degenerate faces** — no zero-area triangles

### Why It Matters
Non-manifold meshes cause:
- "N non-manifold edges" errors in Bambu Studio / PrusaSlicer
- Slicer generates incorrect toolpaths
- Missing walls, unfilled volumes, or broken layers in the print

### How to Guarantee Manifold Output
Use `manifold3d` library (Python) — all boolean operations output guaranteed manifold geometry:
```python
import manifold3d as m3d
result = m3d.Manifold.cube([x, y, z]) - m3d.Manifold.cylinder(r, h)
# result is guaranteed manifold
```

Do NOT use:
- `numpy-stl` for geometry construction (no manifold guarantee)
- Raw STL concatenation
- Boolean operations in trimesh (can produce non-manifold)

---

## Minimum Feature Sizes

| Feature | Minimum Size | Notes |
|---------|-------------|-------|
| Through-hole | 1.5mm diameter | Smaller holes fill with material |
| Pin/post | 1.0mm diameter | Below this, usually breaks during support removal |
| Gap/slot | 0.4mm | Limited by nozzle diameter |
| Text height | 3.0mm | Smaller text loses legibility |
| Embossed text depth | 0.4mm | One layer minimum |
| Thread pitch | M3 or larger | M2 technically possible but fragile |

---

## Layer Orientation Strategy

FDM parts are **anisotropic** — strongest along XY, weakest in Z.

### Rule: Orient for load direction
- **Tensile loads**: align so load is along XY layers, not Z
- **Shear loads**: layer splits are the weakest point — avoid shear parallel to Z
- **Brackets/hooks**: print upright so load pulls along layer bonds

### Specific Orientations
| Part Type | Recommended Orientation |
|-----------|------------------------|
| Bracket with hole | Flat (hole horizontal) — better layer bonding around hole |
| Clip/snap fit | Upright — flex is along XY |
| Shaft coupling | Upright — torque is XY-dominant |
| Flat plate | Flat — maximize surface area per layer |

---

## Overhang Management

### Without supports (self-supporting):
- Maximum overhang: 45° for PETG, 50° for PLA
- Bridging: up to 50mm unsupported (PLA) — add extra cooling

### Design techniques to avoid supports:
1. **Chamfer instead of horizontal lip** — replace 90° overhangs with 45° chamfer
2. **Teardrop holes** — for horizontal holes, use teardrop shape (top = 45° point)
3. **Split and bond** — print in two orientations, glue or use mechanical joint
4. **Self-supporting arch** — arched bridges need no supports if curve is gradual

---

## Wall Thickness

| Scenario | Minimum Thickness |
|----------|-----------------|
| Decorative / non-structural | 0.8mm (2 perimeters) |
| Functional parts | 1.2mm (3 perimeters) |
| Structural / load-bearing | 1.6–2.4mm (4–6 perimeters) |
| Enclosures with snap fits | 2.0mm minimum at snap |

All values based on 0.4mm nozzle. Scale proportionally for other nozzle sizes.

---

## Support Structure Rules

- Avoid supports inside enclosed spaces (hard to remove)
- Minimum support contact: 0.1mm Z gap (for PETG) to allow clean removal
- Interface layer: use soluble PVA or HIPS if dual extrusion available
- For Bambu AMS: use PA-CF as support interface on smooth surfaces

---

## Boolean Operation Checklist

Before exporting:
- [ ] All booleans complete (no pending subtract/union operations)
- [ ] No zero-thickness walls from boolean edge-cases
- [ ] Verify in `validate_mesh.py` — all checks pass
- [ ] Visual inspection in slicer — no missing geometry

---

## Common Geometry Anti-patterns

| Anti-pattern | Problem | Fix |
|-------------|---------|-----|
| Two faces coplanar | Z-fighting / slicer confusion | Offset by 0.01mm |
| Inverted normals on inner cavity | Slicer treats cavity as solid | Fix with trimesh `fix_normals()` |
| Extremely thin wall from tight boolean | Prints as air | Add min 0.4mm clearance |
| Floating geometry | Disconnected island | Merge or delete floating part |
| Too many triangles | Slow slicing | Decimate to <500k triangles for typical parts |

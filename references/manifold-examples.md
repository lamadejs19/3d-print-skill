# manifold3d API Reference for 3D Printing

Use this file when writing custom build scripts for shapes not covered by `generate_model.py` presets.
All operations output guaranteed manifold geometry.

Install: `pip install manifold3d`

```python
import manifold3d as m3d
import numpy as np
```

---

## Primitives

```python
# Box (centered at origin)
box = m3d.Manifold.cube([width, depth, height], center=True)

# Cylinder / cone
cyl = m3d.Manifold.cylinder(
    height=20.0,
    radius_low=10.0,
    radius_high=10.0,   # set different from radius_low for cone
    circular_segments=64,
    center=False,        # default: base at z=0
)

# Sphere
sph = m3d.Manifold.sphere(radius=5.0, circular_segments=32)

# Tetrahedron (useful for structural supports)
tet = m3d.Manifold.tetrahedron()
```

---

## Boolean Operations

```python
union    = a + b          # or a.boolean(b, m3d.OpType.Add)
subtract = a - b          # or a.boolean(b, m3d.OpType.Subtract)
intersect = a ^ b         # or a.boolean(b, m3d.OpType.Intersect)
```

**Z-offset rule**: when subtracting, always translate the tool body by ±0.1mm in Z
so it protrudes past the face. Prevents watertight failures from flush faces.

```python
# Correct: hole through a 10mm box
box = m3d.Manifold.cube([20, 20, 10])
hole = m3d.Manifold.cylinder(height=10.2, radius_low=3.0, circular_segments=32)
result = box - hole.translate([10, 10, -0.1])
```

---

## Transforms

```python
m.translate([x, y, z])
m.rotate([rx, ry, rz])        # degrees
m.scale([sx, sy, sz])
m.scale(uniform_factor)       # uniform scale
m.mirror([nx, ny, nz])        # mirror across plane defined by normal
```

Chain transforms: `m.translate([0,0,5]).rotate([0,0,45])`

---

## 2D → 3D: Extrusion

Extrude a 2D polygon along Z.

```python
# Cross-section polygon (list of [x, y] points, CCW winding)
cross_section = m3d.CrossSection([[
    [0, 0], [20, 0], [20, 10], [10, 15], [0, 10]
]])

extruded = m3d.Manifold.extrude(
    crossSection=cross_section,
    height=5.0,
    n_divisions=0,     # 0 = straight extrude
    twist_degrees=0.0, # spiral twist
    scale_top=[1.0, 1.0],  # scale cross-section at top (taper)
)
```

**Tapered hook example:**
```python
hook_profile = m3d.CrossSection([[[0,0],[8,0],[8,6],[4,10],[0,6]]])
hook = m3d.Manifold.extrude(hook_profile, height=4.0, scale_top=[0.7, 0.7])
```

---

## 2D → 3D: Revolve

Rotate a 2D profile around the Y axis to create a solid of revolution.
Use for: vases, lens rings, knobs, bowls, bottles.

```python
# Profile must be in the x≥0 half-plane (x is radius, y is height)
profile = m3d.CrossSection([[
    [10, 0],   # inner bottom
    [15, 0],   # outer bottom
    [15, 8],   # outer top
    [10, 8],   # inner top
]])

ring = m3d.Manifold.revolve(
    crossSection=profile,
    circular_segments=64,
    revolve_degrees=360.0,  # < 360 for partial arc
)
```

**Lens cap ring example:**
```python
# Outer diameter 67.5mm, inner 65.5mm, height 8mm
profile = m3d.CrossSection([[
    [32.75, 0],
    [33.75, 0],
    [33.75, 8],
    [32.75, 8],
]])
ring = m3d.Manifold.revolve(profile, circular_segments=128)
```

---

## Convex Hull

Wraps a set of manifolds or points in their convex hull. Useful for organic shapes.

```python
hull = m3d.Manifold.batch_hull([
    m3d.Manifold.sphere(3).translate([0, 0, 0]),
    m3d.Manifold.sphere(3).translate([20, 0, 0]),
    m3d.Manifold.sphere(2).translate([10, 0, 15]),
])
```

---

## Chamfer and Fillet (via offset cross-section)

manifold3d doesn't have a direct chamfer/fillet primitive, but you can achieve them
by offsetting the 2D cross-section before extruding.

```python
# Square with chamfered corners
square = m3d.CrossSection.square([20, 20], center=True)
chamfered = square.offset(-2.0, m3d.JoinType.Miter)  # shrink by 2mm at corners
part = m3d.Manifold.extrude(chamfered, height=10.0)

# Rounded corners (fillet)
rounded = square.offset(-2.0, m3d.JoinType.Round, miter_limit=1.2, circular_segments=16)
part_rounded = m3d.Manifold.extrude(rounded, height=10.0)
```

---

## Snap-Fit Tabs

Classic cantilevered snap-fit. Print with tab deflection along XY (not Z) for strength.

```python
def snap_tab(
    length=8.0,    # cantilever length
    width=4.0,     # tab width
    thickness=1.5, # tab thickness (1.5mm = ~3 perimeters)
    hook=0.8,      # hook engagement depth
) -> m3d.Manifold:
    # Cantilever beam
    beam = m3d.Manifold.cube([length, width, thickness])
    # Hook ramp (wedge on end)
    ramp = m3d.Manifold.extrude(
        m3d.CrossSection([[[0,0],[hook,0],[0,thickness]]]),
        height=width,
    ).rotate([90,0,0]).translate([length, width, 0])
    return beam + ramp

tab = snap_tab()
# Place on edge of enclosure wall, deflects in X direction
```

---

## Threads (external, simplified)

For real threads, use a helix-based approach. For printed threads, M3+ works reliably.

```python
def simple_thread_profile(
    major_r: float,   # outer radius
    minor_r: float,   # inner radius (major - pitch*0.6)
    pitch: float,
    turns: int,
) -> m3d.Manifold:
    """Approximate thread as stacked angled rings — good enough for FDM."""
    segments = []
    h_per_turn = pitch
    for i in range(turns):
        z0 = i * h_per_turn
        profile = m3d.CrossSection([[
            [minor_r, z0],
            [major_r, z0 + h_per_turn * 0.5],
            [minor_r, z0 + h_per_turn],
        ]])
        ring = m3d.Manifold.revolve(profile, circular_segments=64)
        segments.append(ring)
    result = segments[0]
    for s in segments[1:]:
        result = result + s
    return result

# M3 thread: major=1.5mm, minor=1.2mm, pitch=0.5mm
thread = simple_thread_profile(major_r=1.5, minor_r=1.2, pitch=0.5, turns=6)
```

---

## Loft (between two cross-sections)

manifold3d doesn't have a native loft, but you can approximate with scaled extrude:

```python
# Transition from square base to circular top
base = m3d.CrossSection.square([20, 20], center=True)
# Scale top cross-section to approximate circle
top = m3d.CrossSection.circle(radius=10, circular_segments=32)

# Use extrude with scale_top to morph shape
lofted = m3d.Manifold.extrude(base, height=15.0, scale_top=[1.0, 1.0])
# For true loft, use hull of two translated cross-sections:
bottom_solid = m3d.Manifold.extrude(base, height=0.5)
top_solid = m3d.Manifold.extrude(top, height=0.5).translate([0, 0, 15])
lofted = m3d.Manifold.batch_hull([bottom_solid, top_solid])
```

---

## Hollow Shell

Create a shell by subtracting a slightly smaller version of the body:

```python
def hollow(body: m3d.Manifold, wall: float = 1.6) -> m3d.Manifold:
    inner = body.scale([1.0, 1.0, 1.0])  # start from copy
    # shrink by wall thickness on all sides
    bbox = body.bounding_box()
    sx = (bbox.max[0] - bbox.min[0] - wall*2) / (bbox.max[0] - bbox.min[0])
    sy = (bbox.max[1] - bbox.min[1] - wall*2) / (bbox.max[1] - bbox.min[1])
    sz = (bbox.max[2] - bbox.min[2] - wall*2) / (bbox.max[2] - bbox.min[2])
    inner = body.scale([sx, sy, sz])
    return body - inner
```

For cylinders, just subtract a smaller cylinder (simpler and more precise):
```python
outer = m3d.Manifold.cylinder(height=20, radius_low=15, circular_segments=64)
inner = m3d.Manifold.cylinder(height=20.2, radius_low=13.4, circular_segments=64)
shell = outer - inner.translate([0, 0, -0.1])
```

---

## Export (reuse from generate_model.py)

Always use the shared export functions — they handle binary STL and 3MF format details:

```python
import sys
sys.path.insert(0, "scripts")
from generate_model import export_3mf, export_stl
from pathlib import Path

out = Path("output")
out.mkdir(exist_ok=True)
export_3mf(result, out / "part.3mf", name="part")
export_stl(result, out / "part.stl")
```

---

## Debugging Tips

```python
# Check bounding box
bb = result.bounding_box()
print(f"Size: {bb.max[0]-bb.min[0]:.1f} x {bb.max[1]-bb.min[1]:.1f} x {bb.max[2]-bb.min[2]:.1f} mm")

# Check genus (0 = sphere-like, 1 = torus-like)
print(f"Genus: {result.genus()}")  # should be 0 for most prints

# Triangle count
mesh = result.to_mesh()
import numpy as np
print(f"Triangles: {len(np.array(mesh.tri_verts))}")
```

---

## Complete Example: Lens Cap with Snap Tabs

```python
import sys
sys.path.insert(0, "scripts")
import manifold3d as m3d
import numpy as np
from generate_model import export_3mf, export_stl
from pathlib import Path

# Specs: Canon EF 40mm f2.8 — 67.5mm filter thread outer diameter
OUTER_R = 33.75   # 67.5mm / 2
INNER_R = 32.75   # 1mm wall
HEIGHT   = 8.0
WALL     = 1.6    # 4 perimeters at 0.4mm nozzle (tolerances.md)
TAB_W    = 4.0
TAB_L    = 6.0
TAB_T    = 1.2    # 3 perimeters — minimum functional (tolerances.md)

# Main ring
ring_profile = m3d.CrossSection([[
    [INNER_R, 0], [OUTER_R, 0],
    [OUTER_R, HEIGHT], [INNER_R, HEIGHT],
]])
ring = m3d.Manifold.revolve(ring_profile, circular_segments=128)

# Top cap
cap = m3d.Manifold.cylinder(height=WALL, radius_low=OUTER_R, circular_segments=128)
cap = cap.translate([0, 0, HEIGHT])

body = ring + cap

# Snap tabs (4x, evenly spaced)
tab_beam = m3d.Manifold.cube([TAB_T, TAB_W, TAB_L])
hook = m3d.Manifold.extrude(
    m3d.CrossSection([[[0,0],[0.6,0],[0,TAB_T]]]),
    height=TAB_W,
).rotate([90,0,0]).translate([TAB_T, TAB_W, TAB_L - 0.6])
tab = tab_beam + hook
tab = tab.translate([INNER_R - TAB_T, -TAB_W/2, HEIGHT - TAB_L])

for angle in [0, 90, 180, 270]:
    body = body + tab.rotate([0, 0, angle])

out = Path("output")
out.mkdir(exist_ok=True)
export_3mf(body, out / "lens_cap.3mf", name="lens_cap")
export_stl(body, out / "lens_cap.stl")
print("Done. Validate: python3 scripts/validate_mesh.py output/lens_cap.stl")
```

# 3D Print File Formats

## STL (Standard Tessellation Language)

- **Origin**: 3D Systems, 1987
- **Structure**: Triangle mesh only; no color, no materials, no units embedded
- **Manifold guarantee**: None — STL can contain open edges, duplicate vertices, inverted normals
- **Binary vs ASCII**: Binary preferred (10× smaller files)
- **Max triangle count**: No spec limit, but slicers slow above ~1M triangles
- **Universal support**: Every slicer, every printer, every CAD tool
- **Use when**: Sharing with unknown tools, legacy workflows, or when the receiving tool doesn't support 3MF

## 3MF (3D Manufacturing Format)

- **Standard**: ISO/IEC 25422:2025 (formerly published by 3MF Consortium)
- **Structure**: ZIP archive containing XML mesh + metadata, textures, support structures
- **Manifold guarantee**: Spec requires watertight meshes — slicers can reject non-manifold 3MF
- **Supported by**: Bambu Studio, PrusaSlicer, Cura, Simplify3D, Microsoft 3D Builder, Fusion 360 export
- **Advantages**: Preserves slicer settings, colors, materials, print profiles
- **Use when**: Printing on Bambu / Prusa / Ultimaker machines; sharing full print setups

## STEP (Standard for the Exchange of Product Data)

- **Standard**: ISO 10303-21
- **Structure**: B-rep (boundary representation) — exact curves, not triangles
- **Printable**: Not directly — must be converted to mesh (STL/3MF) before slicing
- **Use when**: Exchanging with Fusion 360, SOLIDWORKS, FreeCAD for further parametric editing

## Recommendation

```
Primary output:   .3mf   (ISO standard, manifold-safe, Bambu/Prusa/Cura)
Fallback output:  .stl   (universal compatibility)
Source file:      .scad  (OpenSCAD) or .f3d (Fusion 360) for parametric editing
```

## Format Comparison

| Property | STL | 3MF | STEP |
|----------|-----|-----|------|
| Manifold guarantee | No | Yes (by spec) | N/A |
| Colors/materials | No | Yes | No |
| Print settings | No | Yes | No |
| File size | Medium | Small (ZIP) | Large |
| Slicer support | Universal | Modern slicers | None direct |
| CAD editing | No | No | Yes |

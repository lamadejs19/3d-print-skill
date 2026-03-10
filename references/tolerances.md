# FDM Tolerances Reference

Source: Verified from Prusa Research docs, Bambu Lab engineering notes, published FDM accuracy studies.

---

## Dimensional Accuracy

| Material | Typical Accuracy | Notes |
|----------|-----------------|-------|
| PLA | ±0.1–0.2mm | Most accurate common FDM material |
| PETG | ±0.1–0.3mm | Slightly more shrinkage than PLA |
| ABS | ±0.2–0.5mm | Warping adds uncertainty |
| ASA | ±0.2–0.5mm | Similar to ABS |
| TPU | ±0.3–0.5mm | Flexible; dimensional hold varies |

---

## Shrinkage

| Material | Volumetric Shrinkage | Linear Shrinkage |
|----------|---------------------|-----------------|
| PLA | 0.2–0.4% | ~0.1–0.2% per axis |
| PETG | 0.3–0.7% | ~0.15–0.35% per axis |
| ABS | 0.8–1.5% | ~0.4–0.75% per axis |

Rule of thumb for PETG: add 0.5% scale factor in slicer for precision parts.

---

## Fit Clearances

### Press Fit (tight interference)
- Interference: **+0.1 to +0.3mm** on the mating diameter
- Example: If shaft is 10.0mm, design hole at 9.8–9.9mm
- Test with calibration cube before committing to final print

### Sliding Fit (loose, can move)
- Clearance: **+0.2mm per side** (0.4mm total on diameter)
- Example: If shaft is 10.0mm, design hole at 10.4mm

### Snap Fit (clips)
- Deflection clearance: **+0.3–0.5mm** at engagement point
- Material: PETG preferred over PLA for flex fatigue

---

## Hole Compensation

FDM holes print **smaller** than designed due to:
1. Material shrinkage
2. Layer lines not following a perfect circle

Compensation rules:
- Holes ≤5mm: add **+0.2mm** to radius (compensate for significant undersizing)
- Holes >5mm: add **+0.1mm** to radius
- Always test with a calibration print at exact target size before final part

---

## Overhang Limits (without supports)

| Material | Max Overhang Angle | Notes |
|----------|--------------------|-------|
| PLA | 50–55° from horizontal | Good bridging |
| PETG | 40–45° from horizontal | Slightly worse than PLA |
| ABS | 45–50° from horizontal | Warping can cause worse results |

Measured from horizontal (0° = flat shelf, 90° = vertical wall).
At 45°: print without supports is usually acceptable.
At 60°+: supports strongly recommended.

---

## Bridging

| Material | Max Unsupported Bridge | Notes |
|----------|-----------------------|-------|
| PLA | 50–80mm | With cooling fan at 100% |
| PETG | 30–50mm | Needs slower bridge speed |
| ABS | 30–60mm | Less consistent without enclosure |

---

## Wall Thickness Minimums

Based on 0.4mm nozzle (standard):
- Min functional wall: **1.2mm** (3 perimeters)
- Recommended wall: **1.6mm** (4 perimeters)
- Strong structural wall: **2.4mm** (6 perimeters)

For 0.6mm nozzle: multiply by 1.5×.

---

## Layer Height

| Use Case | Layer Height | Notes |
|----------|-------------|-------|
| Structural parts | 0.2–0.3mm | Balance of strength and speed |
| Fine detail | 0.1–0.15mm | Slow, high quality |
| Draft / prototype | 0.3–0.35mm | Fast, lower quality |

Optimal layer height: **25–75%** of nozzle diameter.

---

## Summary: Design Checklist

- [ ] Holes: add +0.1–0.2mm radius compensation
- [ ] Press fit shafts: reduce mating hole by 0.1–0.3mm
- [ ] Sliding fits: add +0.2mm clearance per side
- [ ] Overhangs: keep below 45° or add supports
- [ ] Walls: minimum 1.2mm (3 perimeters at 0.4mm nozzle)
- [ ] Bridges: keep under 50mm for PLA, 30mm for PETG

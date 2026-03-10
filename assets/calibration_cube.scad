// calibration_cube.scad — FDM Calibration Test
//
// Purpose: Print this before any precision part to measure your printer's
//          actual dimensional accuracy and hole compensation needed.
//
// How to use:
//   1. Print this cube with the same material/settings as your target part
//   2. Measure with calipers:
//      - Outer X/Y/Z should be 20.00mm (tolerance: ±0.2mm acceptable)
//      - Through-hole should be 5.00mm (FDM typically prints 4.7–4.9mm)
//      - Top inset square should be 10.00 × 10.00mm
//   3. Calculate your printer's actual hole compensation:
//      compensation = 5.00 - measured_hole_diameter
//      Typical: +0.1 to +0.2mm per radius
//   4. Update references/tolerances.md with your measured values
//
// See also: references/tolerances.md for standard FDM tolerance tables

// Parameters — edit these to match your test targets
cube_size = 20;           // mm — outer cube dimension
hole_diameter = 5.0;      // mm — through-hole on Z axis
inset_size = 10.0;        // mm — top surface inset square
inset_depth = 1.0;        // mm — depth of inset
text_size = 3.0;          // mm — label text height
wall_min = 1.2;           // mm — minimum wall thickness (3 perimeters at 0.4mm)

// Derived
hole_radius = hole_diameter / 2;
cube_half = cube_size / 2;

// Main body
difference() {
    // Outer cube
    cube([cube_size, cube_size, cube_size]);

    // Through-hole (Z axis) — centered
    translate([cube_half, cube_half, -0.1])
        cylinder(h = cube_size + 0.2, r = hole_radius, $fn = 32);

    // Top inset (measures XY accuracy)
    translate([(cube_size - inset_size) / 2,
               (cube_size - inset_size) / 2,
               cube_size - inset_depth])
        cube([inset_size, inset_size, inset_depth + 0.1]);

    // Label: "20" on front face
    translate([cube_half - text_size, 0.1, cube_size * 0.4])
        rotate([90, 0, 0])
            linear_extrude(height = 0.5)
                text("20mm", size = text_size, halign = "center", $fn = 16);
}

// Design notes:
// - Minimum wall at hole: (20 - 5) / 2 = 7.5mm — well above 1.2mm minimum
// - Inset tests XY dimensional accuracy independently from Z
// - Print at 0.2mm layer height, 3 perimeters, 20% infill
// - Use same filament/temperature as target part

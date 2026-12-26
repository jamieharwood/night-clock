// Parametric 4-inch RGB Night Clock enclosure
// Split into left/right halves that each fit a Bambu Lab P1S 256 x 256 mm bed.

$fn = 48;

digit_h = 101.6;
digit_w = 56;
digit_gap = 26;
colon_w = 18;
wall = 2.4;
face_margin_x = 12;
face_margin_y = 16;
depth = 72;
bezel = 3.2;
diffuser_t = 1.6;
baffle_t = 8.0;
seg_w = 11.5;
pcb_l = 190;
pcb_w = 136;
pcb_t = 1.6;
join_d = 6.2;
join_h = 10;
usb_w = 10.0;
usb_h = 4.2;
btn_d = 8.4;
cell_d = 21.4;
cell_l = 71.0;
veml_w = 8.0;
veml_h = 4.0;

// Each half carries one 190 x 136 mm digit PCB and stays inside the P1S 256 mm bed.
half_outer_w = pcb_l + 2 * wall + 12;
outer_h = pcb_w + 2 * wall + 12;
outer_d = depth;

echo(str("HALF_OUTER_W=", half_outer_w));
echo(str("OUTER_H=", outer_h));
echo(str("OUTER_D=", outer_d));

module rounded_box(w, h, d, r=3) {
  hull() {
    for (x = [r, w - r], y = [r, h - r])
      translate([x, y, 0]) cylinder(r=r, h=d);
  }
}

module digit_window(x, y, depth=6) {
  // 7-segment aperture matching the baffle
  translate([x, y, 0]) {
    // A
    translate([seg_w, digit_h - seg_w, 0]) cube([digit_w - 2 * seg_w, seg_w, depth]);
    // D
    translate([seg_w, 0, 0]) cube([digit_w - 2 * seg_w, seg_w, depth]);
    // G
    translate([seg_w, (digit_h - seg_w) / 2, 0]) cube([digit_w - 2 * seg_w, seg_w, depth]);
    // F
    translate([0, digit_h / 2, 0]) cube([seg_w, digit_h / 2 - seg_w / 2, depth]);
    // B
    translate([digit_w - seg_w, digit_h / 2, 0]) cube([seg_w, digit_h / 2 - seg_w / 2, depth]);
    // E
    translate([0, seg_w / 2, 0]) cube([seg_w, digit_h / 2 - seg_w / 2, depth]);
    // C
    translate([digit_w - seg_w, seg_w / 2, 0]) cube([seg_w, digit_h / 2 - seg_w / 2, depth]);
  }
}

module colon_window(x, y, depth=6) {
  translate([x, y + digit_h * 0.32, 0]) cylinder(d=7.5, h=depth);
  translate([x, y + digit_h * 0.62, 0]) cylinder(d=7.5, h=depth);
}

module half_shell(is_left=true) {
  difference() {
    rounded_box(half_outer_w, outer_h, outer_d, 4);
    translate([wall, wall, wall])
      rounded_box(half_outer_w - wall * 2 + 0.2, outer_h - wall * 2, outer_d, 3);
    // front digit windows
    // Digit centres on the 190 mm PCB are 56 mm and 138 mm from the left edge.
    pcb_x = (half_outer_w - pcb_l) / 2;
    dx = pcb_x + 56 - digit_w / 2;
    dy = (outer_h - digit_h) / 2;
    translate([0, 0, -1]) {
      digit_window(dx, dy, wall + 2);
      digit_window(dx + digit_w + digit_gap, dy, wall + 2);
      if (is_left)
        colon_window(half_outer_w - colon_w / 2, dy, wall + 2);
      else
        colon_window(colon_w / 2, dy, wall + 2);
    }
    // USB-C on left rear
    if (is_left)
      translate([-1, outer_h / 2 - usb_w / 2, wall + 8])
        cube([wall + 2, usb_w, usb_h]);
    // VEML window on right top-front
    if (!is_left)
      translate([half_outer_w - wall - 16, outer_h - wall - 1, outer_d - 14])
        cube([veml_w, wall + 2, veml_h]);
    // top button holes
    for (i = [0:1])
      translate([half_outer_w * (0.32 + i * 0.28), outer_h + 1, outer_d * 0.55])
        rotate([90, 0, 0]) cylinder(d=btn_d, h=wall + 2);
    // joinery sockets on the mating face
    translate([is_left ? half_outer_w - 0.1 : -join_h + 0.1, outer_h * 0.25, outer_d * 0.35])
      rotate([0, 90, 0]) cylinder(d=join_d, h=join_h);
    translate([is_left ? half_outer_w - 0.1 : -join_h + 0.1, outer_h * 0.75, outer_d * 0.35])
      rotate([0, 90, 0]) cylinder(d=join_d, h=join_h);
  }
  // PCB standoffs
  for (x = [12, half_outer_w - 16], y = [14, outer_h - 18])
    translate([x, y, wall]) cylinder(d=6, h=6);
  // battery cradle on left half
  if (is_left) {
    translate([18, outer_h - (cell_d * 2 + 10), outer_d - 16]) difference() {
      cube([cell_l + 4, cell_d * 2 + 6, 12]);
      translate([2, 3, 2]) rotate([0, 90, 0]) cylinder(d=cell_d, h=cell_l + 1);
      translate([2, 3 + cell_d + 2, 2]) rotate([0, 90, 0]) cylinder(d=cell_d, h=cell_l + 1);
    }
  }
}

module join_pins() {
  cylinder(d=join_d - 0.35, h=join_h * 2 - 0.4);
}

module baffle_half() {
  difference() {
    cube([half_outer_w - wall * 2 - 1, digit_h + 4, baffle_t]);
    pcb_x = (half_outer_w - pcb_l) / 2;
    dx = pcb_x + 56 - digit_w / 2 - (wall + 0.5);
    dy = (outer_h - digit_h) / 2 - (wall + 0.5);
    digit_window(dx, dy, baffle_t + 2);
    digit_window(dx + digit_w + digit_gap, dy, baffle_t + 2);
  }
}

module diffuser_half() {
  cube([half_outer_w - 1.2, outer_h - 1.2, diffuser_t]);
}

module button_cap() {
  cylinder(d=btn_d - 0.4, h=3.2);
  translate([0, 0, 3.2]) cylinder(d1=btn_d - 0.4, d2=btn_d - 1.6, h=1.4);
}

module rear_cover_half() {
  difference() {
    rounded_box(half_outer_w, outer_h, 2.2, 4);
    for (x = [10, half_outer_w - 14], y = [10, outer_h - 14])
      translate([x, y, -0.1]) cylinder(d=3.2, h=3);
  }
}

// Layout for preview / export selection
part = "preview"; // preview | left | right | baffle | diffuser | pins | buttons | rear_left | rear_right

if (part == "preview") {
  color("DimGray") half_shell(true);
  translate([half_outer_w + 1.2, 0, 0]) color("DimGray") half_shell(false);
  translate([wall + 0.5, wall + 0.5, wall])
    color("Black") baffle_half();
  translate([half_outer_w + 1.2 + wall + 0.5, wall + 0.5, wall])
    color("Black") baffle_half();
  // Diffuser sheets are exported separately so the preview shows the segment windows.
} else if (part == "left") {
  half_shell(true);
} else if (part == "right") {
  half_shell(false);
} else if (part == "baffle") {
  baffle_half();
} else if (part == "diffuser") {
  diffuser_half();
} else if (part == "pins") {
  join_pins();
} else if (part == "buttons") {
  button_cap();
} else if (part == "rear_left") {
  rear_cover_half();
} else if (part == "rear_right") {
  rear_cover_half();
}

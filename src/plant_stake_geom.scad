// plant_stake_geom.scad
// Geometry modules for plant_stake.scad. Parameters must be assigned by the caller.
// Created with AI assistance for Journey018.

/* [Hidden] */
$fn = 48;
eps = 0.01;
back_z = 0.0;
front_z = thickness_mm;

function qr_pad_mm() = (qr_n + 2 * qr_quiet_modules) * qr_module_mm;
function nonempty(s) = len(s) > 0;
function common_lines() = (nonempty(common_line1) ? 1 : 0) + (nonempty(common_line2) ? 1 : 0);
function sci_lines() = (nonempty(sci_line1) ? 1 : 0) + (nonempty(sci_line2) ? 1 : 0) + (nonempty(sci_line3) ? 1 : 0);

head_bottom_y = spike_length_mm;
head_top_y = spike_length_mm + head_height_mm;
head_mid_y = spike_length_mm + head_height_mm / 2.0;

module rounded_rect(w, h, r) {
    offset(r = r)
        square([w - 2.0 * r, h - 2.0 * r], center = true);
}

module stake_outline_2d() {
    union() {
        translate([0.0, head_mid_y])
            rounded_rect(head_width_mm, head_height_mm, head_corner_r_mm);
        polygon([
            [-spike_tip_width_mm / 2.0, 0.0],
            [ spike_tip_width_mm / 2.0, 0.0],
            [ spike_top_width_mm / 2.0, spike_length_mm],
            [-spike_top_width_mm / 2.0, spike_length_mm]
        ]);
        translate([-spike_top_width_mm / 2.0, spike_length_mm - 0.2])
            square([spike_top_width_mm, neck_height_mm + 0.2]);
    }
}

module stake_blank() {
    linear_extrude(height = thickness_mm)
        stake_outline_2d();
}

module back_rib() {
    if (enable_back_rib) {
        rib_len = spike_length_mm + head_height_mm - 2.0 * rib_inset_mm;
        translate([0.0, rib_inset_mm + rib_len / 2.0, back_z - rib_height_mm])
            hull() {
                translate([0.0, -rib_len / 2.0 + rib_width_mm / 2.0, 0.0])
                    cylinder(h = rib_height_mm, d = rib_width_mm);
                translate([0.0,  rib_len / 2.0 - rib_width_mm / 2.0, 0.0])
                    cylinder(h = rib_height_mm, d = rib_width_mm);
            }
    }
}

module version_mark() {
    if (show_version && nonempty(version_text)) {
        // Embossed beside the rib. Mirror X so the label reads when looking from -Z.
        translate([12.0, head_mid_y, back_z - version_depth_mm])
            mirror([1, 0, 0])
                rotate([0.0, 0.0, -90.0])
                    linear_extrude(height = version_depth_mm + overlap_mm)
                        text(version_text, size = version_size_mm, font = text_font,
                             halign = "center", valign = "center");
    }
}

module stake_body() {
    if (inspect_back) {
        color("#242424") stake_blank();
        color("#9a9a9a") back_rib();
        color("#f2f2f2") version_mark();
    } else {
        union() {
            stake_blank();
            back_rib();
            version_mark();
        }
    }
}

function text_block_height() =
    (common_lines() > 0 ? common_lines() * common_text_size_mm + (common_lines() - 1) * common_line_gap_mm : 0.0)
    + ((common_lines() > 0 && sci_lines() > 0) ? text_block_gap_mm : 0.0)
    + (sci_lines() > 0 ? sci_lines() * sci_text_size_mm + (sci_lines() - 1) * sci_line_gap_mm : 0.0);

function qr_center_y() =
    head_bottom_y + bottom_margin_mm + qr_pad_mm() / 2.0;

function text_top_y() = head_top_y - top_margin_mm;

module line_text(str, y_top, size) {
    if (nonempty(str)) {
        translate([0.0, y_top])
            text(str, size = size, font = text_font, halign = "center", valign = "top");
    }
}

module labels_2d() {
    y = text_top_y();
    line_text(common_line1, y, common_text_size_mm);
    // OpenSCAD bold glyphs run taller than the nominal size (descenders),
    // so line pitch is 1.30 * size plus the configured gap.
    common_pitch = common_text_size_mm * 1.30 + common_line_gap_mm;
    sci_pitch = sci_text_size_mm * 1.30 + sci_line_gap_mm;
    y2 = y - (nonempty(common_line1) ? common_pitch : 0.0);
    line_text(common_line2, y2, common_text_size_mm);
    last_common_top = nonempty(common_line2) ? y2 : (nonempty(common_line1) ? y : y);
    sci_top = last_common_top - (common_lines() > 0 ? common_text_size_mm * 1.30 + text_block_gap_mm : 0.0);
    line_text(sci_line1, sci_top, sci_text_size_mm);
    sci2 = sci_top - (nonempty(sci_line1) ? sci_pitch : 0.0);
    line_text(sci_line2, sci2, sci_text_size_mm);
    sci3 = sci2 - (nonempty(sci_line2) ? sci_pitch : 0.0);
    line_text(sci_line3, sci3, sci_text_size_mm);
}

module qr_modules_2d(dark = true) {
    origin_x = -qr_n * qr_module_mm / 2.0;
    origin_y = qr_center_y() - qr_n * qr_module_mm / 2.0;
    for (r = [0 : qr_n - 1]) {
        for (c = [0 : qr_n - 1]) {
            is_dark = qr_matrix[r][c] > 0;
            if (is_dark == dark) {
                translate([
                    origin_x + c * qr_module_mm,
                    origin_y + (qr_n - 1 - r) * qr_module_mm
                ])
                    square([qr_module_mm + 0.005, qr_module_mm + 0.005]);
            }
        }
    }
}

module qr_pad_2d() {
    pad = qr_pad_mm();
    translate([-pad / 2.0, qr_center_y() - pad / 2.0])
        square([pad, pad]);
}

module white_features_2d() {
    // Front is +Z. Text and QR read correctly when looking from +Z.
    // Face-down printing flips the part in the slicer so this face is on the bed.
    union() {
        labels_2d();
        if (qr_style == "white_pad_black_modules") {
            difference() {
                qr_pad_2d();
                qr_modules_2d(dark = true);
            }
        } else {
            qr_modules_2d(dark = true);
        }
    }
}

module white_solid() {
    if (inlay_style == "flush") {
        translate([0.0, 0.0, front_z - inlay_depth_mm])
            linear_extrude(height = inlay_depth_mm)
                white_features_2d();
    } else {
        translate([0.0, 0.0, front_z])
            linear_extrude(height = raised_height_mm)
                white_features_2d();
    }
}

module black_solid() {
    if (inlay_style == "flush") {
        difference() {
            stake_body();
            translate([0.0, 0.0, front_z - inlay_depth_mm])
                linear_extrude(height = inlay_depth_mm + overlap_mm)
                    white_features_2d();
        }
    } else {
        stake_body();
    }
}

module plant_stake() {
    if (inspect_back) {
        stake_body();
    } else if (color_part == "black") {
        color("#1a1a1a") black_solid();
    } else if (color_part == "white") {
        color("#f2f2f2") white_solid();
    } else {
        color("#1a1a1a") black_solid();
        color("#f2f2f2") white_solid();
    }
}


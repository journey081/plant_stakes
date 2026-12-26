// plant_stake.scad
// Weather-resistant two-color PETG garden plant stake.
// Created with AI assistance for Journey018.
// Version 20261226-01
//
// Front face is +Z. Print face-down on a Bambu Lab A1 by flipping the part in the slicer.
// color_part = "black" and "white" export separate watertight Manifold bodies
// for Bambu Studio multi-color import.
//
// Standalone default: San Marzano Tomato with a real QR matrix for
// https://journey081.github.io/plants/san-marzano-tomato/

/* [Export] */
// "all", "black", or "white"
color_part = "all";
// "flush" (face-down inlay) or "raised"
inlay_style = "flush";
// "white_pad_black_modules" or "white_modules_on_black"
qr_style = "white_pad_black_modules";
// Inspection render only: lighten the back rib and version so they read in a PNG.
inspect_back = false;

/* [Head] */
head_width_mm = 52.0;
head_height_mm = 85.0;
head_corner_r_mm = 3.0;
thickness_mm = 3.6;
side_margin_mm = 1.8;
top_margin_mm = 6.0;
bottom_margin_mm = 3.4;

/* [Spike] */
spike_length_mm = 100.0;
spike_top_width_mm = 14.0;
spike_tip_width_mm = 3.2;
neck_height_mm = 6.0;

/* [Back rib and version] */
enable_back_rib = true;
rib_width_mm = 4.0;
rib_height_mm = 1.6;
rib_inset_mm = 8.0;
show_version = true;
version_text = "20261226-01";
version_size_mm = 3.6;
version_depth_mm = 0.6;

/* [Inlay] */
inlay_depth_mm = 0.6;
raised_height_mm = 0.4;
overlap_mm = 0.02;

/* [Text] */
text_font = "Liberation Sans:style=Bold";
common_text_size_mm = 4.8;
sci_text_size_mm = 4.8;
common_line_gap_mm = 1.6;
sci_line_gap_mm = 1.5;
text_block_gap_mm = 1.8;
qr_gap_mm = 2.4;
common_line1 = "San Marzano";
common_line2 = "Tomato";
sci_line1 = "Solanum";
sci_line2 = "lycopersicum";
sci_line3 = "'San Marzano'";

/* [QR] */
qr_module_mm = 0.90;
qr_quiet_modules = 4;
qr_n = 33;
qr_url = "https://journey081.github.io/plants/san-marzano-tomato/";
// 1 = dark module, 0 = light module. Row 0 is the top of the QR.
qr_matrix =
    [
      [1,1,1,1,1,1,1,0,1,1,0,0,0,0,1,0,1,0,0,1,1,1,0,1,0,0,1,1,1,1,1,1,1],
      [1,0,0,0,0,0,1,0,1,1,0,0,1,0,1,0,1,1,1,0,0,0,0,1,0,0,1,0,0,0,0,0,1],
      [1,0,1,1,1,0,1,0,0,1,1,0,1,1,1,1,0,0,0,1,0,0,0,1,1,0,1,0,1,1,1,0,1],
      [1,0,1,1,1,0,1,0,1,1,0,0,0,0,0,0,0,1,0,1,1,0,1,1,1,0,1,0,1,1,1,0,1],
      [1,0,1,1,1,0,1,0,0,1,1,1,1,0,0,0,1,1,0,1,0,0,0,0,1,0,1,0,1,1,1,0,1],
      [1,0,0,0,0,0,1,0,0,1,1,0,0,1,0,1,1,0,1,1,1,0,0,0,0,0,1,0,0,0,0,0,1],
      [1,1,1,1,1,1,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,0,1,1,1,1,1,1,1],
      [0,0,0,0,0,0,0,0,1,0,0,1,1,0,1,1,1,1,0,0,1,0,1,0,0,0,0,0,0,0,0,0,0],
      [1,0,1,1,0,1,1,1,0,0,1,1,0,0,1,1,1,1,1,1,0,1,0,1,0,0,1,0,0,1,0,1,1],
      [0,0,0,0,1,0,0,0,0,1,1,1,0,1,0,0,0,1,1,1,1,0,1,1,0,0,1,1,0,1,1,1,1],
      [0,0,1,1,1,1,1,1,0,1,0,1,1,1,0,0,1,0,1,0,0,1,1,1,0,1,0,1,1,1,0,1,1],
      [0,1,0,1,0,1,0,0,0,1,1,0,1,0,0,1,0,0,1,0,1,0,1,1,0,1,1,1,0,1,0,1,1],
      [1,1,0,0,1,1,1,0,1,0,0,0,0,0,1,0,1,1,1,0,0,0,1,0,0,0,0,1,1,1,0,1,1],
      [0,1,1,0,1,0,0,1,1,1,0,1,1,0,1,0,0,0,0,1,0,1,0,0,1,0,0,1,0,0,0,1,0],
      [0,0,0,1,0,1,1,1,0,0,0,1,0,1,0,0,0,0,0,1,1,0,1,0,0,0,1,1,1,0,0,0,0],
      [0,0,0,0,0,1,0,0,1,0,1,1,0,1,1,1,0,0,1,0,1,1,1,1,1,1,1,1,0,1,1,0,0],
      [1,0,0,0,0,0,1,0,1,1,1,0,1,0,1,0,0,0,1,1,1,1,0,1,1,1,1,0,1,0,1,0,0],
      [1,1,0,1,0,1,0,1,0,0,1,0,1,0,1,1,0,1,1,0,1,1,0,1,1,1,1,0,1,1,0,1,1],
      [0,1,0,0,0,0,1,1,1,1,1,0,0,1,0,1,1,1,0,0,0,0,1,0,0,1,1,1,1,0,1,1,0],
      [1,1,1,0,1,0,0,0,0,0,0,1,0,0,1,0,0,1,1,1,0,0,1,1,1,1,1,0,1,0,0,1,1],
      [0,1,0,0,0,0,1,1,1,0,1,1,0,1,0,1,1,0,0,0,0,1,1,0,1,0,0,0,0,1,1,1,0],
      [1,1,0,1,1,1,0,0,1,0,1,1,0,0,0,1,1,0,1,1,1,1,0,1,0,0,1,0,0,0,1,0,1],
      [0,0,0,0,0,1,1,1,0,0,1,0,1,1,0,1,0,1,1,0,0,0,0,1,1,0,0,1,1,0,1,1,1],
      [0,1,0,0,1,0,0,1,0,0,0,1,1,1,0,1,0,0,1,0,1,0,1,0,0,1,1,0,1,0,0,0,1],
      [1,0,1,0,1,1,1,1,1,0,1,0,0,0,0,0,0,1,0,1,0,0,0,0,1,1,1,1,1,0,0,1,0],
      [0,0,0,0,0,0,0,0,1,0,0,1,1,0,1,1,1,0,0,1,1,1,1,0,1,0,0,0,1,1,0,0,0],
      [1,1,1,1,1,1,1,0,1,0,0,1,0,0,0,0,1,1,1,1,1,0,0,1,1,0,1,0,1,0,0,0,0],
      [1,0,0,0,0,0,1,0,1,1,1,1,0,1,1,0,1,1,1,0,0,1,1,1,1,0,0,0,1,1,1,0,0],
      [1,0,1,1,1,0,1,0,0,0,1,1,0,1,0,1,1,1,1,0,1,1,1,1,1,1,1,1,1,0,1,1,0],
      [1,0,1,1,1,0,1,0,1,1,1,0,0,0,1,0,1,0,0,0,1,1,0,1,1,0,0,1,0,1,1,0,1],
      [1,0,1,1,1,0,1,0,1,0,0,0,0,1,1,1,1,1,1,0,0,1,0,1,0,0,1,1,0,1,0,0,0],
      [1,0,0,0,0,0,1,0,0,1,1,1,0,0,0,0,0,1,0,0,0,0,0,1,1,1,0,1,1,0,0,0,1],
      [1,1,1,1,1,1,1,0,1,0,1,0,0,0,0,0,1,1,0,1,1,1,1,1,0,0,0,0,1,1,1,0,0]
];

include <plant_stake_geom.scad>

plant_stake();

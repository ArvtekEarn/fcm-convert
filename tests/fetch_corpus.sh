#!/bin/sh
# Public real .fcm files (svg2fcm samples, MPL-2.0; fcm_decoder fixtures) into $1 (default /tmp/fcm-corpus), for
# CORPUS=... tests/run_all.sh. Not committed here: their licences differ from ours.
d=${1:-/tmp/fcm-corpus}; mkdir -p "$d"; cd "$d" || exit 1
for f in circle_at_25_25 circle_redFill_blueStroke2pt_x100_y100_radius137 line_cut_REFERENCE line_draw_REFERENCE rect_at_25_25 square_nofill_1ptblack_x3mm_y3mm_210_297 three_shapes_demo; do
  curl -sfLO "https://raw.githubusercontent.com/Guernik/svg2fcm/main/samples/$f.fcm"; done
for f in square square_native; do curl -sfL -o "decoder-$f.fcm" "https://raw.githubusercontent.com/kak-bo-che/fcm_decoder/master/spec/fixtures/$f.fcm"; done
ls "$d"

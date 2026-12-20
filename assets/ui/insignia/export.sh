#!/usr/bin/env bash
# Export the two transparent ImageGen boards with ImageMagick 7.
set -euo pipefail
cd "$(dirname "$0")/../../.."
folder=public/ui/insignia
mkdir -p "$folder"
while read -r sheet name box size; do
  edge=$((size - 6))
  magick "assets/ui/insignia/$sheet.png" -crop "$box" +repage -background none -gravity center \
    -resize "${edge}x${edge}" -extent "${size}x${size}" -define webp:alpha-quality=100 -quality 93 "$folder/$name.webp"
done <<'CUT'
insignia orion 307x300+5+8 128
insignia draco 302x302+319+5 128
insignia scutum 240x301+662+4 128
insignia cygnus 295x299+951+4 128
insignia dormant 261x260+26+327 80
insignia lit 260x261+338+326 80
insignia capstone 313x301+625+304 96
insignia astrolabe 302x276+945+316 96
insignia boss 265x311+24+604 192
insignia final-boss 306x319+315+600 192
insignia crown 313x268+625+612 112
insignia guide 308x248+943+652 96
insignia vault 300x254+8+956 112
insignia cut 226x305+352+927 80
insignia break 276x300+634+927 80
insignia guard 284x309+954+922 80
tiers normal 724x724+0+0 96
tiers hard 724x724+724+0 96
tiers nightmare 724x724+1448+0 96
CUT

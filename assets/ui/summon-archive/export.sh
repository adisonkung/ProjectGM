#!/usr/bin/env bash
# ImageMagick 7. Split the transparent page sheet and the two chapter illustrations.
set -euo pipefail
cd "$(dirname "$0")"
out=../../../public/ui/summon-pages
mkdir -p "$out"
pages=(standard gold aurora)
for i in "${!pages[@]}"; do
  magick pages.png -crop "512x800+$((512*i))+102" +repage -resize x512 -strip -quality 94 "$out/${pages[i]}.webp"
done
# Center each 3:4 window on the subject's star, keeping the book tips clear of the edge.
magick chapters.png -crop 531x708+87+120 +repage -strip -quality 90 "$out/grimoire.webp"
magick chapters.png -crop 576x768+864+117 +repage -strip -quality 90 "$out/memory.webp"

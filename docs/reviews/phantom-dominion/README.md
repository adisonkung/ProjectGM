# Vaelric and Draeven skill comparisons

[Vaelric A2 · current ultimate](vaelric-a2.mp4) shows one full Sprite Lab cast at 60 fps. Straight strokes arrive at 1.92, 2.10, 2.28, 2.50, 2.74 and 2.97 s. All six stay until the hit at 3.93 s and fade by 4.05 s. Rebuild just this strip with `node tools/sprites/vaelric_cuts.cjs` (Playwright and Chromium, optionally set `CHROME_BIN`), then run `npm run sprites:optimize`.

[Draeven · current skills](draeven-blood.mp4) shows Blood Debt at 0 s, Sovereign’s Reprisal at 2.25 s and Blood Dominion at 4.15 s. The painted wave strikes at 3.23 s and the original ground burst lands at 5.25 s. The training targets never attack. See the separate [retaliation at half speed](counter.webp) for the fifth incoming hit. Rebuild Blood Debt with `PYTHONPATH=tools/sprites python3 -c 'import phantom_dominion as p; p.draeven_s1()'`. The other two skills use the painted art from `05fd4b1e`. Run `python3 tools/sprites/draeven_s2_vfx.py`, `python3 tools/sprites/draeven_ult_vfx.py`, then `npm run sprites:optimize`.

## Earlier comparisons

Open [the gallery](index.html) for playback, half speed, skill jumps and 17 pairs of stills. Both videos show the prior pass on the left and the revision from that comparison on the right. Vaelric compares silver and crimson. The Draeven comparison is unchanged. Each skill starts from a fresh Sprite Lab cast. The videos cut to the next skill before long buffs expire.

| Clip | Skill 1 | Skill 2 | Ultimate | Final hit |
| --- | ---: | ---: | ---: | ---: |
| [Vaelric](vaelric.mp4) | 0 s | 1.25 s | 2.75 s | 6.68 s |
| [Draeven](draeven.mp4) | 0 s | 2.25 s | 4.15 s | 5.25 s |

[Vaelric charge in slow motion](vaelric-charge.mp4) shows frames 133–186 at half speed, cropped to the caster. The full clip starts charging at 3.55 s.

[Skill 2 sweeps](sweeps.jpg) and [ultimate auras](auras.jpg) compare the same frame from each capture. Vaelric is above Draeven.

## Reproduce the review

For the current videos, start the development server on port 4200 and run the following with Playwright and Chromium available.

```bash
HERO=draeven MOVIE=1 node tools/dev/phantom-dominion-browser.cjs
ffmpeg -framerate 40 -i /tmp/phantom-dominion/draeven/%03d.jpg -frames:v 294 -c:v libx264 -pix_fmt yuv420p -crf 15 -movflags +faststart docs/reviews/phantom-dominion/draeven-blood.mp4
ffmpeg -framerate 75/4 -i public/sprites/fx-draeven-s1-eruption.png -vf "loop=loop=23:size=1:start=0,crop=302:274:302*n:0,tpad=stop_mode=clone:stop_duration=0.48,format=bgra" -c:v libwebp_anim -quality 91 -loop 0 docs/reviews/phantom-dominion/counter.webp
HERO=vaelric MOVIE=1 ULT_ONLY=1 node tools/dev/phantom-dominion-browser.cjs
ffmpeg -framerate 60 -i /tmp/phantom-dominion/vaelric-ult/%03d.jpg -frames:v 276 -c:v libx264 -pix_fmt yuv420p -crf 15 -movflags +faststart docs/reviews/phantom-dominion/vaelric-a2.mp4
```

For the earlier comparisons, use the following steps with the after captures from `737e432a`.

1. Run `python3 tools/sprites/phantom_dominion.py` with NumPy and Pillow, followed by `npm run sprites:optimize`. The original Vaelric ultimate strips are in `assets/generated/phantom-dominion/vaelric-v5/` (from `05fd4b1e`). Draeven uses `assets/generated/phantom-dominion/spirits.png`.
2. Start the Angular development server on port 4200. Run `node tools/dev/phantom-dominion-browser.cjs` with Playwright and Chromium available at `/usr/bin/chromium`. Set `LAB_URL` for a different server or `HERO=vaelric` or `HERO=draeven` to capture one hero. This records the stills and visible effects, checks that the effects finish and writes `after.json`.
3. Run the capture again with `MOVIE=1` to sample Pixi every 25 ms into `/tmp/phantom-dominion/<hero>/`. To reproduce the originals, run the same script with `BEFORE=1` with `HERO=vaelric` against `a22eab5d` or `HERO=draeven` against `016b2126`. The original frames go in `before-<hero>/`.
4. Combine each pair of frame sequences at 40 fps with FFmpeg. Each side is 748 × 490 pixels. For example, from the project root in Bash run

```bash
for hero in vaelric draeven; do
  ffmpeg -framerate 40 -i "/tmp/phantom-dominion/before-$hero/%03d.jpg" \
    -framerate 40 -i "/tmp/phantom-dominion/$hero/%03d.jpg" \
    -filter_complex "[0:v][1:v]hstack=inputs=2:shortest=1,pad=iw:ih+42:0:42:color=0x101322,drawtext=font='DejaVu Sans Bold':text='${hero^}    /    BEFORE':fontsize=17:fontcolor=0xbec6db:x=24:y=13,drawtext=font='DejaVu Sans Bold':text='${hero^}    /    AFTER':fontsize=17:fontcolor=0xffdb8a:x=772:y=13" \
    -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart "docs/reviews/phantom-dominion/$hero.mp4"
done
```

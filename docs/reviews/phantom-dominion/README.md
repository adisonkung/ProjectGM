# Vaelric and Draeven skill comparisons

Open [the gallery](index.html) for playback, half speed, skill jumps and 17 pairs of stills. Both videos show the first VFX pass on the left and the smooth-edge revision on the right. Each skill starts from a fresh Sprite Lab cast. The videos cut to the next skill before long buffs expire.

| Clip | Skill 1 | Skill 2 | Ultimate | Final hit |
| --- | ---: | ---: | ---: | ---: |
| [Vaelric](vaelric.mp4) | 0 s | 1.25 s | 2.75 s | 6.68 s |
| [Draeven](draeven.mp4) | 0 s | 2.25 s | 4.15 s | 5.25 s |

[Skill 2 sweeps](sweeps.jpg) and [ultimate auras](auras.jpg) compare the same frame from each capture. Vaelric is above Draeven.

[Blood Debt retaliation](counter.webp) shows the standalone sprite at half speed with a pause at the end. The training targets never attack, so the fifth incoming hit cannot occur in this recording.

## Reproduce the review

1. Run `python3 tools/sprites/phantom_dominion.py` with NumPy and Pillow, followed by `npm run sprites:optimize`. The input art is in `assets/generated/phantom-dominion/spirits.png`.
2. Start the Angular development server on port 4200. Run `node tools/dev/phantom-dominion-browser.cjs` with Playwright and Chromium available at `/usr/bin/chromium`. Set `LAB_URL` for a different server or `HERO=vaelric` or `HERO=draeven` to capture one hero. This records the stills and visible effects, checks that the effects finish and writes `after.json`.
3. Run the capture again with `MOVIE=1` to sample Pixi every 25 ms into `/tmp/phantom-dominion/<hero>/`. To reproduce the originals, run the same script with `BEFORE=1` against a server running the base revision `016b2126`. The original frames go in `before-<hero>/`.
4. Combine each pair of frame sequences at 40 fps with FFmpeg. Each side is 748 × 490 pixels. For example, from the project root in Bash run

```bash
for hero in vaelric draeven; do
  ffmpeg -framerate 40 -i "/tmp/phantom-dominion/before-$hero/%03d.jpg" \
    -framerate 40 -i "/tmp/phantom-dominion/$hero/%03d.jpg" \
    -filter_complex "[0:v][1:v]hstack=inputs=2:shortest=1,pad=iw:ih+42:0:42:color=0x101322,drawtext=font='DejaVu Sans Bold':text='${hero^}    /    BEFORE':fontsize=17:fontcolor=0xbec6db:x=24:y=13,drawtext=font='DejaVu Sans Bold':text='${hero^}    /    AFTER':fontsize=17:fontcolor=0xffdb8a:x=772:y=13" \
    -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart "docs/reviews/phantom-dominion/$hero.mp4"
done
```

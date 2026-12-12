# Mo Ye and Lin Xue • skill VFX

[Open the comparison](index.html) or [watch both characters](skills.mp4). The left recording shows Mo Ye. The right recording shows Lin Xue. The clips play S1, S2 and Ultimate at normal game speed, cutting out the wait between actions. The comparison page can slow playback to 0.5×. The gallery pairs matching times from the original `05fd4b1e` and this branch.

Both captures use the desktop Sprite Lab with the Pixi renderer and the combat engine, distance one cell, placement grid off. The lab supplies injured allies for targeted heals. Its Ultimate fixture has no fallen hero, so the video shows the team field. The 0.25× preview in the gallery uses all 26 frames from the separate revive sprite at `public/sprites/fx-linxue-ult-revive.png`. The engine's live and fallen recipient cases are covered in `lotus-physician.spec.ts`.

## Reproduction

1. From the repository root run `python3 tools/sprites/orchid_lotus.py` using NumPy and Pillow. The sources in `assets/generated/orchid-lotus/` are transparent ImageGen sheets. Run `npm run sprites:optimize` and preserve the existing unrelated `fx-fo-p2-loop` atlas output.
2. Run `npm start -- --host 127.0.0.1` and then `node tools/dev/orchid-lotus-browser.cjs` with Playwright and Chromium. This records 1440 × 1000 DPR 2 stills, checks active layers and verifies expiry. Use `BEFORE=1` only with the original game.
3. For the 25 fps DPR 1 clip use `MOVIE=1 node tools/dev/orchid-lotus-browser.cjs` followed by the command below.

```sh
ffmpeg -framerate 25 -i /tmp/orchid-lotus/moye/%03d.jpg -framerate 25 -i /tmp/orchid-lotus/linxue/%03d.jpg -filter_complex "[0:v][1:v]hstack=inputs=2" -c:v libx264 -pix_fmt yuv420p -crf 16 -movflags +faststart docs/reviews/orchid-lotus/skills.mp4
```

The video records Pixi effects with the browser's parallel DOM fallback hidden. This keeps the fallback's real-time clock from advancing while the simulated game clock pauses between screenshots. It does not change the game renderer.

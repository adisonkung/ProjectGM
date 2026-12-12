# Hearthlight Sanctuary and Black Miracle

[Open the desktop gallery](index.html) or watch [Elira](elira.mp4) and [Lucien](lucien.mp4). The original effects from `05fd4b1e` play on the left and the revised effects play on the right. Each clip starts with S1, moves to S2 at 1.35 s and starts Ultimate at 3.30 s. Elira's field remains on screen for its entire lifetime. Lucien's wave hits the first and second recipients at different times.

Both recordings use the same Sprite Lab fixture with the training allies, tether geometry and arrival delays enabled. This lets both sides show the effects in combat conditions. The field review places Elira four cells from the centre. The other reviews start two cells from the first ally. The gallery also includes 16 pairs of DPR 2 stills and the matching engine snapshots in `before.json` and `after.json`.

## Reproduction

1. Run `python3 tools/sprites/hearth_miracle.py` with NumPy and Pillow and then `npm run sprites:optimize`. Preserve the unrelated `fx-fo-p2-loop` atlas output. The original transparent ImageGen plate is in `assets/generated/hearth-miracle/crests.png`. Lucien's staff positions come from `tools/sprites/lucien_report.json`.
2. Serve the app with `npm start -- --host 127.0.0.1`. Run `node tools/dev/hearth-miracle-browser.cjs` with Playwright and Chromium to record the desktop stills and check that each effect finishes. Use `MOVIE=1` to capture the Pixi stage at DPR 1 every 25 ms. The recording hides the DOM fallback while advancing the game clock frame by frame.
3. For the original recording, use `BEFORE=1` with the original sprites, matching FX definitions and atlas, keeping the same lab. Use `HERO=elira` or `HERO=lucien` for a single recording. To combine the frames without titles run the following from the project root.

```sh
for hero in elira lucien; do
  ffmpeg -framerate 40 -i "/tmp/hearth-miracle/before-$hero/%03d.jpg" \
    -framerate 40 -i "/tmp/hearth-miracle/$hero/%03d.jpg" \
    -filter_complex "hstack=inputs=2:shortest=1" -c:v libx264 -crf 16 -pix_fmt yuv420p \
    -movflags +faststart "/tmp/$hero.mp4"
done
```

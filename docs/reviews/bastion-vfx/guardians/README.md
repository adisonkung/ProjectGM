# Guardian effects

[Review the new skills](index.html) or [watch the side-by-side battle clip](skills.mp4). Garrick appears on the left and Yue Zheng on the right. Both recordings use the Pixi renderer and combat simulation in Sprite Lab with the placement grid switched off. The clip samples 25 fps at desktop DPR 1 and cuts from the first 1.48 seconds of S1 to the first 3.12 seconds of the Ultimate. The comparison gallery includes the previous designs and a link to Han's mountain at the same cell scale.

The stills and event log use desktop 1440 × 1000, DPR 2. Run `BASTION_GUARDIANS=1 node tools/dev/bastion-vfx-browser.cjs` against the development server. The checks cover the opening crest, the guard loop after the crest disappears, charge, impact, lingering effects, status cleanup and shield expiry. The 5.65 and 5.45 cell canvases are visual only.

To rebuild the 15 strips, run `python3 tools/sprites/bastion_vfx.py` with Pillow and NumPy, then `npm run sprites:optimize`. Keep the existing unrelated `fx-fo-p2-loop` output when rebuilding the atlas. The two source sheets in `assets/generated/bastion-vfx/` are `guardians.png` (spirits and shields) and `accents.png` (feather, maple leaf, fire and clouds).

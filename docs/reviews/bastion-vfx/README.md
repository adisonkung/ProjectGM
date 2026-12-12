# Garrick and Yue Zheng VFX review

Open [the comparison](index.html) for matched before and after Pixi captures, then scroll to see the two animated Ultimate strips and the ImageGen source plate. Captures use the actual engine review route `/sprite-lab?hero=garrick&render=pixi&combat=1&distance=1` and the equivalent route for `yuezheng`. The stage crops use a Desktop viewport of 1440 × 1000 at DPR 2.

- Garrick's S1 draws a bronze and gold crest when he braces. A rotating seal and sparks run while Brace Counter is active. Hold the Gate rises at the start of the charge and sends a gold shockwave on activation. The large gate dissolves into a ground seal, and smaller seals mark recipients of Gate Ward.
- Yue Zheng's S1 builds a gold and jade crest at his shield. The underfoot aura runs while Taunt Guard is active. Mountain Seal Bastion gathers energy in rising ribbons until contact, then raises the mountain seal with an expanding shockwave. Front and back seal layers overlap the impact and fade together. Teammates get a short crest on receipt of the shield.

The two hero sheets, S2 bindings, gameplay values, and authored action timings are the same as the base branch. The effect strips combine two generated landmarks and code-drawn shapes, particles, and eased reveal curves. The new runtime strips are packed to fit the existing sprite atlas size limit.

`node tools/dev/bastion-vfx-browser.cjs` reproduces the live capture against a running development server. It checks the guard, charge, impact, lingering effect, and cleanup for both heroes. It writes the visible effect names and semantic events to `after.json`. `BASTION_BEFORE=1 BASTION_URL=http://localhost:4201` records the base branch served at that URL.

App and spec TypeScript checks passed. Full Karma passed 1,338 of 1,338 tests. The sprite optimizer finished, and the Desktop capture assertions passed for both heroes with zero page errors.

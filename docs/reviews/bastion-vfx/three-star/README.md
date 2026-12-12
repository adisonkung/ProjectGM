# Three-star VFX pass

The user wanted Garrick and Yue Zheng to read as a step above Han's revised Ultimate. The reference on the [comparison page](index.html) is the actual Pixi capture from Han's `9efb2cc0` review, cropped to the same number of board cells at 1440 × 1000 DPR 2. Each capture shows its own Ultimate at the peak of the main artwork.

The main gate and mountain render in boxes 5.2 and 5.05 cells wide respectively. Han's revised spirit mountain uses a 3.2-cell box. The new silhouettes occupy most of their authored boxes. Both three-star Ultimates now use a separate 6.8-cell wave canvas at the actual activation or impact, with staggered pillars for Garrick and splayed jade shards for Yue Zheng. The radius is visual. Garrick's crest stays visible through the activation, and Yue Zheng's silhouette reaches full height sooner after impact. Rotating halos sit behind the two structures. New S1 plates, brighter ward rings, and orbiting fragments distinguish the buff onset and the active status.

Reproduce with `BASTION_THREE_STAR=1 node tools/dev/bastion-vfx-browser.cjs` against the dev server. It checks visible layers for the S1 buff, Ultimate charge and impact, and removal at expiry, including Yue Zheng's shield bar. The production hero definitions, gameplay values, and authored action timings remain as in the first pass.

App and spec TypeScript checks passed, as did the sprite optimizer, all 1,338 Karma tests, and the Desktop Pixi capture assertions.

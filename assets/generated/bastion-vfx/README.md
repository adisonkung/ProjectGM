# Bastion landmark plate

`landmarks.png` is a transparent ImageGen plate. The left half is Garrick's bronze fortress with a gold lion keystone. The right half is Yue Zheng's jade and ochre mountain seal. The plate contains both source silhouettes at full resolution.

`python3 tools/sprites/bastion_vfx.py` splits the plate and bakes the landmark reveals, expanding impacts, charge ribbons, and guard loops. Build the runtime atlas with `npm run sprites:optimize`. The project handoff records the unrelated `fx-fo-p2-loop` retention step.

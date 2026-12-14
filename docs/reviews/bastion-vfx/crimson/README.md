# Yue Zheng · Crimson Bastion

Desktop Sprite Lab, Pixi combat, adjacent targets, 1440 × 1000 at DPR 2. The images use the same camera and crop.

![Left is the previous 1.5-cell ring. Right is the taller glow and larger shields at the same width](height.jpg)

![Left is the intermediate wider armor, right is the final 1.5-cell armor](compare.jpg)

The left panel shows the first crimson implementation at 3.105 cells. The right panel shows the final 1.5-cell width. The old dragon version is in [guardians](../guardians/yuezheng-linger-after.jpg).

- [Charge](yuezheng-charge-after.jpg) at 1.00 s and [slam](yuezheng-ult-after.jpg) at 1.77 s
- [Fading blast](yuezheng-linger-after.jpg) at 2.40 s and [armor loop](yuezheng-loop-after.jpg) at 3.45 s
- [S1](yuezheng-s1-after.jpg) and [standalone guard](yuezheng-buff-after.jpg)

In [the capture log](after.json), each sizes entry records the name, Pixi sprite width and board cell width in CSS pixels. Both armor layers and S1 guard measure 129.375 / 86.25 = 1.5 cells. The active status is listed in fx throughout its duration. Only the new armor is visible during the ultimate loop.

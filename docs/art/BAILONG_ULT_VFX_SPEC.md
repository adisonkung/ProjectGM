# Bai Long Ultimate VFX — สเปกสำหรับ gen ภาพด้วย AI

**ฮีโร่:** ไป๋หลง (Bai Long, ทวนมังกรขาว) · **สกิล:** Ultimate "Nine Dragon Sequence"
**ดูจังหวะก่อน gen:** `docs/reviews/bailong-ult-vfx-mock/mock.mp4` (ตัวอย่างมังกรวาดด้วยโค้ด จังหวะตรงกับเกม)
**ผู้ใช้เลือก:** ทาง B · gen ใหม่ทั้ง 6 ชุดจากมังกรภาพอ้างอิงตัวเดียวกัน

---

## 0. กติการวมทุกชุด (ต้องทำตามทุกชุด)

| เรื่อง | กติกา |
|---|---|
| พื้นหลัง | **ดำสนิท #000000** ทั้งภาพ (เกมแปลงความสว่างเป็นความโปร่งใส) ห้ามใส่ฉาก พื้นหญ้า หรือท้องฟ้า |
| ตัวละคร | **ห้ามมีไป๋หลงหรือคนใดในภาพ** วาดเฉพาะเอฟเฟกต์ |
| มุมกล้อง | ด้านข้าง 2D side view เหมือนเกมต่อสู้แนวนอน ทิศ "ข้างหน้า" = **ขวาของภาพ** เสมอ |
| ผืนภาพ | แผ่นเดียวเป็นตาราง (grid) ทุกช่องขนาดเท่ากัน **512 × 512 px** ไม่มีเส้นกรอบ ตัวเลข หรือป้ายในช่อง เรียงอ่านซ้าย→ขวา บน→ล่าง |
| ตำแหน่งอ้างอิง | ทุกช่องสมมติว่าไป๋หลงยืนที่ **เท้า (50 %, 82 %) ของช่อง** สูง ~200 px (หัวที่ ~43 %) ให้มังกร/เอฟเฟกต์จัดรอบจุดนี้เหมือนกันทุกช่องและทุกชุด |
| ขอบ | เอฟเฟกต์ห้ามล้นหรือถูกตัดที่ขอบช่อง (เว้นขอบ ~16 px) ยกเว้นที่ระบุในชุด |
| สไตล์ | ภาพวาดดิจิทัลแนวแฟนตาซีจีน (wuxia) เส้นสะอาด เรืองแสง ไม่ใช่ pixel art ไม่ใช่ 3D render |
| สี | มังกร: ขาวมุก แกนสว่างขาว ขอบฟ้าใส (cyan / azure) เขาและครีบทองอ่อน ดวงตาฟ้าเข้ม · ไฟ: ทองขาวแกนกลาง ขอบส้ม (เปลี่ยนเป็นไฟฟ้าได้ ถ้าต้องการ) |
| ความต่อเนื่อง | **เฟรมสุดท้ายของชุดหนึ่ง = ท่าเริ่มของชุดถัดไป** (ตำแหน่ง ทิศหัว ขนาด) ระบุไว้ในหัวข้อ "เริ่ม/จบ" ของแต่ละชุด |
| ความเร็ว | เฟรมห่างกันเท่า ๆ กัน การเคลื่อนไหวลื่น ไม่กระโดดตำแหน่ง |

**แนบทุกครั้งที่ gen:** ภาพอ้างอิงมังกร (ชุด 0) + ภาพเฟรมสุดท้ายของชุดก่อนหน้า

**สิ่งที่โค้ดทำเอง (ไม่ต้องวาด):** แบ่งชั้นหน้า/หลังตัวละคร, ย้ายตำแหน่งตามการกระโดด, เฟดรอยต่อระหว่างชุด, สั่นจอ, แฟลช, อนุภาคเสริม

---

## ชุด 0 — Dragon Reference Sheet (ภาพอ้างอิง ไม่ใช้ในเกม)

ใช้เป็นต้นแบบมังกรตัวเดียวกันทุกชุด

- ผืน 1536 × 1024 px พื้นดำ
- มังกร 3 มุม: ด้านข้างหันขวาเต็มตัว · หัวระยะใกล้ (ข้าง + 3/4) · ตัวขดเป็นวงกลม
- ลำตัวยาวเรียวแบบมังกรจีน (ไม่มีปีก) ขาเล็ก 4 ขา หางเป็นพู่แสง

**Prompt (EN):**
```
Character design reference sheet of a single Chinese spirit dragon, side view facing right, full body, plus close-up head
(side and three-quarter) and a coiled pose. Long slender serpentine body, no wings, four small clawed legs, flowing
whiskers, pale-gold antler horns, pearl-white scales with bright white glowing core and cyan-azure luminous rim light,
dorsal fin of soft light, tail ending in a plume of light, deep blue glowing eyes. Ethereal energy spirit, semi-translucent
glowing edges. Clean digital painting, wuxia fantasy game VFX style. Pure black background #000000, no ground, no text.
```

---

## ชุด 1 — Charge Aura (ออร่ามังกรตอนชาร์จ)

| | |
|---|---|
| เกม | 0.08 → 0.77 วิ (CHARGE_START → ยืดตัว) |
| เฟรม | **16** (ตาราง 4 × 4) |
| ชั้น | วาดเต็มตัว (โค้ดแบ่งหน้า/หลังตามรอบเกลียว) |
| เริ่ม | ไม่มีอะไร → ประกายเล็ก ๆ ที่พื้นใต้เท้า |
| จบ | มังกรเต็มตัววนรอบลำตัวระดับอก หัวอยู่**ขวา**ของตัวละคร หันขึ้น |

**ลำดับเฟรม:**
- F1–F3: วงเวทแสงฟ้าบาง ๆ ก่อตัวบนพื้นรอบเท้า (วงรีแบน กว้าง ~60 % ของช่อง) ประกายลอยขึ้น
- F4–F8: หัวมังกรโผล่จากวงพื้น ลำตัวเริ่มเป็นเกลียววนขึ้นรอบตัว (จุดเท้า)
- F9–F14: มังกรวนเกลียวขึ้น 2 รอบ จากระดับเข่าถึงระดับอก ออร่ารูปทรงไข่สว่างขึ้นรอบตัว
- F15–F16: วงเกลียวแน่นที่สุด ออร่าสว่างสุด (peak)

**Prompt (EN):**
```
16-frame VFX sprite sheet, 4x4 grid, each cell 512x512, pure black background, no characters, no text, no borders.
Charging dragon aura around an (invisible) warrior standing at the bottom center of each cell. A thin glowing azure magic
circle forms on the ground, then a pearl-white Chinese spirit dragon with cyan rim light emerges from it and spirals
upward around the warrior's body two full turns, from knee height to chest height, inside an egg-shaped glowing aura.
Energy intensifies every frame, last frames brightest. Consistent dragon design (use attached reference). Side view,
wuxia fantasy digital painting, smooth evenly spaced animation frames.
```

---

## ชุด 2 — Figure-8 Loop (มังกรหมุนเลข 8 แนวนอน)

| | |
|---|---|
| เกม | 0.97 → 1.60 วิ (ระหว่างควงทวน · ฮิต 1 ที่ 1.37) |
| เฟรม | **16** (ตาราง 4 × 4) · วนครบ **1 รอบพอดี** |
| ชั้น | วาดเต็มตัว · ตรงกลางเลข 8 มังกรผ่าน**หน้า**ตัวครั้งหนึ่ง และ**หลัง**ตัวอีกครั้ง (โค้ดตัดชั้นให้) |
| ขนาดวง | เลข 8 แนวนอน (∞) กว้าง ~75 % ของช่อง สูง ~30 % ศูนย์กลางที่ระดับอก (~62 % จากบน) |
| เริ่ม | หัวมังกรอยู่ปลายวงขวา (ข้างหน้าตัวละคร) ระดับอก |
| จบ | กลับมาที่ปลายวงขวาเหมือนเฟรมแรก (เฟรม 17 = เฟรม 1) |

**ลำดับเฟรม:**
- F1: ปลายวงขวา หัวเริ่มเลี้ยวขึ้น
- F2–F4: โค้งบน-ขวา → ตัดผ่านตรงกลาง (ผ่านหน้าตัว) ลงซ้าย
- F5–F8: วงซ้าย (ข้างหลังตัวละคร) โค้งล่าง → บน
- F9–F12: ตัดผ่านตรงกลางอีกครั้ง (ผ่านหลังตัว) ลงขวา · ช่วง F8–F10 = จังหวะฮิต 1 ให้มีประกายรอยหางสว่างขึ้น
- F13–F16: วงขวา กลับสู่จุดเริ่ม

**Prompt (EN):**
```
16-frame looping VFX sprite sheet, 4x4 grid, each cell 512x512, pure black background, no characters, no text, no borders.
A pearl-white Chinese spirit dragon with cyan glowing rim flies one complete horizontal figure-eight (infinity symbol)
loop around an invisible warrior at the bottom center, the loop centered at chest height, about 75% of the cell wide.
Its long body trails smoothly along the infinity path with light streaks. Frame 1 and frame 16 connect seamlessly.
Side view, wuxia fantasy digital painting, consistent dragon design from the attached reference.
```

---

## ชุด 3 — Move Behind (มังกรกลับไปข้างหลัง)

| | |
|---|---|
| เกม | 1.60 → 1.77 วิ (ควงจังหวะสุดท้าย) |
| เฟรม | **8** (ตาราง 4 × 2) |
| ชั้น | หลังตัวละครทั้งหมด |
| เริ่ม | = จบชุด 2 (ปลายวงขวา ระดับอก) |
| จบ | มังกรลอยอยู่**หลังและเหนือไหล่** ตัวละคร (หัวที่ ~42 % จากซ้าย, ~28 % จากบน) **หัวหันไปทางขวา** ปากปิด ลำตัวทอดยาวไปทางซ้ายล่าง |

**ลำดับเฟรม:** โค้งกว้างจากด้านหน้าอ้อมใต้/ซ้ายขึ้นไปด้านหลังเหนือไหล่ (เส้นโค้งเดียว ลื่น) แล้วตั้งหัวหันไปข้างหน้า F7–F8 นิ่งเกือบหยุด

**Prompt (EN):**
```
8-frame VFX sprite sheet, 4x2 grid, each cell 512x512, pure black background, no characters, no text.
The pearl-white Chinese spirit dragon (attached reference) swoops in one smooth arc from in front of an invisible warrior
around and up to hover behind and above the warrior's shoulder, ending with its head facing right (forward), mouth
closed, long body trailing down to the left. Last two frames nearly still. Side view, wuxia fantasy digital painting.
```

---

## ชุด 4 — Fire Breath (พ่นไฟตอนแทง)

| | |
|---|---|
| เกม | 1.77 → 2.12 วิ (แทง · ฮิต 2 ที่ 1.81) |
| เฟรม | **12** (ตาราง 4 × 3) |
| ชั้น | มังกรอยู่หลังตัวละคร · **ไฟวาดทับหน้า** (gen รวมกันได้ โค้ดแยกไฟออกตามสี) |
| เริ่ม | = จบชุด 3 |
| ทิศไฟ | จากปากไปทางขวา ลงเล็กน้อย (~15°) ขนานแนวทวนที่แทงระดับอก ยาวถึงขอบขวาของช่อง (ชุดนี้ให้ไฟล้นขอบขวาได้) |
| จบ | ไฟจางเหลือควัน/ประกาย มังกรหุบปาก ท่ากลับเหมือนเฟรมแรก |

**ลำดับเฟรม:**
- F1–F2: มังกรเงยหัวง้าง แกนแสงในปาก
- F3: **ระเบิดไฟออก (ตรงฮิต 2)** ไฟพุ่งเต็มความยาวทันที แกนขาวทอง
- F4–F8: ไฟต่อเนื่อง หนาแน่น ปลายไฟม้วนเป็นเปลว
- F9–F12: ไฟบางลง แตกเป็นประกาย/ถ่านลอย มังกรหุบปาก

**Prompt (EN):**
```
12-frame VFX sprite sheet, 4x3 grid, each cell 512x512, pure black background, no characters, no text.
The pearl-white Chinese spirit dragon (attached reference) hovers behind and above an invisible warrior's shoulder, head
facing right. It rears back, then breathes a powerful cone of dragon fire forward to the right, angled slightly downward,
at chest height of the warrior, reaching the right edge of the cell: white-gold core, orange flame edges, swirling flame
tips. The fire bursts to full length on frame 3, sustains, then breaks into embers and sparks while the dragon closes its
mouth. Side view, wuxia fantasy digital painting.
```

---

## ชุด 5 — Ascent Coil (ม้วนขึ้นฟ้าตามที่กระโดด)

| | |
|---|---|
| เกม | 2.27 → 2.63 วิ (กระโดดขึ้นถึงจุดสูงสุด) |
| เฟรม | **12** (ตาราง 4 × 3) |
| ชั้น | วาดเต็มตัว (โค้ดแบ่งหน้า/หลังตามรอบเกลียว) |
| ตำแหน่ง | **วาดเกลียวอยู่กับที่รอบจุดศูนย์กลางช่อง** (โค้ดยกตามตัวละครที่กระโดดเอง) |
| เริ่ม | หัวมังกรอยู่ด้านหลังซ้าย ระดับกลางช่อง ลำตัวลงล่าง (ต่อจากท่าจบชุด 4) |
| จบ | มังกรเหยียดตัวพุ่งขึ้น หัวอยู่บนสุดของช่อง หันขึ้นเยื้องขวา ลำตัวม้วนอยู่ด้านล่าง |

**ลำดับเฟรม:** เกลียวขึ้น 1.5 รอบรอบแกนกลางช่อง (วงรีกว้าง ~55 % สูง ~15 % ต่อรอบ) ไล่ระดับจากกลางช่องขึ้นถึงบน มีลมหมุน/ริ้วแสงตามทาง

**Prompt (EN):**
```
12-frame VFX sprite sheet, 4x3 grid, each cell 512x512, pure black background, no characters, no text.
The pearl-white Chinese spirit dragon (attached reference) coils upward in a tight helix, 1.5 turns around the vertical
center axis of the cell, as if wrapping around a leaping warrior, rising from the middle of the cell to the top. Wind
swirls and light streaks follow the spiral. Final frames: the dragon stretches upward, head at the top, body coiled below.
Side view, wuxia fantasy digital painting.
```

---

## ชุด 6 — Dive + Explosion (พุ่งลงพื้นและระเบิด)

สองแผ่น gen แยกกัน (ภาพเคลื่อนที่คนละแบบ)

### 6A — Dive (ดิ่งลง)

| | |
|---|---|
| เกม | 2.63 → 2.855 วิ (ฮิต 3) |
| เฟรม | **8** (ตาราง 4 × 2) · ช่องสูง: **512 × 1024 px** (แนวตั้ง) |
| เริ่ม | หัวที่บนสุดของช่อง หันลง (ต่อจากชุด 5 กลับหัว) |
| จบ | หัวแตะพื้นที่จุด **(50 %, 95 %)** ของช่อง ลำตัวทอดยาวขึ้นข้างบน |
| ทาง | ดิ่งจากบนเยื้องซ้ายลงตรงลงจุดกระทบ **เร่งความเร็ว** (เฟรมแรก ๆ ระยะสั้น เฟรมท้ายระยะยาว) มีเส้นความเร็วตามหลัง |

**Prompt (EN):**
```
8-frame VFX sprite sheet, 4x2 grid, each cell 512x1024 (tall), pure black background, no characters, no text.
The pearl-white Chinese spirit dragon (attached reference) dives head-first from the top of the cell straight down,
accelerating, until its head hits the ground at the bottom center on the last frame. Long body stretched above, speed
lines and light trails, intense cyan glow. Side view, wuxia fantasy digital painting.
```

### 6B — Ground Explosion (ระเบิดที่พื้น)

| | |
|---|---|
| เกม | 2.855 → 3.40 วิ |
| เฟรม | **16** (ตาราง 4 × 4) · ช่อง **768 × 768 px** |
| จุดศูนย์กลาง | จุดกระทบที่พื้น **(50 %, 80 %)** ของช่อง |
| ลำดับ | F1–F2 แฟลชขาวทรงกลม · F3–F6 เสาแสงพุ่งขึ้น + หัวมังกรคำรามในเสา (หันขวา) + คลื่นวงรีแผ่บนพื้น · F7–F11 คลื่นกว้างสุด หินแตก เศษกระเด็น · F12–F16 แสงสลายเป็นประกาย/ควันฟ้าจางหาย (เฟรมท้ายเกือบว่าง) |

**Prompt (EN):**
```
16-frame VFX sprite sheet, 4x4 grid, each cell 768x768, pure black background, no characters, no text.
Massive ground impact explosion of a spirit dragon at the bottom center of the cell: white flash, then a tall pillar of
cyan-white light erupts upward with a roaring Chinese dragon head inside it facing right, a flat elliptical shockwave
ring expands along the ground, cracked stone and debris fly outward, then everything dissolves into glowing sparks and
azure mist, last frame nearly empty. Side view, wuxia fantasy digital painting.
```

---

## สรุปไฟล์ที่ต้องส่ง

| ชุด | ชื่อไฟล์ | ตาราง | ช่อง |
|---|---|---|---|
| 0 | `bl_ult_dragon_ref.png` | – | 1536 × 1024 |
| 1 | `bl_ult_1_charge.png` | 4 × 4 | 512 |
| 2 | `bl_ult_2_figure8.png` | 4 × 4 | 512 |
| 3 | `bl_ult_3_moveback.png` | 4 × 2 | 512 |
| 4 | `bl_ult_4_breath.png` | 4 × 3 | 512 |
| 5 | `bl_ult_5_ascent.png` | 4 × 3 | 512 |
| 6A | `bl_ult_6a_dive.png` | 4 × 2 | 512 × 1024 |
| 6B | `bl_ult_6b_explosion.png` | 4 × 4 | 768 |

วางไว้ที่ `assets/heroes/BaiLong/v4/vfx/` (หรือแนบมาในแชตเป็น zip) · ส่งทีละชุดได้ ผมจะต่อเข้าเกมและทำวิดีโอเทียบให้ดูทีละชุด

**ถ้า AI ทำตารางไม่ได้:** gen เป็นภาพเดี่ยวทีละเฟรม (ตั้งชื่อ `_01`, `_02`, …) ขนาดเท่ากันก็ได้ ผมประกอบเอง
**ถ้าตำแหน่งเพี้ยนเล็กน้อยระหว่างเฟรม:** ไม่เป็นไร โค้ดจัดตำแหน่งหัวมังกรให้ตรงเส้นทางได้

# Bai Long Ultimate VFX — รายการชิ้นส่วนที่ต้อง gen ด้วย AI

**ฮีโร่:** ไป๋หลง (Bai Long, ทวนมังกรขาว) · **สกิล:** Ultimate "Nine Dragon Sequence"
**ดูจังหวะ:** `docs/reviews/bailong-ult-vfx-mock/mock.mp4`

## วิธีทำงาน

AI วาด**ภาพนิ่ง**เป็นชิ้น ๆ เท่านั้น ส่วนการเคลื่อนไหวทั้งหมด (มังกรบินเลข 8, ม้วนขึ้นฟ้า, ดิ่งลง, ไฟพุ่ง, ระเบิด)
ทำในโค้ดตามเส้นทางเดียวกับวิดีโอตัวอย่าง:

- **มังกร:** โค้ดดัดภาพมังกรทั้งตัวให้โค้งไปตามทางบิน (หัวแข็ง ลำตัวยืดหยุ่น) และแบ่งชั้นหน้า/หลังไป๋หลงเอง
- **ไฟ ประกาย ควัน เศษหิน:** โค้ดยิงเป็นอนุภาคจากภาพชิ้นเล็ก หมุน ย่อขยาย และจางเอง
- **วงเวท คลื่นกระแทก:** วาดแบบมองจากด้านบนเป็นวงกลม โค้ดบีบเป็นวงรีบนพื้นและหมุนเอง

**ไม่ต้องวาดหลายเฟรม ไม่ต้องทำ sprite sheet** (ยกเว้นที่ระบุว่าเป็นตาราง = หลายแบบให้สุ่ม ไม่ใช่เฟรมต่อเนื่อง)

## กติการวม

| เรื่อง | กติกา |
|---|---|
| พื้นหลัง | **ชิ้นที่เรืองแสง** (ไฟ ออร่า วงเวท ประกาย คลื่น เสาแสง): **ดำสนิท #000000** · **ชิ้นทึบ** (มังกร เศษหิน): **PNG โปร่งใส** ถ้าทำไม่ได้ใช้ **ชมพูบานเย็น #FF00FF ล้วน** |
| ห้าม | ตัวละครคน ฉาก พื้นดิน ตัวหนังสือ กรอบ ลายน้ำ |
| มุมมอง | ด้านข้าง 2D ทิศหน้า = **ขวา** (ยกเว้นชิ้นที่ระบุว่ามองจากบน) |
| สไตล์ | ภาพวาดดิจิทัลแฟนตาซีจีน (wuxia) เรืองแสง เส้นสะอาด · ไม่ใช่ pixel art · ไม่ใช่ 3D render |
| สีหลัก | ขาวมุก แกนขาวสว่าง ขอบฟ้าใส cyan/azure · เขาและครีบทองอ่อน · ไฟ: แกนขาวทอง ขอบส้ม |
| ขอบ | ชิ้นต้องอยู่ครบในภาพ เว้นขอบ ~5 % ไม่ถูกตัด |

**ลำดับที่แนะนำ:** gen **A1 ก่อน** แล้วแนบ A1 เป็นภาพอ้างอิงทุกชิ้นที่ gen ต่อ เพื่อให้สีและสไตล์เดียวกัน

---

## A · มังกร (ตัวหลัก)

### A1 — มังกรทั้งตัว หุบปาก ★ สำคัญที่สุด

- **ขนาด:** 2048 × 512 px · พื้นโปร่งใส (หรือ #FF00FF)
- **ท่า:** ด้านข้างเต็มตัว **หัวอยู่ขวา หางอยู่ซ้าย** ลำตัวยืด**ตรงแนวนอนที่สุด** อยู่กลางภาพ (คลื่นเล็กน้อยได้ โค้ดดึงตรงเองได้)
- **ส่วนประกอบ:** หัวหุบปาก ตามองไปข้างหน้า · เขากวางทองอ่อน · หนวดยาว · ครีบหลังแสง · ขา 4 ขาเล็ก**แนบชิดลำตัว** (ไม่กาง) · หางจบเป็นพู่แสง
- **สัดส่วน:** หัวยาว ~18–22 % ของตัว ลำตัวหนาสม่ำเสมอ ค่อย ๆ เรียวไปทางหาง ไม่มีปีก

```
A single Chinese spirit dragon in perfect side view, facing right, head on the right edge and tail on the left edge,
its long serpentine body stretched straight and horizontal across the image, centered. Mouth closed, eyes looking
forward, pale-gold antler horns, long flowing whiskers, soft glowing dorsal fin, four small clawed legs tucked close to
the body, no wings, tail ending in a plume of light. Pearl-white scales with bright white glowing core and cyan-azure
luminous rim light, deep blue glowing eyes, ethereal semi-translucent energy edges. Wuxia fantasy game VFX, clean
digital painting. Transparent background, no ground, no text. Wide 4:1 image.
```

### A2 — มังกรทั้งตัว อ้าปากคำราม

- **เหมือน A1 ทุกอย่าง ต่างแค่ปาก** (ใช้ตอนพ่นไฟและตอนคำรามในเสาแสง)
- **วิธี gen:** ใช้ A1 เป็นภาพตั้งต้น แล้ว**แก้เฉพาะบริเวณหัว** (inpaint / edit) ให้อ้าปากกว้าง เห็นเขี้ยว แสงสว่างในคอ — ลำตัวและตำแหน่งต้องตรงกับ A1 เป๊ะ

```
Edit only the head of the attached dragon: open its jaws wide in a roar, sharp fangs visible, bright white-gold light
glowing inside the mouth and throat. Keep everything else (body, pose, position, size, colors, horns, legs, tail)
exactly identical. Transparent background.
```

> ถ้า AI ทำตัวตรงไม่ได้หรือหัวเพี้ยน ให้ส่งแยกเป็น **A3 หัว** (1024 × 1024, หัวด้านข้างหันขวา หุบ + อ้า) และ **A4 แถบลำตัว** (2048 × 256 แถบเกล็ดตรงยาว ต่อกันได้ซ้ายขวา) แทน — ผมประกอบเองได้

---

## B · ชาร์จ (ชุด 1)

### B1 — วงเวทมังกร (มองจากด้านบน)

- **ขนาด:** 1024 × 1024 · พื้นดำ
- วงกลมเวทแสงฟ้า มีลายมังกรขดเป็นวงรอบขอบ อักขระโบราณ วงซ้อน 2–3 ชั้น ตรงกลางว่าง

```
Top-down view of a circular glowing magic sigil, a stylized Chinese dragon coiled around the outer ring, ancient runes,
two to three concentric rings, empty center. Cyan-azure and white light lines, soft glow. Perfectly centered, flat
top-down view. Pure black background, no text.
```

### B2 — ออร่ารอบตัว

- **ขนาด:** 512 × 1024 · พื้นดำ
- ออร่าพลังทรงไข่แนวตั้ง ขอบเป็นเปลวแสงพลิ้วขึ้น ตรงกลางโปร่งกว่าขอบ

```
Vertical egg-shaped energy aura, soft flickering flame-like edges rising upward, brighter rim and more transparent
center, cyan-azure with white highlights, ethereal. Centered. Pure black background, no characters, no text.
```

---

## C · พ่นไฟ (ชุด 4)

### C1 — ก้อนเปลวไฟ 8 แบบ

- **ขนาด:** 1024 × 512 · ตาราง 4 × 2 (ช่องละ 256) · พื้นดำ
- เปลวไฟ 8 ก้อน**รูปทรงต่างกัน** (ให้สุ่ม) แต่ละก้อนอยู่กลางช่อง แกนขาวทอง ขอบส้ม ปลายม้วน

```
Eight separate fire puff sprites in a 4x2 grid, each centered in its own cell with empty space around it, all different
shapes: billowing flame puffs with white-gold hot core, orange edges and curling flame tips. Painterly fantasy VFX.
Pure black background, no grid lines, no text.
```

### C2 — แกนลำไฟ

- **ขนาด:** 1024 × 256 · พื้นดำ
- ลำไฟทรงกรวยแนวนอน **ต้นทางซ้าย (แคบ สว่างขาว) → ปลายขวา (กว้าง จางเป็นเปลว)**

```
Horizontal cone of dragon fire breath, narrow and white-hot on the left, widening to the right into orange swirling
flames that fade out at the right edge. Side view. Pure black background, no characters, no text.
```

---

## D · อนุภาคและริ้วแสง (ใช้ทุกชุด)

### D1 — ประกาย 8 แบบ

- **ขนาด:** 512 × 256 · ตาราง 4 × 2 (ช่องละ 128) · พื้นดำ
- ดาว 4 แฉก · ดาว 6 แฉก · จุดแสงกลม · ประกายยาว · ถ่านไฟส้ม · หยดแสงฟ้า · เกล็ดมังกรเรืองแสง · ดอกแสงเล็ก

```
Eight small glowing particle sprites in a 4x2 grid, each centered in its own cell: 4-point star sparkle, 6-point star,
round soft light dot, long streak glint, orange ember, cyan light droplet, glowing dragon scale, tiny light flower.
Cyan, white and gold glow. Pure black background, no grid lines, no text.
```

### D2 — หมอก/ควันพลังงาน 4 แบบ

- **ขนาด:** 1024 × 256 · ตาราง 4 × 1 (ช่องละ 256) · พื้นดำ

```
Four soft wispy energy mist puffs in a 4x1 grid, each centered in its own cell, different shapes, azure-cyan with white
highlights, semi-transparent, painterly. Pure black background, no grid lines, no text.
```

### D3 — ริ้วแสงตามหาง

- **ขนาด:** 1024 × 128 · พื้นดำ
- ริ้วแสงแนวนอน หัวขวาสว่างแหลม หางซ้ายจางบางเป็นเส้นพลิ้ว (ใช้ตามหลังมังกรตอนบินเร็ว/ดิ่ง)

```
Horizontal light streak trail, bright sharp white head on the right fading into thin wavy cyan wisps toward the left.
Motion trail VFX. Pure black background, no text.
```

---

## E · ระเบิด (ชุด 6)

### E1 — คลื่นกระแทก (มองจากด้านบน)

- **ขนาด:** 1024 × 1024 · พื้นดำ
- วงแหวนคลื่นพลัง ขอบนอกคม ด้านในจาง มีเศษแสงกระจายรอบวง

```
Top-down view of a circular energy shockwave ring, sharp bright outer edge fading toward the center, small light shards
scattered around the ring, cyan and white. Perfectly centered, flat. Pure black background, no text.
```

### E2 — เสาแสง

- **ขนาด:** 512 × 2048 · พื้นดำ
- เสาแสงแนวตั้ง ฐานล่างกว้างสว่างจ้า ปลายบนเรียวจาง มีพลังหมุนวนรอบเสา

```
Tall vertical pillar of cyan-white light erupting upward, wide and blinding at the bottom, tapering and fading at the
top, swirling energy wisps spiraling around it. Centered. Pure black background, no text.
```

### E3 — แฟลชกระแทก

- **ขนาด:** 1024 × 1024 · พื้นดำ
- แฟลชระเบิดทรงดาว แกนขาวจ้า รังสีแหลมหลายแฉก

```
Bright impact flash burst, blinding white core with sharp radiating light rays and a soft cyan halo, centered. Pure
black background, no text.
```

### E4 — เศษหิน 8 ก้อน

- **ขนาด:** 512 × 256 · ตาราง 4 × 2 (ช่องละ 128) · **พื้นโปร่งใส** (หรือ #FF00FF)
- หินแตกสีเทาเข้ม ขอบมีแสงฟ้าสะท้อน รูปทรงต่างกัน

```
Eight small broken rock chunk sprites in a 4x2 grid, each centered in its own cell, different jagged shapes, dark grey
stone with faint cyan rim light. Transparent background, no grid lines, no text.
```

---

## สรุปไฟล์

| รหัส | ชื่อไฟล์ | ขนาด | พื้น | ใช้ในชุด |
|---|---|---|---|---|
| **A1** | `bl_dragon_closed.png` | 2048 × 512 | โปร่งใส | ทุกชุด |
| **A2** | `bl_dragon_open.png` | 2048 × 512 | โปร่งใส | 4 พ่นไฟ · 6 ระเบิด |
| B1 | `bl_fx_circle.png` | 1024 × 1024 | ดำ | 1 ชาร์จ |
| B2 | `bl_fx_aura.png` | 512 × 1024 | ดำ | 1 ชาร์จ |
| C1 | `bl_fx_flames.png` | 1024 × 512 (4 × 2) | ดำ | 4 พ่นไฟ |
| C2 | `bl_fx_breath.png` | 1024 × 256 | ดำ | 4 พ่นไฟ |
| D1 | `bl_fx_sparks.png` | 512 × 256 (4 × 2) | ดำ | ทุกชุด |
| D2 | `bl_fx_mist.png` | 1024 × 256 (4 × 1) | ดำ | 1 · 5 · 6 |
| D3 | `bl_fx_trail.png` | 1024 × 128 | ดำ | 2 · 5 · 6 |
| E1 | `bl_fx_shockwave.png` | 1024 × 1024 | ดำ | 6 ระเบิด |
| E2 | `bl_fx_pillar.png` | 512 × 2048 | ดำ | 6 ระเบิด |
| E3 | `bl_fx_flash.png` | 1024 × 1024 | ดำ | 2 ฮิต 1 · 4 ฮิต 2 · 6 ฮิต 3 |
| E4 | `bl_fx_rocks.png` | 512 × 256 (4 × 2) | โปร่งใส | 6 ระเบิด |

รวม **13 ภาพ** · วางที่ `assets/heroes/BaiLong/v4/vfx/` หรือแนบ zip ในแชต

- **ขนาดไม่ตรงเป๊ะได้:** ขอแค่สัดส่วนใกล้เคียง ผมย่อ/ขยายเอง
- **ส่งทีละส่วนได้:** เริ่มจาก A1 (+ A2) ผมจะต่อมังกรเข้าเส้นทางบินให้ดูก่อน ส่วนที่ยังไม่มีใช้ภาพชั่วคราว

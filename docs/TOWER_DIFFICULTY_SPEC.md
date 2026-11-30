# Eldervane Tower — Difficulty & Reward Specification

**Status:** Draft — Pending First Major Balance Pass

## 1. Difficulty Modes

Patch 1 มี 2 ระดับความยาก โดยไม่เพิ่ม Elite เป็นระดับที่สามในตอนนี้

| Mode | Floors | จุดประสงค์ |
|---|---|---|
| Normal | F1–F10 | Main progression และพัฒนาทีม |
| Nightmare | F1–F10 | Endgame และ Tactical Combat |

- ปลดล็อก Nightmare เมื่อผ่าน Normal F10
- Max Level ของ Patch 1 ยังคงเป็น 10
- Nightmare ช่วงต้นควรเข้าถึงได้ด้วยทีมที่เพิ่งผ่าน Normal
- Nightmare ช่วงท้ายต้องอาศัยการฟาร์มวัตถุดิบ สร้างและพัฒนา Gear อัปเกรดสกิล และจัดทีมอย่างเหมาะสม
- AUTO ควรผ่านได้ยากในช่วง Endgame แต่ไม่บังคับปิด AUTO

## 2. Difficulty Design

Nightmare ใช้ฉากและมอนสเตอร์เดิมได้ โดยปรับ Enemy Stats, Wave Composition, AI และ Boss Mechanics ตามความเหมาะสม

| Parameter | Normal | Nightmare |
|---|---|---|
| HP / ATK / DEF | ตาม Balance ปัจจุบัน | เพิ่มตามแต่ละชั้น |
| Enemy Composition | พื้นฐาน | เพิ่ม Synergy และแรงกดดัน |
| Boss Mechanics | พื้นฐาน | Enhanced Mechanics |
| Tactical Requirement | ตามความยากของชั้น | สูงขึ้น โดยเฉพาะ F7–F10 |

ไม่ล็อก Stat Multiplier หรือ Win Rate ในเอกสารนี้ ให้กำหนดจาก Combat Simulation ในรอบ Balance ใหญ่ เพื่อหลีกเลี่ยง Difficulty Cliff และการเพิ่ม Stat ซ้อนกันมากเกินไป

## 3. Reward System — Temporary Implementation

**Gear ของ Eldervane มาจากระบบ Crafting ไม่ใช่การดรอป Gear สำเร็จรูปจาก Tower**

ในระหว่างพัฒนา ให้ใช้ Gold เป็นรางวัลชั่วคราวสำหรับทั้งสองโหมด

| Reward | Normal | Nightmare |
|---|---|---|
| Gold | เปิดใช้งาน | เปิดใช้งาน |
| Gear Drop | ไม่มี | ไม่มี |
| Additional Rewards | ยังไม่กำหนด | TBD — First Major Balance Pass |

- จำนวน Gold และความแตกต่างระหว่างสองโหมดยังไม่ล็อก
- ไม่เพิ่ม Gear Drop Table หรือ Gear Tier Drop Rate ให้ Tower
- ไม่เปลี่ยนระบบ Crafting และแหล่งวัตถุดิบเดิม
- First Clear Reward และ Repeat Clear Reward ให้แยกการกำหนดค่าได้ โดยยังไม่ล็อกจำนวนหรือรางวัลเพิ่มเติม

## 4. First Major Balance Pass — Mandatory TODO

> **IMPORTANT:** เมื่อเริ่มปรับ Balance ใหญ่รอบแรก ต้องกลับมากำหนดรางวัลเพิ่มเติมของ Nightmare โดยเฉพาะ ห้ามถือว่า Gold-only เป็น Reward Design ขั้นสุดท้าย

- [ ] กำหนด Gold ของ Normal และ Nightmare แยกตาม Floor
- [ ] กำหนด Nightmare Exclusive / Additional Rewards ให้มีแรงจูงใจในการผ่านและฟาร์ม
- [ ] พิจารณาวัตถุดิบ Crafting, Skill Upgrade Material หรือรางวัลพิเศษอื่น ๆ โดยยังไม่อนุมัติรายการใดล่วงหน้า
- [ ] กำหนด First Clear และ Repeat Clear Rewards แยกกัน
- [ ] ตรวจสอบความคุ้มค่าต่อ Stamina/Key (หากมี) และเวลาต่อรอบ
- [ ] ทดสอบผลกระทบต่อ Crafting Economy, Gold Economy และระยะเวลา Progression
- [ ] ทดสอบ AUTO และ Tactical ด้วย Combat Simulator ทุก Floor
- [ ] ตรวจสอบว่าทีมที่จบ Normal สามารถเริ่ม Nightmare ได้โดยไม่ต้องมีของที่ยังหาไม่ได้
- [ ] ยืนยันว่า Nightmare F7–F10 เป็น Endgame ที่ต้องพัฒนาทีมจริงจัง

## 5. Future Expansion

สามารถเพิ่ม Normal และ Nightmare ชั้นใหม่ใน Patch ถัดไปได้ โดยไม่จำเป็นต้องเพิ่ม Difficulty Mode ใหม่ ทั้งนี้จำนวนชั้นและเพดาน Level ของ Patch ถัดไปยังไม่ล็อก

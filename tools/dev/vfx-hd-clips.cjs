// The eleven HDR skill effects (tools/sprites/hd/) in the real sprite lab, stepped on a frozen page clock (30 fps, exact times).
// Stills:  node tools/dev/vfx-hd-clips.cjs stills <url> <out dir>          one sheet of key frames per skill
// Clips:   node tools/dev/vfx-hd-clips.cjs clips <before url> <after url> <out dir>   (two dev servers) side by side
// VFX_RENDER=dom, SET=hd|round3|round4|…|boss|boss2|boss3|mon|basics|relic|all, ONLY=raven-s2,kael-s1
const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const [mode, ...args] = process.argv.slice(2);
const out = args.pop();
const render = process.env.VFX_RENDER || 'pixi';
// name, lab query, action, target distance, clip length (s), title, still times (ms), crop offset and how much wider the frame is
const SETS = { hd: [
  ['raven-s2', 'hero=raven&enemy=alpha_wolf&bg=forest-1', 'skill2', 1, 1.9, 'เรเวน · S2', [300, 470, 540, 600, 700, 850]],
  ['raven-ult', 'hero=raven&enemy=alpha_wolf&bg=forest-1', 'ult', 1, 3.1, 'เรเวน · อัลติ', [1200, 1400, 1520, 1600, 1750, 2100]],
  ['tangxun-s1', 'hero=tangxun&enemy=alpha_wolf&bg=forest-1', 'skill', 3, 1.9, 'ถังซวิ่น · S1', [500, 700, 760, 820, 900, 1000]],
  ['tangxun-s2', 'hero=tangxun&enemy=alpha_wolf&bg=misty-1', 'skill2', 3, 2.1, 'ถังซวิ่น · S2', [330, 480, 640, 830, 920, 1050]],
  ['kael-s1', 'hero=kael&enemy=alpha_wolf&bg=forest-1', 'skill', 1, 1.6, 'เคล · S1', [510, 550, 600, 680, 800, 1000]],
  ['kael-s2', 'hero=kael&enemy=alpha_wolf&bg=misty-1', 'skill2', 1, 1.9, 'เคล · S2', [350, 400, 760, 800, 880, 1050]],
  ['yuezheng-s2', 'hero=yuezheng&enemy=alpha_wolf&bg=forest-1', 'skill2', 1, 1.4, 'เยว่เจิ้ง · S2', [200, 250, 300, 360, 440, 600]],
  ['sylas-ult', 'hero=sylas&enemy=alpha_wolf&bg=twilight-1', 'ult', 4, 3.0, 'ไซลัส · อัลติ', [900, 1500, 1790, 1840, 1900, 2050], [70, 0]],
  ['linxue-s2', 'hero=linxue&bg=misty-1', 'skill2', 3, 2.3, 'หลินเสวี่ย · S2', [250, 480, 620, 760, 900, 1200]],
  ['sylvara-s2', 'hero=sylvara&enemy=alpha_wolf&bg=forest-1', 'skill2', 4, 4.2, 'ซิลวารา · S2', [700, 780, 1000, 1600, 2600, 2900], [90, 0]],
  ['forge', 'monster=ancient_forge_guardian&bg=equipment-hunt', 'forge_core_detonation', 4, 3.2, 'ผู้พิทักษ์เตาหลอม', [400, 900, 1120, 1200, 1320, 1600], [-130, 0]],
], round3: [ // SET=round3: eight more skills
  ['sylas-s2', 'hero=sylas&enemy=alpha_wolf&bg=twilight-1', 'skill2', 3, 2.0, 'ไซลัส · S2', [300, 460, 700, 930, 1060, 1200], [40, 40]],
  ['garrick-s2', 'hero=garrick&enemy=alpha_wolf&bg=forest-1', 'skill2', 1, 1.7, 'การ์ริก · S2', [330, 470, 530, 640, 800, 1000], [0, 40]],
  ['mirelle-s1', 'hero=mirelle&enemy=alpha_wolf&bg=misty-1', 'skill', 3, 2.2, 'มิเรลล์ · S1', [300, 480, 640, 900, 1000, 1200], [40, 40]],
  ['nyra-s1', 'hero=nyra&enemy=alpha_wolf&bg=forest-1', 'skill', 3, 2.2, 'ไนรา · S1', [350, 580, 680, 950, 1100, 1250], [40, 40]],
  ['raven-s1', 'hero=raven&enemy=alpha_wolf&bg=forest-1', 'skill', 1, 1.9, 'เรเวน · S1', [430, 500, 800, 860, 950, 1150], [0, 40]],
  ['han-s1', 'hero=han&enemy=alpha_wolf&bg=forest-1', 'skill', 1, 2.0, 'ฮั่น · S1', [600, 780, 840, 950, 1150, 1350], [0, 40]],
  ['fei-s2', 'hero=fei&enemy=alpha_wolf&bg=misty-1', 'skill2', 4, 1.9, 'เฟย · S2', [420, 620, 720, 850, 930, 1100], [70, 40]],
  ['lysa-ult', 'hero=lysa&bg=forest-1', 'ult', 3, 2.7, 'ไลซา · อัลติ', [500, 750, 1150, 1330, 1450, 1800], [30, 40]],
], round4: [ // SET=round4: eight more skills
  ['fei-s1', 'hero=fei&enemy=alpha_wolf&bg=forest-1', 'skill', 4, 1.7, 'เฟย · S1', [230, 350, 480, 620, 780, 950], [60, 40]],
  ['sylvara-s1', 'hero=sylvara&enemy=alpha_wolf&bg=misty-1', 'skill', 4, 2.2, 'ซิลวารา · S1', [400, 580, 720, 900, 1050, 1350], [60, 40]],
  ['sylas-s1', 'hero=sylas&enemy=alpha_wolf&bg=twilight-1', 'skill', 4, 2.4, 'ไซลัส · S1', [420, 560, 760, 950, 1100, 1400], [60, 40]],
  ['mordrienne-s1', 'hero=mordrienne&enemy=alpha_wolf&bg=misty-1', 'skill', 4, 2.4, 'มอร์เดรียนน์ · S1', [220, 420, 600, 760, 900, 1200], [60, 40]],
  ['lysa-s2', 'hero=lysa&bg=forest-1', 'skill2', 3, 2.8, 'ไลซา · S2', [450, 700, 900, 1150, 1350, 2100], [30, 40]],
  ['han-s2', 'hero=han&enemy=alpha_wolf&bg=forest-1', 'skill2', 2, 2.0, 'ฮั่น · S2', [260, 340, 450, 700, 950, 1300], [0, 40]],
  ['aren-s2', 'hero=aren&enemy=alpha_wolf&bg=twilight-1', 'skill2', 2, 2.8, 'อาเรน · S2', [480, 650, 850, 1200, 1600, 2300], [0, 40]],
  ['bailong-s1', 'hero=bailong&enemy=alpha_wolf&bg=misty-1', 'skill', 1, 1.8, 'ไป๋หลง · S1', [560, 640, 720, 800, 900, 1050], [40, 40]],
], round5: [ // SET=round5: eight more skills
  ['bailong-s2', 'hero=bailong&enemy=alpha_wolf&bg=twilight-1', 'skill2', 1, 1.8, 'ไป๋หลง · S2', [500, 540, 600, 680, 780, 920], [20, 20]],
  ['moye-s1', 'hero=moye&enemy=alpha_wolf&bg=misty-1', 'skill', 1, 1.7, 'โม่เย่ · S1', [220, 300, 420, 470, 580, 800], [20, 30]],
  ['vaelric-s1', 'hero=vaelric&enemy=alpha_wolf&bg=twilight-1', 'skill', 1, 2.0, 'เวลริค · S1', [450, 620, 680, 760, 900, 1100], [30, 20]],
  ['lysa-s1', 'hero=lysa&bg=misty-1', 'skill', 3, 1.9, 'ไลซา · S1', [180, 270, 400, 600, 760, 950], [40, 20]],
  ['mirelle-s2', 'hero=mirelle&enemy=alpha_wolf&bg=forest-1', 'skill2', 3, 2.6, 'มิเรลล์ · S2', [600, 980, 1080, 1200, 1500, 1680], [60, 60]],
  ['aren-s1', 'hero=aren&enemy=alpha_wolf&bg=forest-1', 'skill', 1, 1.7, 'อาเรน · S1', [340, 390, 450, 560, 750, 950], [20, 10]],
  ['nyra-ult', 'hero=nyra&enemy=alpha_wolf&bg=misty-1', 'ult', 3, 3.3, 'ไนรา · อัลติ', [1250, 1500, 1750, 1900, 2150, 2400], [60, -22]],
  ['sylvara-ult', 'hero=sylvara&enemy=alpha_wolf&bg=twilight-1', 'ult', 4, 5.0, 'ซิลวารา · อัลติ', [760, 850, 1250, 1500, 2200, 3300], [80, 14]],
], round6: [ // SET=round6: eight more skills
  ['elira-s1', 'hero=elira&bg=forest-1', 'skill', 3, 2.1, 'เอลิรา · S1', [240, 540, 640, 850, 1150, 1500], [30, 20]],
  ['elira-s2', 'hero=elira&bg=misty-1', 'skill2', 3, 2.2, 'เอลิรา · S2', [560, 680, 820, 1050, 1400, 1650], [30, 20]],
  ['lucien-s1', 'hero=lucien&bg=twilight-1', 'skill', 3, 1.8, 'ลูเซียน · S1', [300, 420, 560, 750, 950, 1200], [30, 20]],
  ['draeven-s2', 'hero=draeven&enemy=alpha_wolf&bg=twilight-1', 'skill2', 1, 2.3, 'เดรเวน · S2', [450, 850, 960, 1010, 1150, 1600], [20, 0]],
  ['draeven-ult', 'hero=draeven&enemy=alpha_wolf&bg=misty-1', 'ult', 1, 2.9, 'เดรเวน · อัลติ', [500, 900, 1130, 1300, 1700, 2200], [30, 0]],
  ['mordrienne-s2', 'hero=mordrienne&enemy=alpha_wolf&bg=forest-1', 'skill2', 3, 2.7, 'มอร์เดรียนน์ · S2', [560, 850, 1200, 1390, 1480, 1700], [60, 20]],
  ['nyra-s2', 'hero=nyra&enemy=alpha_wolf&bg=misty-1', 'skill2', 3, 2.4, 'ไนรา · S2', [700, 930, 1000, 1200, 1480, 1650], [60, 20]],
  ['moye-ult', 'hero=moye&enemy=alpha_wolf&bg=twilight-1', 'ult', 1, 2.9, 'โม่เย่ · อัลติ', [560, 790, 1060, 1480, 1570, 1800], [-20, 20]],
], round7: [ // SET=round7: eight more skills
  ['moye-s2', 'hero=moye&enemy=alpha_wolf&bg=twilight-1', 'skill2', 3, 1.9, 'โม่เย่ · S2', [250, 380, 540, 630, 760, 950], [45, 5]],
  ['vaelric-s2', 'hero=vaelric&enemy=alpha_wolf&bg=misty-1', 'skill2', 1, 2.1, 'เวลริค · S2', [430, 560, 720, 910, 990, 1240], [20, 0]],
  ['draeven-s1', 'hero=draeven&enemy=alpha_wolf&bg=twilight-1', 'skill', 1, 3.6, 'เดรเวน · S1', [300, 560, 900, 1600, 2380, 2560], [-10, 20]],
  ['garrick-s1', 'hero=garrick&enemy=alpha_wolf&bg=misty-1', 'skill', 1, 2.6, 'การ์ริก · S1', [430, 510, 640, 900, 1250, 1900], [-10, 0]],
  ['garrick-ult', 'hero=garrick&enemy=alpha_wolf&bg=forest-1', 'ult', 1, 2.7, 'การ์ริก · อัลติ', [420, 620, 810, 900, 1300, 1700], [-88, 0]],
  ['yuezheng-ult', 'hero=yuezheng&enemy=alpha_wolf&bg=twilight-1', 'ult', 1, 3.1, 'เยว่เจิ้ง · อัลติ', [700, 1150, 1400, 1470, 1650, 2150], [-60, -20]],
  ['lucien-s2', 'hero=lucien&bg=forest-1', 'skill2', 3, 2.2, 'ลูเซียน · S2', [300, 460, 600, 800, 1150, 1500], [30, 10]],
  ['lucien-ult', 'hero=lucien&bg=misty-1', 'ult', 3, 3.9, 'ลูเซียน · อัลติ', [800, 1400, 2200, 2330, 2650, 2950], [-50, -10]],
], round8: [ // SET=round8: the skills redrawn in the eighth round
  ['tangxun-ult', 'hero=tangxun&enemy=alpha_wolf&bg=misty-1', 'ult', 3, 4.0, 'ถังซวิ่น · อัลติ', [900, 1550, 1900, 2500, 2850, 3150], [10, -10]],
  ['kael-ult', 'hero=kael&enemy=alpha_wolf&bg=forest-1', 'ult', 2, 2.6, 'เคล · อัลติ', [450, 780, 900, 1430, 1550, 1700], [10, 0]],
  ['yuezheng-s1', 'hero=yuezheng&enemy=alpha_wolf&bg=forest-1', 'skill', 1, 2.2, 'เยว่เจิ้ง · S1', [200, 280, 350, 480, 700, 1100], [-10, 0]],
  ['linxue-s1', 'hero=linxue&bg=forest-1', 'skill', 3, 1.7, 'หลินเสวี่ย · S1', [250, 420, 480, 580, 700, 900], [30, 10]],
  ['mirelle-ult', 'hero=mirelle&enemy=alpha_wolf&bg=misty-1', 'ult', 3, 9.0, 'มิเรลล์ · อัลติ', [500, 1100, 1350, 1700, 2100, 7350], [50, 0]],
  ['han-ult', 'hero=han&enemy=alpha_wolf&bg=forest-1', 'ult', 2, 4.0, 'ฮั่น · อัลติ', [500, 750, 900, 1100, 1500, 2700], [-10, -10]],
  ['fei-ult', 'hero=fei&enemy=alpha_wolf&bg=misty-1', 'ult', 3, 2.9, 'เฟย · อัลติ', [600, 1200, 1500, 1640, 1740, 1900], [-60, 0]],
  ['aren-ult', 'hero=aren&enemy=alpha_wolf&bg=forest-1', 'ult', 2, 4.6, 'อาเรน · อัลติ', [500, 800, 1050, 1500, 2300, 3300], [10, -10]],
], round9: [ // SET=round9: the last five Ultimates
  ['linxue-ult', 'hero=linxue&bg=forest-1', 'ult', 3, 3.3, 'หลินเสวี่ย · อัลติ', [500, 900, 1250, 1600, 1950, 2400], [-18, 0, 1.1]],
  ['mordrienne-ult', 'hero=mordrienne&enemy=alpha_wolf&bg=twilight-1', 'ult', 3, 9.6, 'มอร์เดรียนน์ · อัลติ', [700, 1700, 2380, 2580, 3400, 8500], [40, -4, 1.08]],
  ['bailong-ult', 'hero=bailong&enemy=alpha_wolf&bg=misty-1', 'ult', 1, 4.2, 'ไป๋หลง · อัลติ', [600, 1180, 1850, 2600, 2900, 3150], [-14, -24, 1.15]],
  ['bailong-s1', 'hero=bailong&enemy=alpha_wolf&bg=misty-1', 'skill', 1, 1.8, 'ไป๋หลง · S1', [560, 640, 720, 800, 900, 1050], [40, 40]],
  ['vaelric-ult', 'hero=vaelric&enemy=alpha_wolf&bg=twilight-1', 'ult', 3, 5.6, 'เวลริค · อัลติ', [1200, 2300, 3300, 3990, 4200, 4700], [28, -10, 1.53]],
  ['elira-ult', 'hero=elira&bg=forest-1', 'ult', 3, 8.2, 'เอลิรา · อัลติ', [300, 700, 1000, 1500, 4000, 6900], [94, 4, 1.06]],
  ['basic-han', 'hero=han&enemy=alpha_wolf&bg=forest-1', 'attack', 1, 1.2, 'ฮั่น · โจมตีปกติ', [260, 330, 380, 450, 540, 650], [-30, 40, .62]],
  ['basic-mirelle', 'hero=mirelle&enemy=alpha_wolf&bg=misty-1', 'attack', 3, 1.3, 'มิเรลล์ · โจมตีปกติ', [240, 360, 460, 580, 660, 760], [50, 40, .84]],
  ['basic-sylvara', 'hero=sylvara&enemy=alpha_wolf&bg=forest-1', 'attack', 3, 1.3, 'ซิลวารา · โจมตีปกติ', [340, 400, 480, 580, 660, 760], [50, 40, .84]],
], basics: [ // SET=basics: the basic attacks of the other eighteen heroes
  ['basic-bailong', 'hero=bailong&enemy=alpha_wolf&bg=forest-1', 'attack', 1, 1.2, 'ไป๋หลง · โจมตีปกติ', [190, 240, 275, 320, 380, 460], [-66, 8, .54]],
  ['basic-yuezheng', 'hero=yuezheng&enemy=alpha_wolf&bg=misty-1', 'attack', 1, 1.2, 'เยว่เจิ้ง · โจมตีปกติ', [154, 204, 239, 284, 344, 424], [-66, 8, .54]],
  ['basic-moye', 'hero=moye&enemy=alpha_wolf&bg=twilight-1', 'attack', 1, 1.2, 'โม่เย่ · โจมตีปกติ', [190, 240, 275, 320, 380, 460], [-66, 8, .54]],
  ['basic-garrick', 'hero=garrick&enemy=alpha_wolf&bg=forest-1', 'attack', 1, 1.2, 'การ์ริก · โจมตีปกติ', [290, 340, 375, 420, 480, 560], [-66, 8, .54]],
  ['basic-kael', 'hero=kael&enemy=alpha_wolf&bg=misty-1', 'attack', 1, 1.2, 'เคล · โจมตีปกติ', [190, 240, 275, 320, 380, 460], [-66, 8, .54]],
  ['basic-vaelric', 'hero=vaelric&enemy=alpha_wolf&bg=twilight-1', 'attack', 1, 1.2, 'เวลริค · โจมตีปกติ', [230, 280, 315, 360, 420, 500], [-66, 8, .54]],
  ['basic-draeven', 'hero=draeven&enemy=alpha_wolf&bg=forest-1', 'attack', 1, 1.2, 'เดรเวน · โจมตีปกติ', [290, 340, 375, 420, 480, 560], [-66, 8, .54]],
  ['basic-aren', 'hero=aren&enemy=alpha_wolf&bg=misty-1', 'attack', 1, 1.2, 'อาเรน · โจมตีปกติ', [190, 240, 275, 320, 380, 460], [-66, 8, .54]],
  ['basic-raven', 'hero=raven&enemy=alpha_wolf&bg=twilight-1', 'attack', 1, 1.2, 'เรเวน · โจมตีปกติ', [310, 360, 395, 440, 500, 580], [-66, 8, .54]],
  ['basic-sylas', 'hero=sylas&enemy=alpha_wolf&bg=forest-1', 'attack', 3, 1.3, 'ไซลัส · โจมตีปกติ', [185, 265, 355, 495, 545, 645], [-14, 14, .80]],
  ['basic-mordrienne', 'hero=mordrienne&enemy=alpha_wolf&bg=misty-1', 'attack', 3, 1.3, 'มอร์เดรียนน์ · โจมตีปกติ', [220, 300, 390, 530, 580, 680], [-14, 14, .80]],
  ['basic-lucien', 'hero=lucien&enemy=alpha_wolf&bg=twilight-1', 'attack', 3, 1.3, 'ลูเซียน · โจมตีปกติ', [260, 340, 430, 570, 620, 720], [-14, 14, .80]],
  ['basic-elira', 'hero=elira&enemy=alpha_wolf&bg=forest-1', 'attack', 3, 1.3, 'เอลิรา · โจมตีปกติ', [280, 360, 450, 590, 640, 740], [-14, 14, .80]],
  ['basic-tangxun', 'hero=tangxun&enemy=alpha_wolf&bg=misty-1', 'attack', 3, 1.3, 'ถังซวิ่น · โจมตีปกติ', [162, 242, 332, 472, 522, 622], [-14, 14, .80]],
  ['basic-linxue', 'hero=linxue&enemy=alpha_wolf&bg=twilight-1', 'attack', 3, 1.3, 'หลินเสวี่ย · โจมตีปกติ', [192, 272, 362, 502, 552, 652], [-14, 14, .80]],
  ['basic-lysa', 'hero=lysa&enemy=alpha_wolf&bg=forest-1', 'attack', 3, 1.3, 'ไลซา · โจมตีปกติ', [260, 340, 430, 570, 620, 720], [-14, 14, .80]],
  ['basic-fei', 'hero=fei&enemy=alpha_wolf&bg=misty-1', 'attack', 3, 1.3, 'เฟย · โจมตีปกติ', [300, 380, 470, 610, 660, 760], [-14, 14, .80]],
  ['basic-nyra', 'hero=nyra&enemy=alpha_wolf&bg=twilight-1', 'attack', 3, 1.3, 'ไนรา · โจมตีปกติ', [260, 340, 430, 570, 620, 720], [-14, 14, .80]],
], boss: [ // SET=boss: two skills of each of the four tower bosses (m<i> = the i-th skill of the monster); crop: [dx, dy, how much wider]
  ['goblin-king-quake', 'monster=goblin_king&bg=forest-1', 'm1', 2, 3.6, 'ราชาก็อบลิน · ค้อนทลายปฐพี', [500, 1200, 1400, 1500, 1750, 2300], [-10, 12, 1.0]],
  ['goblin-king-rally', 'monster=goblin_king&bg=misty-1', 'm0', 3, 4.0, 'ราชาก็อบลิน · บัญชาราชาหนาม', [600, 1200, 1900, 2080, 2350, 2600], [2, -4, 1.06]],
  ['elder-treant-slam', 'monster=elder_treant&bg=misty-1', 'm3', 2, 3.8, 'ทรีแอนต์ผู้เฒ่า · รากกระแทกหนัก', [700, 1400, 1560, 1700, 2000, 2700], [-10, 12, 1.02]],
  ['elder-treant-roots', 'monster=elder_treant&bg=forest-1', 'm2', 3, 8.2, 'ทรีแอนต์ผู้เฒ่า · รากพันธนาการ', [900, 1800, 2100, 2300, 2700, 4500], [-38, 6, 1.12]],
  ['hollow-maw-bellow', 'monster=hollow_maw&bg=heart-1', 'm0', 3, 4.4, 'อสูรหมีเขี้ยวโลหิต · คำรามแพร่เชื้อ', [900, 2000, 2280, 2550, 2850, 3200], [-22, 4, 1.24]],
  ['hollow-maw-rend', 'monster=hollow_maw&bg=heart-1', 'm1', 2, 3.2, 'อสูรหมีเขี้ยวโลหิต · กรงเล็บฉีกกระชาก', [1000, 1300, 1370, 1450, 1700, 2100], [-14, 6, 1.0]],
  ['oblivion-pulse', 'monster=forest_oblivion&bg=heart-1', 'm0', 4, 6.0, 'ป่าสูญสิ้น · คลื่นสูญสลาย', [1000, 2600, 3900, 4080, 4200, 4500], [-46, -4, 1.36]],
  ['oblivion-eruption', 'monster=forest_oblivion&bg=heart-1', 'm1', 3, 4.0, 'ป่าสูญสิ้น · รากวิปลาสปะทุ', [900, 1900, 2060, 2150, 2450, 2900], [-40, -14, 1.18]],
], boss2: [ // SET=boss2: the eleven boss skills round 10 left
  ['alpha-howl', 'monster=alpha_wolf&bg=forest-1', 'm0', 2, 4.2, 'จ่าฝูงหมาป่า · เสียงหอนจ่าฝูง', [600, 1300, 1950, 2150, 2500, 3300], [-40, -30, 1.0]],
  ['alpha-claw', 'monster=alpha_wolf&bg=twilight-1', 'm1', 1, 2.2, 'จ่าฝูงหมาป่า · ตะปบพุ่ง', [500, 780, 860, 940, 1050, 1250], [0, 20, .8]],
  ['treant-call', 'monster=elder_treant&bg=misty-1', 'm0', 4, 5.4, 'ทรีแอนต์ผู้เฒ่า · เสียงเรียกแห่งพงไพร', [900, 2000, 2900, 3150, 3700, 4200], [-62, -10, 1.12]],
  ['treant-guard', 'monster=elder_treant&bg=misty-1', 'm1', 3, 4.6, 'ทรีแอนต์ผู้เฒ่า · เกราะเปลือกไม้', [500, 950, 1150, 1350, 2200, 3400], [-30, -14, 1.04]],
  ['sicklehorn-snare', 'monster=sicklehorn&bg=heart-1', 'm0', 3, 5.6, 'กวางเขาเคียว · บ่วงรากจันทรา', [900, 1700, 1950, 2150, 3000, 4450], [-62, 0, 1.04]],
  ['sicklehorn-gore', 'monster=sicklehorn&bg=heart-1', 'm1', 2, 3.0, 'กวางเขาเคียว · เขาจันทร์เสี้ยว', [500, 950, 1060, 1150, 1350, 1700], [-10, 6, 1.0]],
  ['oblivion-crush', 'monster=forest_oblivion&bg=heart-1', 'm3', 2, 3.6, 'ป่าสูญสิ้น · รากสูญสิ้นบดขยี้', [800, 1350, 1460, 1570, 1900, 2400], [-20, -4, 1.1]],
  ['oblivion-mist', 'monster=forest_oblivion&bg=heart-1', 'm2', 4, 6.4, 'ป่าสูญสิ้น · หมอกมืดถล่ม', [700, 1450, 1900, 2500, 3800, 5500], [-96, -4, 1.36]],
  ['sentinel-slam', 'monster=grand_training_sentinel&bg=training-ground', 'm0', 2, 3.2, 'หุ่นฝึกผู้พิทักษ์ · ทุบลานฝึก', [600, 1150, 1290, 1400, 1700, 2000], [-34, 0, 1.32]],
  ['sentinel-pulse', 'monster=grand_training_sentinel&bg=training-ground', 'm1', 3, 3.0, 'หุ่นฝึกผู้พิทักษ์ · คลื่นทดสอบ', [400, 800, 980, 1080, 1250, 1500], [-20, -10, 1.4]],
  ['furnace-breath', 'monster=ancient_forge_guardian&bg=equipment-hunt', 'm0', 3, 4.2, 'ผู้พิทักษ์เตาหลอม · ลมหายใจเตาหลอม', [500, 780, 900, 1050, 1350, 2200], [-74, 0, 1.4]],
], boss3: [ // SET=boss3: the nine skills of the three ascension guardians
  ['aegis-guard', 'monster=aegis_sentinel&bg=ascension-aegis', 'm0', 3, 5.0, 'ผู้พิทักษ์ตราปฐม · ตั้งโล่พิทักษ์', [600, 1500, 2400, 2650, 3000, 4200], [-40, -28, 1.25]],
  ['aegis-judgement', 'monster=aegis_sentinel&bg=ascension-aegis', 'm1', 3, 3.6, 'ผู้พิทักษ์ตราปฐม · คำพิพากษาแห่งประตู', [600, 1300, 1780, 1880, 2050, 2400], [-132, -44, 1.4]],
  ['aegis-lance', 'monster=aegis_sentinel&bg=ascension-aegis', 'm2', 4, 6.8, 'ผู้พิทักษ์ตราปฐม · ทวนแสงทะลวงแนว', [900, 2000, 2900, 3150, 3900, 5000], [-104, -34, 1.5]],
  ['jade-stomp', 'monster=jadecrest_guardian&bg=ascension-jadecrest', 'm0', 3, 3.0, 'พยัคฆ์พิทักษ์หยก · อุ้งเท้าสะเทือนปฐพี', [500, 1000, 1320, 1420, 1650, 2000], [-130, -10, 1.3]],
  ['jade-pounce', 'monster=jadecrest_guardian&bg=ascension-jadecrest', 'm1', 4, 3.8, 'พยัคฆ์พิทักษ์หยก · กระโดดตะปบหยก', [700, 1350, 1600, 1840, 2000, 2400], [-20, -36, 1.55]],
  ['jade-roar', 'monster=jadecrest_guardian&bg=ascension-jadecrest', 'm2', 4, 8.4, 'พยัคฆ์พิทักษ์หยก · คำรามพิทักษ์หยก', [500, 1300, 1580, 1720, 2100, 4200], [-90, -56, 1.6]],
  ['solar-seals', 'monster=solar_oculus&bg=ascension-solar', 'm0', 4, 4.4, 'ดวงเนตรสุริยคราส · ตราประทับแสง', [700, 1700, 2600, 2760, 2950, 3400], [-60, -10, 1.4]],
  ['solar-sweep', 'monster=solar_oculus&bg=ascension-solar', 'm1', 4, 6.4, 'ดวงเนตรสุริยคราส · กวาดวงแหวน', [800, 1700, 2150, 2400, 3100, 4050], [-80, -38, 1.5]],
  ['solar-eclipse', 'monster=solar_oculus&bg=ascension-solar', 'm2', 4, 6.6, 'ดวงเนตรสุริยคราส · สุริยคราสพิพากษา', [900, 2000, 2900, 3150, 3950, 4900], [-30, -36, 1.6]],
], mon: [ // SET=mon: the rage of two tower bosses and the skills of seven monsters ('phase:<status>' holds a phase status for the length of the clip)
  ['king-fury', 'monster=goblin_king&bg=misty-1', 'phase:thorn_fury', 3, 4.4, 'ราชาก็อบลิน · พิโรธราชาหนาม', [150, 400, 800, 1300, 2200, 3200], [-30, -34, 1.2]],
  ['maw-fever', 'monster=hollow_maw&bg=heart-1', 'phase:scarlet_fever', 3, 4.4, 'อสูรหมีเขี้ยวโลหิต · ไข้โลหิต', [150, 450, 850, 1300, 2200, 3200], [-30, -40, 1.25]],
  ['briar-ward', 'monster=briar_guard&bg=misty-1', 'm0', 2, 4.6, 'องครักษ์พุ่มหนาม · โล่พุ่มหนาม', [400, 700, 900, 1700, 2700, 3700], [-20, 0, .95]],
  ['seer-burst', 'monster=spore_seer&bg=misty-1', 'm0', 4, 5.0, 'จอมเวทเห็ด · ละอองเห็ดเรืองแสง', [600, 1200, 1600, 1800, 2200, 3300], [-96, -14, 1.25]],
  ['seer-shot', 'monster=spore_seer&bg=misty-1', 'attack', 4, 2.0, 'จอมเวทเห็ด · โจมตีปกติ', [200, 400, 500, 600, 750, 900], [-96, -10, 1.2]],
  ['beetle-bite', 'monster=blister_beetle&bg=heart-1', 'm0', 1, 4.6, 'ด้วงพุพอง · เขี้ยวสปอร์', [450, 720, 830, 1000, 1400, 2600], [-40, -4, 1]],
  ['wraith-shift', 'monster=mist_wraith&bg=heart-1', 'm0', 4, 3.6, 'วิญญาณหมอก · ร่างหมอกเคลื่อน + ฟันวิญญาณ', [300, 700, 950, 1300, 1700, 1900], [-110, -14, 1.35]],
  ['shaman-hex', 'monster=dark_shaman&bg=heart-1', 'm0', 4, 6.4, 'หมอผีมืด · สาปอ่อนแรง', [500, 1100, 1700, 1950, 2400, 4000], [-90, -34, 1.35]],
  ['shaman-chant', 'monster=dark_shaman&bg=heart-1', 'm1', 4, 5.4, 'หมอผีมืด · บทสวดมืด', [500, 1200, 1900, 2060, 2300, 3600], [-60, -34, 1.4]],
  ['witch-fog', 'monster=mist_witch&bg=heart-1', 'm0', 4, 6.0, 'แม่มดหมอก · หมอกดำ', [500, 1200, 1700, 2100, 3000, 4000], [-100, -30, 1.4]],
  ['witch-veil', 'monster=mist_witch&bg=heart-1', 'm1', 4, 6.4, 'แม่มดหมอก · คำสาปม่านหมอก', [600, 1500, 2100, 2350, 3000, 4500], [-96, -40, 1.4]],
  ['examiner-chant', 'monster=spirit_examiner&bg=training-ground', 'm0', 4, 5.6, 'วิญญาณผู้คุมสอบ · บทสวดฝึกฝน', [500, 1200, 1900, 2060, 2300, 3600], [-60, -40, 1.45]],
], relic: [ // SET=relic: the twelve artifact procs, played by themselves ('relic:<kind>:<on the target?>'); both versions are in the game, one server is enough
  ['relic-dragon-pearl', 'hero=fei&enemy=alpha_wolf&bg=misty-1', 'relic:dragon_pearl:1', 2, 1.5, 'ไข่มุกมังกรเพลิง', [80, 140, 190, 260, 360, 480], [-2, -18, .74]],
  ['relic-thunder-eye', 'hero=kael&enemy=alpha_wolf&bg=twilight-1', 'relic:thunder_eye:1', 2, 1.5, 'ดวงตาเทพอัสนี', [20, 60, 130, 250, 380, 520], [-2, -18, .74]],
  ['relic-night-fang', 'hero=vaelric&enemy=forest_slime&bg=forest-1', 'relic:night_fang:1', 2, 1.5, 'เขี้ยวรัตติกาล', [20, 50, 90, 170, 260, 380], [-2, -18, .74]],
  ['relic-crimson-thorn', 'hero=garrick&enemy=alpha_wolf&bg=misty-1', 'relic:crimson_thorn:1', 2, 1.5, 'กุหลาบหนามโลหิต', [20, 70, 150, 260, 400, 560], [-2, -18, .74]],
  ['relic-eternal-aegis', 'hero=garrick&enemy=dummy&bg=forest-1', 'relic:eternal_aegis:0', 4, 1.5, 'โล่พิทักษ์นิรันดร์', [60, 120, 220, 400, 640, 820], [-112, -18, .74]],
  ['relic-jade-heart', 'hero=yuezheng&enemy=dummy&bg=misty-1', 'relic:jade_heart:0', 4, 1.5, 'หัวใจขุนเขาหยก', [100, 250, 320, 480, 620, 820], [-112, -18, .74]],
  ['relic-jade-lotus', 'hero=linxue&enemy=dummy&bg=twilight-1', 'relic:jade_lotus:0', 4, 1.5, 'บัวทิพย์คืนชีพ', [100, 250, 420, 540, 640, 850], [-112, -18, .74]],
  ['relic-dawn-bell', 'hero=elira&enemy=dummy&bg=misty-1', 'relic:dawn_bell:0', 4, 1.5, 'ระฆังรุ่งอรุณ', [80, 150, 280, 460, 620, 800], [-112, -18, .74]],
  ['relic-soul-lantern', 'hero=aren&enemy=dummy&bg=heart-1', 'relic:soul_lantern:0', 4, 1.5, 'โคมชำระวิญญาณ', [80, 220, 360, 470, 600, 760], [-112, -18, .74]],
  ['relic-fate-hourglass', 'hero=mordrienne&enemy=dummy&bg=twilight-1', 'relic:fate_hourglass:0', 4, 1.5, 'นาฬิกาทรายแห่งชะตา', [80, 220, 400, 560, 680, 800], [-112, -18, .74]],
  ['relic-star-core', 'hero=sylas&enemy=dummy&bg=heart-1', 'relic:star_core:0', 4, 1.5, 'แก่นดาวสลาย', [80, 180, 250, 330, 440, 600], [-112, -18, .74]],
  ['relic-moon-chalice', 'hero=draeven&enemy=dummy&bg=misty-1', 'relic:moon_chalice:0', 4, 1.5, 'จอกจันทราโลหิต', [80, 220, 360, 490, 640, 800], [-112, -18, .74]],
] };
// the lab's dummies never hit back: the burst of a paid Blood Debt is started by hand at this time (ms)
const BURST = { 'draeven-s1': [2300, /^dr7?-s1-(loop|debt)/, [['dr7-s1-reprisal-back', 'dr7-s1-reprisal-front'], ['dr-s1-eruption']]] };
// the ally of the lab stands in the lane above, in front of what rises there: one cell behind the hero instead
const ASIDE = ['garrick-ult', 'yuezheng-ult'];
SETS.all = Object.values(SETS).flat();
const CASES = SETS[process.env.SET || 'hd'];
const FONT = process.env.VFX_FONT || '/usr/share/fonts/opentype/tlwg/Loma-Bold.otf';
const run = a => new Promise((ok, no) => spawn('ffmpeg', ['-v', 'error', '-y', ...a], { stdio: 'inherit' }).on('exit', c => c ? no(new Error('ffmpeg')) : ok()));
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const shoot = async (base, [name, query, kind, distance, secs, , stills, off = [0, 0]], old = false) => {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1.75 });
    const page = await ctx.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.clock.install();                   // from the start: swapping clocks later sends the board's motion filter backwards
    await page.goto(`${base}/welcome`);  // the root is the title screen
    await page.waitForURL('**/welcome');
    await page.locator('#isle-name').fill('VfxReview');
    await page.waitForTimeout(400);
    await page.locator('button[type=submit]').click();
    await page.waitForURL('**/home');
    await page.goto(`${base}/sprite-lab?render=${render}&combat=1&distance=${distance}&${query}`);
    await page.locator('app-sprite-lab').waitFor();
    await page.waitForTimeout(1500);
    const play = () => page.evaluate(a => { const c = ng.getComponent(document.querySelector('app-sprite-lab')); c.speed.set(1); c.loop.set(false);
      const m = c.actions?.().find?.(x => x.id === a || x.skill === a); c.play(m?.id ?? a); }, action);
    let action = kind;
    if (name === 'forge') action = await page.evaluate(k => { const c = ng.getComponent(document.querySelector('app-sprite-lab')); const b = [...document.querySelectorAll('app-sprite-lab button')].findIndex(x => /DETONATION/i.test(x.textContent)); return window.__core = b < 0 ? k : b; }, kind);
    // a phase has no button in the lab: hold its status on the monster, stepped with the page clock
    const phase = String(kind).startsWith('phase:') ? kind.slice(6) : null;
    let held = 0;
    const hold = dt => page.evaluate(([status, t]) => { const c = ng.getComponent(document.querySelector('app-sprite-lab')), me = c.units()[0];
      c.statusVisuals.sync([{ target: me.id, source: me.id, status, sprite: me.sprite, at: { r: me.r, c: me.c } }], t); }, [phase, held += dt]);
    const relic = String(kind).startsWith('relic:') ? kind.split(':') : null;
    const proc = () => page.evaluate(([, k, foe, old]) => { const c = ng.getComponent(document.querySelector('app-sprite-lab')), at = c.units()[+foe], id = k.replace('_', '-');
      const add = name => c.monsterEffect(name, at, undefined, undefined, { flip: false, follow: k === 'dragon_pearl' ? undefined : at.id });
      if (old) add(`relic-${id}`); else { add(`rl16-${id}-back`); add(`rl16-${id}`); } }, [...relic, old]);
    const start = () => relic ? proc() : phase ? hold(0) : name === 'forge' && typeof action === 'number' ? page.evaluate(i => { const c = ng.getComponent(document.querySelector('app-sprite-lab')); c.speed.set(1); c.loop.set(false); document.querySelectorAll('app-sprite-lab button')[i].click(); }, action) : play();
    await start();
    await page.waitForTimeout(phase || relic ? 2500 : ['lysa-ult', 'elder-treant-roots', 'oblivion-mist', 'treant-guard'].includes(name) ? 11500 : 4200);
    const monster = query.startsWith('monster=') && name !== 'forge';
    if (monster) await page.evaluate(() => ng.getComponent(document.querySelector('app-sprite-lab')).reset());
    else if (name !== 'forge') // a knockback in the warm-up leaves the target a cell further: back to the starting cells
      await page.evaluate(d => { const c = ng.getComponent(document.querySelector('app-sprite-lab')); c.reset(); const [me, a] = c.units(); c.place(a.id, { r: me.r, c: me.c + d }); }, distance);
    if (ASIDE.includes(name))
      await page.evaluate(() => { const c = ng.getComponent(document.querySelector('app-sprite-lab')), me = c.units()[0], at = c.reviewPositions, set = at.set.bind(at); at.set = v => set(v[199] ? { ...v, 199: { ...v[199], r: me.r, c: me.c - 1 } } : v); });
    await page.clock.pauseAt(await page.evaluate(() => Date.now() + 3000));
    // Pixi plays the last layers of the warm-up to their end on its own clock: give it that time before the first frame
    for (let i = 0; i < 60; i++) await page.clock.runFor(100);
    const box = await page.locator('.stage').boundingBox();
    const wide = off[2] ?? 1, clip = { x: box.x + 395 + off[0] - 180 * wide, y: box.y + 300 + off[1] - 130 * wide, width: 360 * wide, height: 260 * wide };
    const dir = fs.mkdtempSync('/tmp/vfx-hd-');
    const burst = () => page.evaluate(([name, gone, sets]) => { const c = ng.getComponent(document.querySelector('app-sprite-lab')), me = c.units()[0], re = new RegExp(gone);
      const own = JSON.stringify(c.fx()).includes('dr7-') ? sets[0] : sets[1];
      const add = own.map((n, i) => ({ id: 9e6 + i, r: me.r, c: me.c, name: n, angle: 0, offset: [0, 27.25], under: n === 'dr-s1-eruption' ? false : i === 0, follow: me.id }));
      c.fx.update(l => [...l.filter(f => !re.test(f.name)), ...add]); }, [name, BURST[name][1].source, BURST[name][2]]);
    const shot = i => page.screenshot({ path: `${dir}/${String(i).padStart(3, '0')}.jpg`, type: 'jpeg', quality: 92, clip });
    if (mode === 'stills') {
      await page.clock.runFor(200);
      await start();
      let t = 0;
      for (const [i, at] of stills.entries()) { while (t < at) { const d = Math.min(33, at - t); await page.clock.runFor(d); if (phase) await hold(d / 1000); if (BURST[name] && t < BURST[name][0] && t + d >= BURST[name][0]) await burst(); t += d; } await shot(i); }
    } else for (let i = 0; i < Math.round(secs * 30); i++) {
      if (i === 6) await start();
      await page.clock.runFor(i % 3 ? 33 : 34);
      if (phase && i >= 6) await hold(1 / 30);
      if (BURST[name] && i === 6 + Math.round(BURST[name][0] * .03)) await burst();
      await shot(i);
    }
    await ctx.close();
    if (errors.length) console.log(name, 'ERRORS', errors);
    return dir;
  };
  const one = async c => {
    if (mode === 'stills') {
      const d = await shoot(args[0], c);
      await run(['-i', `${d}/%03d.jpg`, '-vf', `scale=630:-1,tile=${Math.ceil(c[6].length / 2)}x2`, '-frames:v', '1', `${out}/${c[0]}-${render}.jpg`]);
      fs.rmSync(d, { recursive: true });
    } else {
      const [a, b] = await Promise.all([shoot(args[0], c, true), shoot(args[1], c)]);
      const label = (t, color) => `drawtext=fontfile=${FONT}:text='${t}':x=14:y=12:fontsize=22:fontcolor=${color}`;
      const pad = 'scale=630:454:flags=lanczos,pad=634:500:2:46:color=0x0f0c0e';
      await run(['-framerate', '30', '-i', `${a}/%03d.jpg`, '-framerate', '30', '-i', `${b}/%03d.jpg`, '-filter_complex',
        `[0:v]${pad},${label(c[5] + '   |   เดิม', '0xbeb6b0')}[x];[1:v]${pad},${label(process.env.LABEL || 'ใหม่', '0xffd68c')}[y];[x][y]hstack`,
        '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', `${out}/${c[0]}.mp4`]);
      for (const d of [a, b]) fs.rmSync(d, { recursive: true });
    }
    console.log(c[0]);
  };
  const todo = CASES.filter(c => !process.env.ONLY || process.env.ONLY.split(',').includes(c[0]));
  const lanes = mode === 'stills' ? 4 : 2;
  await Promise.all([...Array(lanes).keys()].map(async k => { for (let i = k; i < todo.length; i += lanes) await one(todo[i]).catch(e => console.log(todo[i][0], 'FAILED', String(e).slice(0, 400))); }));
  await browser.close();
})();

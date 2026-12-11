/** Approved style-3 cut-ins. Presentation only: never controls skill timing or damage. */
export interface UltimateCutinArt {
  file: string;
  accent: string;
  /** Native artwork ratio; text slots are measured against each isolated plate. */
  ratio: string;
  left: string;
  top: string;
  width: string;
  titleSize: string;
  nameLeft: string;
  nameTop: string;
  nameWidth: string;
  nameHeight: string;
  nameSize: string;
  /** Whether the source plate already contains the small gold name badge. */
  embeddedNameFrame: boolean;
  addTitleStars?: boolean;
  bakedText?: boolean;
  stageWidth?: string;
  vfx?: 'water';
  layers?: readonly string[];
}

const plate = (id: string, accent: string): UltimateCutinArt => ({
  file: `ui/cutins/${id}.webp`, accent, ratio: '2.25', left: '47%', top: '48%', width: '34%',
  titleSize: '3.5cqw', nameLeft: '53%', nameTop: '70%', nameWidth: '23%', nameHeight: '8.5%',
  nameSize: '2.1cqw', embeddedNameFrame: false,
});
/** Same approved Bai Long layout/animation, with hero-specific generated art and aura. */
const lockedPlate = (id: string, accent: string, w: number, h: number, group = 'locked-five'): UltimateCutinArt => ({
  ...plate(id, accent), file: `ui/cutins/${group}/${id}.webp`, ratio: `${w} / ${h}`,
  bakedText: true, embeddedNameFrame: true, stageWidth: '76vw', vfx: 'water',
  layers: [`ui/cutins/${group}/${id}-wake.webp`, `ui/cutins/${group}/${id}-spray.webp`],
});
export const ULTIMATE_CUTINS: Readonly<Record<string, UltimateCutinArt>> = {
  bailong: { ...plate('bailong', '#8edfff'), file: 'ui/cutins/bailong-aura-italic.webp', ratio: '1899 / 828',
    bakedText: true, stageWidth: '76vw', vfx: 'water',
    layers: ['ui/cutins/bailong-water-wake.webp', 'ui/cutins/bailong-water-spray.webp'],
    left: '47%', top: '48.5%', width: '28%', titleSize: '4.3cqw',
    nameLeft: '49.2%', nameTop: '63.2%', nameWidth: '23.8%', nameHeight: '8.4%', embeddedNameFrame: true },
  // Aren (user 2026-12-05, aren-cutin.zip): baked title + name badge, same layout as Bai Long, no extra aura layers
  aren: { ...plate('aren', '#ffd27a'), file: 'ui/cutins/aren-cutin.webp', ratio: '1899 / 828',
    bakedText: true, stageWidth: '76vw', embeddedNameFrame: true },
  // Lysa (user 2026-12-06, iloveimg-compressed_25.zip): baked title + name badge, same layout as Aren
  lysa: { ...plate('lysa', '#9ff0c4'), file: 'ui/cutins/lysa-cutin.webp', ratio: '1899 / 828',
    bakedText: true, stageWidth: '76vw', embeddedNameFrame: true },
  fei: { ...plate('fei', '#b8f0a0'), file: 'ui/cutins/fei-cutin.webp', ratio: '1899 / 828',
    bakedText: true, stageWidth: '76vw', embeddedNameFrame: true },
  han: { ...plate('han', '#ffc65a'), file: 'ui/cutins/han-cutin.webp', ratio: '1899 / 828',
    bakedText: true, stageWidth: '76vw', embeddedNameFrame: true },
  raven: { ...plate('raven', '#ff4a4a'), file: 'ui/cutins/raven-cutin.webp', ratio: '1899 / 828',
    bakedText: true, stageWidth: '76vw', embeddedNameFrame: true },
  nyra: { ...plate('nyra', '#c48af5'), file: 'ui/cutins/nyra-cutin.webp', ratio: '1899 / 828',
    bakedText: true, stageWidth: '76vw', embeddedNameFrame: true },
  // Tang Xun rework (user 2026-12-09, iloveimg-compressed_33.zip): baked title + name badge, Nyra layout
  tangxun: { ...plate('tangxun', '#78e5ae'), file: 'ui/cutins/tangxun-cutin.webp', ratio: '1899 / 828',
    bakedText: true, stageWidth: '76vw', embeddedNameFrame: true },
  // Lin Xue rework (user 2026-12-10, iloveimg-compressed_35.zip): baked title + name badge, Nyra layout
  linxue: { ...plate('linxue', '#ffb5cf'), file: 'ui/cutins/linxue-cutin.webp', ratio: '1899 / 828',
    bakedText: true, stageWidth: '76vw', embeddedNameFrame: true },
  // Elira rework (user 2026-12-11, iloveimg-compressed-2.zip): baked title + name badge, Nyra layout
  elira: { ...plate('elira', '#ffe0a1'), file: 'ui/cutins/elira-cutin.webp', ratio: '1899 / 828',
    bakedText: true, stageWidth: '76vw', embeddedNameFrame: true },
  yuezheng: lockedPlate('yuezheng', '#ffbd55', 1899, 828),
  moye: lockedPlate('moye', '#ff5267', 1899, 828),
  garrick: lockedPlate('garrick', '#e7c37a', 1899, 828, 'locked-next-five'),
  kael: lockedPlate('kael', '#ff9145', 1899, 828, 'locked-next-five'),
  mirelle: lockedPlate('mirelle', '#a9e8ff', 1899, 828, 'locked-next-five'),
  sylvara: lockedPlate('sylvara', '#9be66a', 1899, 828, 'locked-next-five'),
  vaelric: lockedPlate('vaelric', '#e5cbdc', 1899, 828, 'locked-final-five'),
  draeven: lockedPlate('draeven', '#e84b60', 1899, 828, 'locked-final-five'),
  mordrienne: lockedPlate('mordrienne', '#98c9aa', 1899, 828, 'locked-final-five'),
  sylas: lockedPlate('sylas', '#69d8d4', 1899, 828, 'locked-final-five'),
  lucien: lockedPlate('lucien', '#eed1a5', 1899, 828, 'locked-final-five'),
};

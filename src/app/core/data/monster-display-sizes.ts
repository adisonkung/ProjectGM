/** Approved Idle heights on a 78 CSS px desktop cell and measured source alpha heights. */
const approved = {
  'enemy-fa-young-treant.png': [100, 88],
  'enemy-fa-elder-treant.png': [180.5, 140],
  'enemy-fa-dark-shaman.png': [70.5, 62],
  'enemy-fa-corrupted-treant.png': [107.5, 100],
  'enemy-fa-mist-witch.png': [101.1, 75],
  'enemy-fa-forest-oblivion.png': [205.8, 170],
  'enemy-spirit-examiner.png': [93.4, 209],
  'enemy-grand-training-sentinel.png': [160.5, 251],
  'enemy-ancient-forge-guardian.png': [155, 141],
  'enemy-aegis-sentinel.png': [335.7, 228],
  'enemy-jadecrest-guardian.png': [283.7, 173],
} as const;

export function approvedMonsterScale(sheet: keyof typeof approved): number {
  const [height, sourceHeight] = approved[sheet];
  return height / (sourceHeight * (78 * 1.65 / 132));
}

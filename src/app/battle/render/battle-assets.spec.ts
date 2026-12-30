import { STAGES } from '../../core/data/stages';
import { spriteUrl } from '../../core/data/sprite-files';
import type { UnitSpec } from '../../core/models/unit';
import { battleSpriteFiles, fightAhead, stageMonsterSprites, teamPictures } from './battle-assets';

describe('pictures of a fight, fetched while its page is still open', () => {
  const team = [{ heroId: 'kael', sprite: 'hero-kael.png', mods: { artifact: { kind: 'thunder_eye', stars: 4 } } }, { heroId: 'linxue', sprite: 'hero-linxue.png' }] as UnitSpec[];
  const stage = STAGES[9];

  it('are the ones the loading screen will ask for, the team before the monsters', () => {
    const ahead = fightAhead(team, stage);
    const needed = battleSpriteFiles([...team.map(u => u.sprite), ...stageMonsterSprites(stage)], ['thunder_eye']).map(f => spriteUrl(f));
    for (const url of [...needed, ...teamPictures(['kael', 'linxue'])]) expect(ahead).withContext(url).toContain(url);
    expect(ahead.findIndex(u => u.includes('hero-linxue'))).toBeLessThan(ahead.findIndex(u => u.includes('enemy-')));
    expect(fightAhead(team).some(u => u.includes('enemy-'))).toBeFalse();
  });

  it('name real files', async () => {
    const missing = await Promise.all(teamPictures(['kael', 'linxue', 'aren']).map(async url => (await fetch(url, { method: 'HEAD' })).ok ? '' : url));
    expect(missing.filter(Boolean)).toEqual([]);
  });
});

import { STAGES } from './stages';
import { waveSong } from './music';
import { SONGS } from './music.generated';
import { wavesOf } from '../models/stage';
import { nightmareStage } from '../rules/tower-modes';

describe('music of the tower', () => {
  const songs = (floor: number, stage = STAGES[floor - 1]) => wavesOf(stage).map((_, w) => waveSong(stage, w));

  it('plays the song of the tower on floors 1–10 and the boss song in the waves of the Goblin King and the Elder Treant', () => {
    for (let floor = 1; floor <= 10; floor++) {
      const boss = floor === 7 || floor === 10, all = songs(floor);
      expect(all).withContext(`floor ${floor}`).toEqual(all.map((_, w) => (boss && w === all.length - 1 ? 'boss' : 'tower')));
      expect(songs(floor, nightmareStage(floor))).withContext(`nightmare ${floor}`).toEqual(all);
    }
  });

  it('has none for the floors above yet, nor past the last wave', () => {
    for (let floor = 11; floor <= STAGES.length; floor++) expect(new Set(songs(floor))).toEqual(new Set([null]));
    expect(waveSong(STAGES[0], 99)).toBeNull();
  });

  it('is quieter in a fight than in the lobby', () => {
    expect(SONGS.tower.gain).toBeLessThan(SONGS.lobby.gain);
    expect(SONGS.boss.gain).toBeLessThan(SONGS.lobby.gain);
  });
});

# Sounds of the tower monsters and bosses, the song of the title page — Claude, 2026-12-28

Branch `wip/claude-tower-monster-sounds`, on top of the unmerged `wip/claude-hero-sounds`. **In the game on this branch**, not merged.

User: "มอนส์เตอกับบอสต้องเพิ่มเสียงป่ะ", "เอาทีละดัน เริ่มจากหอคอยก่อน", and after the drafts "ปรับเสียงตั้งต้นให้เบากว่านี้อีกนิดทั้งหมดเลยนะ และเอาทั้งหมดเข้าเกมเลย". With it: "ฝากเอาเพลงนี้ไปใส่หน้าแรก หน้ารอเข้าเกมให้ด้วย".

Real fights with their sound, as loud as the game plays them at its default volume: [floor 7, Goblin King](floor-7.mp4), [floor 20, Forest Oblivion](floor-20.mp4). Hero health is held up and the boss is worn down evenly for the film, everything else is the game. The sound is rendered by the browser from what the game asked it to play (−25.6 LUFS, a live recording gives −26).

## In the game

- `python3 tools/audio/export.py` (moved from `tools/audio/heroes/`) turns the cues of the heroes and of the tower into `public/fight-sfx/*.webm|mp3` (was `public/hero-sfx`) and `core/data/fight-sounds.generated.ts` (`HERO_SOUNDS`, `MONSTER_SOUNDS`). `BASIC`, `BOSS`, `FALL`, `GAME` in `tools/audio/monsters/tower.py` join a cue to the id of a monster, skill or boss phase.
- **A cast follows the caster, not the clock.** Its sounds are laid out in seconds of the cast. A slowed boss charges longer and so does his sound, the hit still sits on the hit. Interrupted, broken or killed while casting: the charge stops within a tenth of a second and the hit is never heard.
- **A long charge waits with the fight.** While a menu is open or a hero's Ultimate plays it is silent, and goes on from the same place.
- Common monsters stay behind the heroes: at most two of their basic attacks and two falls at once. A boss is always heard.
- A fight loads only the sounds of its own team and of the monsters of that floor.
- The sprite lab plays them too.

| Check | Result |
|---|---|
| Real fights on floors 7, 10, 17, 20 (Pixi) and 3 (DOM, ×4) | every monster cast, rage and boss attack that came up was heard, no lost file, no page error |
| Every tower monster, skill and boss phase, cast in the spec | every sound is played, the hit within .04 s of the blow for basic attacks |
| Boss interrupted in the middle of his call | from .024 to complete silence, the hit does not come |
| Menu opened in the middle of a cast | silence, then the horn goes on |

## A little quieter

`TRIM` in `sound.service.ts` (.75) lies behind the volume of the player, so everything is about 2.5 dB lower, also on devices that already saved a volume. The slider still says 70 %. Loudest tenth of a second in whole fights with ten to fifteen units: .048 to .053, half of the time below .026, about −26 LUFS. A finished fight never got above .18 peak.

## The song of the title page

- "Above the Clouds", supplied by the user as a loop of 61.3 s: `assets/audio/title/`. `tools/audio/title_music.py` writes `public/title/above-the-clouds.webm|mp3` with a quarter second of itself before and after, because both formats lose or add a few samples at the ends. The loop point then lies inside the file: the step across the seam is .004, inside the music steps reach .024.
- `pages/title/title-music.ts`. It starts by itself where the browser allows it, otherwise with the first tap on the page. It stays through the loading screen and fades out in 1.8 s when the first page opens. Silent while the tab is hidden or a phone is held upright.
- The speaker button switches it off, remembered on the device. It goes through the volume of the game and is silent when the sound is off in `/account`.
- The old preview overture is gone.

Checked with a browser that allows sound at once and with one that waits for a tap, also with only a single tap, muted last time, hidden tab and across the seam.

## The sounds

The drafts the user heard before they went into the game:

- [The four bosses](tower-bosses.mp4), 1:34: basic attack, every skill, the rage at half HP and the fall of Goblin King, Elder Treant, Hollow Maw and Forest Oblivion (also his broken core).
- [Leaders and common monsters](tower-monsters.mp4), 1:30: Alpha Wolf, Dark Shaman, Sicklehorn, Mist Witch, Mist Wraith with their skills, three small skills, the basic attacks of all common monsters and four falls.

| | |
|---|---|
| Goblin King | molten rock, hammer and rock spires; a low war horn that calls the guards; roar with thorns and fire |
| Elder Treant | an old tree that creaks and snaps, roots through the ground, a deep wooden drone while the stones light up, bark that locks |
| Hollow Maw | wet breath drawn in, then the roar; claws; two heavy heartbeats for the fever |
| Forest Oblivion | the ground trembles before the roots come; stone jaws; black water; the drone of the core, one stone lock per ring, a breath of silence, the shockwave |
| Leaders | a real wolf howl and the pack that answers; bone nails; throat singing; antlers; web and marsh; cold air and a scythe |
| Common ones | share sounds by what they are made of (iron, jaws, slime, mushroom, wings, wood, shell, magic) and are quiet |

- **A cast that can be stopped is heard before it lands.** The charge grows for as long as the cast takes and steps back just before the hit.
- 59 actions from 71 new ElevenLabs sounds (`assets/audio/monsters`, how each was asked for: `tools/audio/monsters/prompts.json`) and some of the hero sounds. `tools/audio/monsters/tower.py` says which sound plays when, `python3 tools/audio/monsters/tower.py <action> <out.wav>` mixes one. About 2,700 credits.
- Times were read from the running game (sprite lab, frozen clock) and from the effect code: rings that lock at 1.5, 2.45 and 3.4 s, nails, fires, the moment a body reaches the ground.
- 21 sounds were asked for a second time: bubbles where there should be lava, spores and dust, whistling instead of rattling bones, vines that were pure crackle.
- Loudest parts: skills .14 to .33, common attacks .06 to .11 (heroes: .10 to .39 and .10 to .13). Little above 2.5 kHz, so monsters sound darker than the heroes.

- After the drafts: basic attacks were moved onto the exact frame of the blow (goblin .27 → .41 s, wolf .27 → .37 s), the two roars with a long run-up start on their moment.

Claude cannot hear: takes were chosen by measurement and spectrogram, the ear of the user decides. Not heard on a real phone. Without sounds still: monsters of the daily dungeons, Regulus, the ascension guardians except Solar Oculus, and artifacts.

Repeat the fights with `tools/dev/fight-sounds-battle.cjs` (`BOSS=1` skips to the boss).

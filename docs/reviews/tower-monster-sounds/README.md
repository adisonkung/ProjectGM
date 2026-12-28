# Sounds of the tower monsters and bosses, first drafts — Claude, 2026-12-28

Branch `wip/claude-tower-monster-sounds`, on top of the unmerged `wip/claude-hero-sounds`. **Drafts to listen to: the game itself is unchanged.**

User: "มอนส์เตอกับบอสต้องเพิ่มเสียงป่ะ", then "เอาทีละดัน เริ่มจากหอคอยก่อน".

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

Claude cannot hear: takes were chosen by measurement and spectrogram, the ear of the user decides. Nothing about how loud they are in a fight is decided yet; in the game they would go through the same limiter as the heroes.

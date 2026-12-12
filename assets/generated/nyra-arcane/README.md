# Nyra arcane source plates

ImageGen generated two transparent RGBA plates for this revision: `eruption-stones.png` (three upright rune-carved obsidian/amethyst stones, equal panels) and `sky-monolith.png` (a crowned, downward-pointing floating monolith). Original hero source art is unchanged.

`python3 tools/sprites/nyra_arcane_vfx.py` slices and assembles the plates into seven staggered S2 stones, the hovering/falling Ultimate stone, and matching fragmentation. It also draws a rotating purple rune circle and two depth-separated layers of rising purple-black smoke/motes. Output metadata: `manifest.json`. Rebuild the optimized atlas with `npm run sprites:optimize`; preserve the unrelated `fx-fo-p2-loop` retained entry as documented in the project handoff.

The approved S2 rune PNG and binding remain byte-for-byte unchanged. S2 still uses its existing eruption event and 18 × 40 ms duration. Ultimate still descends in 13 × 35 ms, contacts on DAMAGE at 1.875 s, and uses the existing 22 × 40 ms impact duration. New charge layers run three 16-frame loops from .35 to 2.595 s, then fade for .35 s.

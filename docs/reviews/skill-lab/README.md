# Skill room desktop review

The requested layout replaces the old controls-first composition in [sheet 15](../../design/eldervane-ui/15-development-labs.png). It retains the citadel frames, ornaments, scenery and game board. The [previous screen](before.jpg) put GM placement above the board and hid the skill buttons below the fold. The updated screen groups hero selection, the board, attacks and playback alongside a separate Artifact panel. Expand the two rows below for GM placement, poses and diagnostics.

| Chromium · 1440 × 900 | In-game capture |
| --- | --- |
| Original layout | [Before](before.jpg) |
| Aren during Golden Omnislash | [After](after.jpg) |
| Mirelle normal attack at ×0.25 | [Projectile in flight](projectile.jpg) |
| Mirelle with Thunder God's Eye | [Passive activation](artifact.jpg) |

## Recheck

1. Open the training dummy room from Account, or visit `/sprite-lab?hero=aren&render=dom`. Press ULT. Check five strike clips, movement and five damage contacts. Repeat with one target. Try switching heroes during a cast.
2. Select Mirelle, slow playback to ×0.25 and press ATK. The normal shot travels to the target before the hit. Reset during flight to cancel it.
3. Select Thunder God's Eye. An ordinary attack starts with zero stored hits. The Artifact test starts with four stored hits. Only the latter should show a lightning strike on the first attack. Check a defensive item, Dawn Bell and Hourglass as well.
4. Select Lysa and use her ultimate to revive a fallen training ally. For team buffs, check a friendly recipient alongside the enemies.
5. Open GM placement and diagnostics. Select the Elder Treant, use Call of the Forest and check that the two summons are the only extra actors.

Each run uses fresh Lv1 training stats and a fixed seed. The buttons bypass gauge and cooldown requirements for the chosen action. Hits and damage totals include incoming hits in defensive trials. A trial prepares prerequisites and the combat engine determines whether the effect occurs. Nothing is equipped in the account inventory. The separate party battle simulator at `/lab` is unchanged.

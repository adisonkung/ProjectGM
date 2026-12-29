/**
 * One sound of an action, `[file, at, lead, level, pitch, skip, layer]`:
 * `at` = game seconds after the action began (or after the hit it belongs to) · `lead` = how much of the sound is heard before that
 * moment (its loudest point lands on `at`) · `pitch` = playback rate · `skip` = seconds cut off at the front · `layer` = the
 * sounds of a layer step back at the hushes that follow it.
 */
export type SoundCue = readonly [file: string, at: number, lead: number, level: number, pitch?: number, skip?: number, layer?: number];

export interface SoundAction {
  cues: readonly SoundCue[];
  /** played when hit n lands (shots, strikes of a teleport chain, the weapons of a barrage): the moment depends on the fight, not on the clip */
  hits?: readonly (readonly SoundCue[])[];
  /** `[at, keep]`: everything so far drops to `keep` just before a big hit; hush n quietens layers 0…n */
  hush?: readonly (readonly [at: number, keep: number])[];
  /** attacks and falls of monsters: they are heard less often than those of the heroes, a boss always */
  rank?: 'foe' | 'boss';
}

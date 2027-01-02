import { DEV_FLAGS } from '../data/dev-flags';
import { seedBag } from '../rules/bag';
import { action, done, nothing } from './action';

/** DEV/TEST: one of everything, while the switch in dev-flags.ts is on */
export const fillBag = action('test.bag', nothing, s => done(s, DEV_FLAGS.bagTestSeed ? seedBag(s) : null));

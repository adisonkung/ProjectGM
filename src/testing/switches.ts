import { DEV_FLAGS } from '../app/core/data/dev-flags';

/** For a describe: these test switches are on in each of its specs, and as they were afterwards */
export function withSwitches(...names: (keyof typeof DEV_FLAGS)[]): void {
  let was = { ...DEV_FLAGS };
  beforeEach(() => { was = { ...DEV_FLAGS }; for (const n of names) DEV_FLAGS[n] = true; });
  afterEach(() => { Object.assign(DEV_FLAGS, was); });
}

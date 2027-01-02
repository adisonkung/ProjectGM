import * as account from './account';
import type { Action } from './action';
import * as daily from './daily';
import * as fights from './fights';
import * as gear from './gear';
import * as guild from './guild';
import * as heroes from './heroes';
import * as island from './island';
import * as missions from './missions';
import * as relics from './relics';
import * as summon from './summon';
import * as team from './team';
import * as testBag from './test-bag';

/** Every action by its name, for the server. The page never loads this file: a page brings only the actions it uses. */
export const ACTIONS: ReadonlyMap<string, Action> = new Map(
  [account, daily, fights, gear, guild, heroes, island, missions, relics, summon, team, testBag]
    .flatMap(group => Object.values(group as Record<string, unknown>))
    .filter((x): x is Action => !!x && typeof x === 'object' && 'run' in x && 'read' in x)
    .map(a => [a.name, a]),
);

import { GameState } from '../models/game-state';
import { Relic, RelicKind, RelicStar, RelicStat, RelicVault } from '../models/artifact';
import {
  KINDS,
  STATS,
  RELIC_CAP,
  PITY_LIMIT,
  WISH_CHANCE,
  dustCost,
  essenceCost,
  yieldEssence,
} from '../data/artifacts';
import { DEV_FLAGS } from '../data/dev-flags';

export const emptyVault = (): RelicVault => ({
  bag: [],
  dust: 0,
  essence: 0,
  pity: { 4: 0, 5: 0 },
  wish: 'dragon_pearl',
});
type Action =
  | { op: 'seed' }
  | { op: 'wish'; kind: RelicKind }
  | { op: 'fuse'; ids: number[] }
  | {
      op: 'equip' | 'remove' | 'lock' | 'enhance' | 'salvage' | 'reroll' | 'keep' | 'accept';
      id: number;
      choice?: RelicStat;
    };
export function fusionTier(items: Relic[]): 4 | 5 | null {
  const star = items[0]?.stars;
  if (
    items.length !== (star === 5 ? 2 : 3) ||
    new Set(items.map((x) => x.id)).size !== items.length ||
    items.some((x) => x.stars !== star || x.locked || x.pending || (star !== 5 && x.level !== RELIC_CAP))
  )
    return null;
  return star === 3 ? 4 : 5;
}
export function changeRelic(
  s: GameState,
  uid: number,
  act: Action,
  rng = Math.random,
): { state: GameState; error?: string; selected?: number } {
  const fail = (error: string) => ({ state: s, error });
  const hero = s.heroes.find((h) => h.uid === uid);
  if (!hero) return fail('ไม่พบฮีโร่');
  const old = s.artifacts ?? emptyVault();
  const v = { ...old, bag: [...old.bag], pity: { ...old.pity } };
  const state = { ...s, artifacts: v };
  const pick = <T>(values: T[]) => values[Math.floor(rng() * values.length)];
  const create = (kind: RelicKind, stars: RelicStar) => {
    const item: Relic = {
      kind,
      stars,
      id: state.nextItemId++,
      stat: pick(STATS),
      level: 0,
      rolls: 0,
      locked: false,
    };
    v.bag.push(item);
    return item.id;
  };
  const wear = (artifact?: Relic) => {
    state.heroes = s.heroes.map((h) => (h === hero ? { ...h, artifact } : h));
  };
  if (act.op === 'seed') {
    if (!DEV_FLAGS.bagTestSeed) return fail('ปิดโหมดทดลอง');
    v.dust += 1800;
    v.essence += 75;
    for (const star of [3, 4, 5] as const) for (const kind of KINDS) create(kind, star);
    return { state, selected: v.bag.at(-3 * KINDS.length)?.id };
  }
  if (act.op === 'wish') {
    if (!KINDS.includes(act.kind)) return fail('เลือกเป้าหมายใหม่');
    v.wish = act.kind;
    return { state };
  }
  if (act.op === 'fuse') {
    const items = v.bag.filter((a) => act.ids.includes(a.id));
    const tier = fusionTier(items);
    if (!tier || items.length !== act.ids.length) return fail('ใช้ 3★ หรือ 4★ +5 ระดับเดียวกัน 3 ชิ้น หรือ 5★ 2 ชิ้น');
    const reforge = items[0].stars === 5;
    if (reforge && items.some((a) => a.kind === v.wish)) return fail('เลือกเป้าหมายที่ต่างจากวัตถุดิบ');
    const pool = KINDS.filter((k) => k !== v.wish && (!reforge || !items.some((a) => a.kind === k)));
    const win = !pool.length || v.pity[tier] + 1 >= PITY_LIMIT[tier] || rng() < WISH_CHANCE[tier];
    v.pity[tier] = win ? 0 : v.pity[tier] + 1;
    v.bag = v.bag.filter((a) => !items.includes(a));
    return { state, selected: create(win ? v.wish : pick(pool), tier) };
  }
  const worn = hero.artifact?.id === act.id;
  const a = worn ? hero.artifact : v.bag.find((x) => x.id === act.id);
  if (!a) return fail('ไม่พบชิ้นที่เลือก');
  const replace = (item: Relic) => {
    if (worn) wear(item);
    else v.bag[v.bag.indexOf(a)] = item;
  };
  const drop = () => {
    v.bag = v.bag.filter((x) => x !== a);
  };
  if (a.pending && act.op !== 'keep' && act.op !== 'accept') return fail('เลือกรับหรือเก็บค่าสเตตัสเดิมก่อน');
  switch (act.op) {
    case 'lock':
      replace({ ...a, locked: !a.locked });
      break;
    case 'equip':
      if (worn) return fail('สวมอยู่แล้ว');
      if (
        s.team.some((t) => t.uid === uid) &&
        s.heroes.some((h) => h !== hero && h.artifact?.kind === a.kind && s.team.some((t) => t.uid === h.uid))
      )
        return fail('มีฮีโร่ในทีมสวมชนิดนี้อยู่แล้ว');
      drop();
      if (hero.artifact?.pending) return fail('เลือกรับค่าสเตตัสของชิ้นเดิมก่อน');
      if (hero.artifact) v.bag.push(hero.artifact);
      wear(a);
      break;
    case 'remove':
      if (!worn) return fail('ไม่ได้สวมอยู่');
      v.bag.push(a);
      wear();
      break;
    case 'enhance':
      if (a.level >= RELIC_CAP) return fail('เสริมพลังเต็มแล้ว');
      if (v.dust < dustCost(a)) return fail('ผงดาราไม่พอ');
      v.dust -= dustCost(a);
      replace({ ...a, level: a.level + 1 });
      break;
    case 'salvage':
      if (worn || a.locked) return fail('ถอดและปลดล็อกก่อนย่อย');
      drop();
      v.essence += yieldEssence(a);
      return { state };
    case 'reroll': {
      if (v.essence < essenceCost(a)) return fail('แก่นวัตถุโบราณไม่พอ');
      const choices = STATS.filter((x) => x !== a.stat);
      const pending = a.rolls === 4 ? act.choice : pick(choices);
      if (!pending || !choices.includes(pending)) return fail('เลือกสเตตัสที่ต้องการ');
      v.essence -= essenceCost(a);
      replace({ ...a, pending, rolls: (a.rolls + 1) % 5 });
      break;
    }
    case 'keep':
    case 'accept':
      if (!a.pending) return fail('ยังไม่ได้สุ่ม');
      replace({ ...a, stat: act.op === 'accept' ? a.pending : a.stat, pending: undefined });
      break;
  }
  return { state, selected: a.id };
}

// Formation changes keep the first copy in team order and return any conflicting relic to the bag.
export function reconcileRelics(s: GameState): GameState {
  const seen = new Set<RelicKind>();
  let result = s;
  for (const slot of s.team) {
    const item = result.heroes.find((h) => h.uid === slot.uid)?.artifact;
    if (!item) continue;
    if (seen.has(item.kind)) {
      const vault = result.artifacts ?? emptyVault();
      result = {
        ...result,
        artifacts: { ...vault, bag: [...vault.bag, item] },
        heroes: result.heroes.map((h) => (h.uid === slot.uid ? { ...h, artifact: undefined } : h)),
      };
    }
    seen.add(item.kind);
  }
  return result;
}

export function validRelics(s: GameState): boolean {
  const v = s.artifacts;
  const count = (x: number) => Number.isSafeInteger(x) && x >= 0;
  if (
    v &&
    (!Array.isArray(v.bag) ||
      !KINDS.includes(v.wish) ||
      !count(v.dust) ||
      !count(v.essence) ||
      !v.pity ||
      !count(v.pity[4]) ||
      !count(v.pity[5]) ||
      v.pity[4] >= 5 ||
      v.pity[5] >= 8)
  )
    return false;
  const ids = new Set<number>();
  for (const a of [...(v?.bag ?? []), ...s.heroes.flatMap((h) => (h.artifact ? [h.artifact] : []))]) {
    if (
      !a ||
      !count(a.id) ||
      a.id >= s.nextItemId ||
      ids.has(a.id) ||
      !KINDS.includes(a.kind) ||
      !STATS.includes(a.stat) ||
      ![3, 4, 5].includes(a.stars) ||
      !count(a.level) ||
      a.level > RELIC_CAP ||
      !count(a.rolls) ||
      a.rolls > 4 ||
      typeof a.locked !== 'boolean' ||
      (a.pending !== undefined && (!STATS.includes(a.pending) || a.pending === a.stat))
    )
      return false;
    ids.add(a.id);
  }
  return true;
}

import { Injectable } from '@angular/core';
import { BattleLoadToken } from './battle-entry-assets';

export interface PreloadJob {
  sprites: string[];
  images: string[];
  /** Puts a sprite sheet straight on the graphics card (Pixi). Null / absent = decode it for the DOM renderer. */
  card?: () => Promise<((url: string) => Promise<boolean>) | null>;
  onProgress?: (loaded: number, total: number) => void;
  /** how long nothing at all may arrive before the files on their way count as lost */
  timeoutMs?: number;
  token?: BattleLoadToken;
}
export interface PreloadResult {
  loaded: number;
  total: number;
  failed: string[];
  pixiAvailable: boolean;
}
const CONCURRENCY = 6;

function bounded<T>(promise: Promise<T>, ms: number): Promise<T | null> {
  return new Promise(resolve => {
    const timer = setTimeout(() => resolve(null), ms);
    promise.then(value => { clearTimeout(timer); resolve(value); }, () => { clearTimeout(timer); resolve(null); });
  });
}

export function decodeImage(url: string): Promise<boolean> {
  if (typeof Image === 'undefined') return Promise.resolve(false);
  const image = new Image();
  image.decoding = 'async';
  image.src = url;
  return image.decode().then(() => true, () => false);
}

/**
 * All required images must succeed. Timeouts/failures stay below 100% and require retry.
 * A slow line is no failure: a file is given up only when no other arrived either for `timeoutMs`, and what was missed is asked
 * for again as long as that brings something. (Fifteen seconds per file ended most first fights over 4G with an error.)
 */
export async function preloadBattle(job: PreloadJob): Promise<PreloadResult> {
  const timeout = job.timeoutMs ?? 15000;
  const files = [...new Set([...job.sprites, ...job.images])];
  const result: PreloadResult = { loaded: 0, total: files.length, failed: [], pixiAvailable: false };
  const report = () => { if (!job.token?.cancelled) job.onProgress?.(result.loaded, result.total); };
  report();
  // A missing WebGL/chunk still permits the existing DOM fallback, after decoding the same sheets.
  const card = job.card && !job.token?.cancelled ? await bounded(job.card(), timeout) : null;
  result.pixiAvailable = !!card;
  const sprites = new Set(job.sprites);
  const arriving = (file: Promise<boolean>) => new Promise<boolean>(resolve => {
    let timer: ReturnType<typeof setTimeout>;
    const wait = () => {
      const seen = result.loaded;
      timer = setTimeout(() => (result.loaded > seen && !job.token?.cancelled ? wait() : resolve(false)), timeout);
    };
    wait();
    file.then(ok => { clearTimeout(timer); resolve(ok); }, () => { clearTimeout(timer); resolve(false); });
  });
  for (let round = files, before = -1; round.length && result.loaded > before && !job.token?.cancelled; round = result.failed) {
    before = result.loaded;
    result.failed = [];
    let next = 0;
    const worker = async () => {
      while (next < round.length && !job.token?.cancelled) {
        const url = round[next++];
        const loaded = await arriving(card && sprites.has(url) ? card(url) : decodeImage(url));
        if (job.token?.cancelled) return;
        if (loaded) result.loaded++; else result.failed.push(url);
        report();
      }
    };
    await Promise.all(Array.from({ length: Math.min(CONCURRENCY, round.length) }, worker));
  }
  return result;
}

/** Injection seam for battle entry: tests can hold real readiness without launching the engine. */
@Injectable({ providedIn: 'root' })
export class BattlePreloadService {
  load(job: PreloadJob): Promise<PreloadResult> { return preloadBattle(job); }
}

import type { ErrorCode } from './wire.ts';

/** a request that gets a no: thrown anywhere, answered in api.ts */
export class Fail extends Error {
  readonly status: number;
  readonly code: ErrorCode;
  constructor(status: number, code: ErrorCode) { super(code); this.status = status; this.code = code; }
}

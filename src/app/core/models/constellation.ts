export type StarPath = 'orion' | 'draco' | 'scutum' | 'cygnus';
export type StarBuild = Record<StarPath, number>;
export type StarPage = 0 | 1 | 2;

/** Saved per owned hero. The three alternatives never stack. */
export interface Constellation {
  active: StarPage;
  pages: [StarBuild, StarBuild, StarBuild];
}

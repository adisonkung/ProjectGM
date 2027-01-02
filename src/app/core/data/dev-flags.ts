/** Runtime testing switches, all off: players play with the real prices and rules. They count on the server too, so switching one on changes
 *  the game for everybody. Who may open the test rooms is not decided here but on the admin page (GameAccessService).
 */
export const DEV_FLAGS = {
  /** all Ascension guardians selectable every day, instead of the calendar (ASCENSION_SCHEDULE) */
  ascensionFreeChoice: false,
  /** every hero starts each stage with a full ultimate gauge. The battle lab always does */
  fullUltAtStart: false,
  /** free gacha; the configured prices stay visible. Applies through the action `summon` */
  freeSummons: false,
  /** the bag shows a "เติมของทดสอบ" button that adds 1 of every item id + 1 gear per base (explicit click only) */
  bagTestSeed: false,
};

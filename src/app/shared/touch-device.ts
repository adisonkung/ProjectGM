/** A phone or tablet: the main pointer is a finger. */
export const touchDevice = (): boolean => typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;

/** The same in a hand: a tablet shows its pictures nearly as large as a computer does. */
export const phone = (): boolean => touchDevice() && Math.min(screen.width, screen.height) < 600;

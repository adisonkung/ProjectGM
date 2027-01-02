import { afterNextRender, DestroyRef, ElementRef, inject } from '@angular/core';

/** For the constructor of a window that the header of a page opens: it moves to the end of <body>, above whatever the page lays over its own header */
export function onTop(): void {
  const host = inject<ElementRef<HTMLElement>>(ElementRef).nativeElement;
  afterNextRender(() => document.body.append(host));
  inject(DestroyRef).onDestroy(() => host.remove());
}

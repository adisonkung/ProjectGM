import { ApplicationConfig, ErrorHandler, provideZoneChangeDetection } from '@angular/core';
import { REMOVE_STYLES_ON_COMPONENT_DESTROY } from '@angular/platform-browser';
import { provideRouter } from '@angular/router';

import { routes } from './app.routes';
import { GameErrorHandler } from './core/services/problem.service';

export const appConfig: ApplicationConfig = {
  providers: [
    provideZoneChangeDetection({ eventCoalescing: true }), provideRouter(routes),
    { provide: ErrorHandler, useClass: GameErrorHandler },
    // the styles of a page or window stay once they were needed: taking them out and in again made the browser
    // work out the style of everything on the screen at each page change and each window
    { provide: REMOVE_STYLES_ON_COMPONENT_DESTROY, useValue: false },
  ]
};

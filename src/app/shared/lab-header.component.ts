import { Component, ViewEncapsulation } from '@angular/core';

/**
 * Both lazy lab routes render this header. Keep their page rules out of the
 * startup bundle while allowing selectors to reach the board and placement UI.
 * The selectors are rooted at the lab pages, including the shell overrides.
 */
@Component({
  selector: 'header[appLabHeader]',
  template: '<ng-content />',
  encapsulation: ViewEncapsulation.None,
  styleUrls: ['./_labs-reference.scss', './_labs-layout.scss'],
})
export class LabHeaderComponent {}

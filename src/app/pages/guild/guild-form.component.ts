import { ChangeDetectionStrategy, Component, model } from '@angular/core';
import { GUILD_CRESTS, GUILD_MIN_FLOORS, GUILD_RULES } from '../../core/data/guild';
import { GuildRules } from '../../core/models/guild';
import { GuildShieldComponent } from './guild-shield.component';

/** crest, who may join, and from which floor on: the same for a new guild and for one that is changed */
@Component({
  selector: 'app-guild-form',
  imports: [GuildShieldComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  styleUrls: ['./guild-material.scss', './guild-form.component.scss'],
  template: `
    <div class="field-label" role="group" aria-label="ตรากิลด์">ตรากิลด์
      <div class="crests">
        @for (c of crests; track c.fill; let i = $index) {
          <button type="button" class="crest-pick" [class.on]="value().crest === i" [attr.aria-pressed]="value().crest === i" [attr.aria-label]="'ตราสี' + c.name" (click)="set({ crest: i })"><app-guild-shield [crest]="i" [size]="36" /></button>
        }
      </div>
    </div>
    <div class="field-label" role="group" aria-label="การรับสมาชิก">การรับสมาชิก
      <div class="seg">
        @for (r of rules; track r.id) {
          <button type="button" [class.gold]="value().rule === r.id" [attr.aria-pressed]="value().rule === r.id" (click)="set({ rule: r.id })">{{ r.label }}</button>
        }
      </div>
    </div>
    <label class="field-row">ชั้นหอคอยขั้นต่ำ
      <select #floor class="field" (change)="set({ minFloor: +floor.value })">
        @for (f of floors; track f) { <option [value]="f" [selected]="f === value().minFloor">{{ f ? 'ชั้น ' + f : 'ไม่กำหนด' }}</option> }
      </select>
    </label>`,
})
export class GuildFormComponent {
  readonly crests = GUILD_CRESTS;
  readonly rules = GUILD_RULES;
  readonly floors = GUILD_MIN_FLOORS;
  readonly value = model.required<GuildRules>();
  set(part: Partial<GuildRules>): void { this.value.update(v => ({ ...v, ...part })); }
}

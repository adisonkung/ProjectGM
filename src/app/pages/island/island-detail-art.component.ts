import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { SKY_BASE, SKY_LAYERS, SKY_PLOTS, SKY_SPIRE, SKY_WORLD } from '../../core/data/sky-city';
import { IslandBuildingState } from '../../core/models/island';

/** A still crop of the actual map layers, not an illustration of an invented building. */
@Component({
  selector: 'app-island-detail-art',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { 'aria-hidden': 'true' },
  template: `
    <svg [attr.viewBox]="box()" preserveAspectRatio="xMidYMid slice">
      <image [attr.href]="sky" x="0" y="0" [attr.width]="world.w" [attr.height]="world.h" preserveAspectRatio="xMidYMid slice"/>
      <image [attr.href]="base.src" [attr.x]="base.x" [attr.y]="base.y" [attr.width]="base.w" [attr.height]="base.h"/>
      <image [attr.href]="spire.src" [attr.x]="spire.x" [attr.y]="spire.y" [attr.width]="spire.w" [attr.height]="spire.h"/>
      @for (a of landmarks(); track a.src) { <image [attr.href]="a.src" [attr.x]="a.x" [attr.y]="a.y" [attr.width]="a.w" [attr.height]="a.h"/> }
    </svg>`,
  styles: [`:host{display:block;overflow:hidden;background:radial-gradient(ellipse at 40% 40%,#bcd2d1,#63746f 75%);}svg{display:block;width:100%;height:100%;}`],
})
export class IslandDetailArtComponent {
  readonly buildingId = input.required<string>();
  readonly states = input.required<Record<string, IslandBuildingState>>();
  readonly base = SKY_BASE;
  readonly spire = SKY_SPIRE;
  readonly sky = SKY_LAYERS.sky;
  readonly world = SKY_WORLD;
  readonly landmarks = computed(() => Object.values(SKY_PLOTS).flatMap(p => this.states()[p.id]?.isUnlocked && p.art ? [p.art] : []).sort((a,b) => a.z-b.z));
  readonly box = computed(() => {
    const p = SKY_PLOTS[this.buildingId()].hit;
    return `${p.x - p.w * .35} ${p.y - p.h * .2} ${p.w * 1.7} ${p.h * 1.35}`;
  });
}

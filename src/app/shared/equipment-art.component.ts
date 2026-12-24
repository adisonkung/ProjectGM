import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';
import { EQUIPMENT_DEFS } from '../core/data/equipment';
import { EquipmentAuraComponent, EquipmentArtFamily } from './equipment-aura.component';
import { EquipmentTier, Rarity } from '../core/models/equipment';
import { smallArt } from '../core/data/small-art';

/** Stable cosmetic accessory variants follow an instance across all equipment screens. */
export function equipmentArtFamily(definitionId: string, instanceId: number | null): EquipmentArtFamily {
  const slot = EQUIPMENT_DEFS[definitionId]?.slot;
  if (slot === 'WEAPON') return 'sword';
  if (slot === 'ARMOR' || slot === 'HELMET') return 'armor';
  if (slot === 'NECKLACE') return 'necklace';
  if (slot === 'RING') return 'ring';
  if (instanceId === null) return 'necklace';
  const mixed = Math.imul(instanceId ^ (instanceId >>> 16), 0x45d9f3b);
  return ((mixed ^ (mixed >>> 16)) & 1) ? 'ring' : 'necklace';
}

/** Shared URL for tier previews, inventory art and the Forge altar. */
export function equipmentForeground(
  definitionId: string, rarity: Rarity, tier: EquipmentTier | null, instanceId: number | null,
  animated = false, appearance: EquipmentArtFamily | null = null,
): string | null {
  const definition = EQUIPMENT_DEFS[definitionId];
  if (!definition) return null;
  if (tier && definition.slot === 'WEAPON') return `/ui/equipment/patch-one/weapon-t${tier}.webp`;
  const artRank = tier ? ['common', 'uncommon', 'rare', 'elite', 'epic'][tier - 1] : rarity === 'LEGENDARY' ? 'epic' : rarity.toLowerCase();
  if (definition.slot === 'HELMET') return `/ui/equipment/tiered/helmet/${artRank}.webp`;
  const family = appearance ?? equipmentArtFamily(definitionId, instanceId);
  if (family === 'sword' && !animated) return `/ui/generated/equipment/swords/foreground/${artRank}.webp`;
  return `/ui/equipment/tiered/${family}/${artRank}${animated ? '-large' : ''}.webp`;
}

/** Shared artwork: the identical sword master is used in the forge, bag and equipped slots. */
@Component({
  selector: 'app-equipment-art',
  imports: [EquipmentAuraComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <span class="art" [class.medallion]="context() === 'medallion'" [class.showcase]="animated()" [class.animated]="animated()" [attr.data-rarity]="rarity()" [attr.data-family]="family()" [attr.data-weapon-tier]="family() === 'sword' ? tier() : null" [class.tiered]="tier() !== null">
      @if (foreground(); as src) {
        <app-equipment-aura #aura [rarity]="rarity()" [family]="family()" [animated]="animated()" [tiered]="tier() !== null" />
        <span class="art-face"><img [style.animation-play-state]="aura.moving() ? 'running' : 'paused'" class="foreground" [src]="src" [alt]="label()" decoding="async" /></span>
        @if (animated()) { <span [style.animation-play-state]="aura.moving() ? 'running' : 'paused'" class="surface-glint" [style.mask-image]="'url(' + src + ')'" aria-hidden="true"></span>@if (rarity() !== 'COMMON') { <svg class="front-orbit" viewBox="0 0 200 200" fill="none" aria-hidden="true"><path d="M29 128C68 151 142 142 174 89"/><path [style.animation-play-state]="aura.moving() ? 'running' : 'paused'" class="bright" d="M29 128C68 151 142 142 174 89"/></svg> } }
      } @else { <span role="img" [attr.aria-label]="label()">?</span> }
      @if (level() !== null) { <b class="level">+{{ level() }}</b> }
    </span>
  `,
  styles: `
    :host { display: block; width: 100%; aspect-ratio: 1; }
    .art { --ink: #7b899d; position: relative; display: block; width: 100%; height: 100%; border: 1px solid var(--ink); border-radius: 5px; background: radial-gradient(ellipse at 50% 60%, color-mix(in srgb, var(--ink) 20%, #10171d), #080e14 75%); box-shadow: inset 0 0 0 2px #ffffff05; isolation: isolate; }
    [data-rarity='UNCOMMON'] { --ink: #70b98b; } [data-rarity='RARE'] { --ink: #72b6ed; } [data-rarity='ELITE'] { --ink: #ba8beb; } [data-rarity='EPIC'] { --ink: #e3bc73; }
    img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; pointer-events: none; }
    app-equipment-aura { z-index: 0; } .foreground { z-index: 1; }
    .animated .foreground { animation: equipment-hover var(--hover-speed,5.5s) ease-in-out infinite; transform-origin: 50% 62%; }
    [data-family='armor'] { --hover-speed:7s; }
    .showcase .foreground { filter:drop-shadow(0 6px 5px #10233355); }
    .surface-glint { position:absolute;inset:0;z-index:3;pointer-events:none;mask-size:contain;mask-repeat:no-repeat;mask-position:center;background:linear-gradient(130deg,transparent 44%,#fff8da99 48%,transparent 52%);background-size:350% 350%;opacity:.42;transform-origin:50% 62%;animation:equipment-hover var(--hover-speed,5.5s) ease-in-out infinite,metal-glint 7.5s ease-in-out infinite; }
    .front-orbit { position:absolute;inset:0;width:100%;height:100%;z-index:2;pointer-events:none;color:var(--ink);stroke:currentColor;stroke-width:1.1;opacity:.65;filter:drop-shadow(0 0 3px currentColor); }
    .front-orbit .bright { stroke:#fff5d5;stroke-width:2.1;stroke-dasharray:18 170;animation:front-flow 5s linear infinite; }
    @keyframes metal-glint { 0%,35% { background-position:100% 0; } 65%,100% { background-position:0 100%; } }
    @keyframes front-flow { to { stroke-dashoffset:-188; } }
    @keyframes equipment-hover { 50% { transform: translateY(-7px) rotate(.8deg); } }
    @media(prefers-reduced-motion:reduce) { .animated .foreground,.surface-glint,.front-orbit .bright { animation: none; } .surface-glint { display:none; } }
    .medallion { border-width: 2px; border-radius: 50%; background: radial-gradient(circle at 36% 27%, color-mix(in srgb, var(--ink) 60%, #251e19), color-mix(in srgb, var(--ink) 32%, #17141b) 80%); box-shadow: inset 0 0 0 2px #1e171bc2; }
    .medallion .foreground { inset: 11%; width: 78%; height: 78%; }
    .medallion .level { top: auto; bottom: -5px; right: 50%; transform: translateX(50%); border: 1px solid #c4ad8560; border-radius: 12px; background: #251f1b; padding: 2px 5px; color: #fdf0d9; line-height: 1; }
    .art-face { display: contents; }
    .art[data-weapon-tier]:not(.showcase) {
      background:
        radial-gradient(ellipse at 37% 96%, color-mix(in srgb, var(--weapon-edge) 64%, var(--weapon-shadow)), transparent 61%),
        radial-gradient(ellipse at 62% 60%, var(--weapon-shadow), #08080d 77%);
      box-shadow: inset 0 0 0 2px #0a080bbc, inset 0 -4px 16px color-mix(in srgb, var(--weapon-edge) 32%, transparent);
    }
    .art[data-weapon-tier]:not(.showcase) app-equipment-aura { opacity: .32; }
    .art[data-weapon-tier] .foreground { filter: drop-shadow(0 3px 6px color-mix(in srgb, var(--weapon-aura) 35%, transparent)); }
    /* Seat the square source below and left of center so its cropped corner falls behind the circular rim. */
    .medallion[data-weapon-tier] .art-face {
      position: absolute; inset: 0; display: block;
      mask-image: radial-gradient(circle closest-side, #000 94%, transparent 100%);
    }
    .medallion[data-weapon-tier] .foreground { inset: 16% auto auto 6%; }
    .tiered[data-rarity='EPIC'] { --ink: #ba8beb; }
    [data-rarity='LEGENDARY'] { --ink: #f17778; }
    .showcase { background: none; border: 0; box-shadow: none; }
    .level { position: absolute; z-index: 2; top: 3px; right: 5px; color: #ffe4a8; font: 600 11px var(--title); text-shadow: 0 1px 3px #000; }
  `,
})
export class EquipmentArtComponent {
  readonly definitionId = input.required<string>();
  readonly rarity = input<Rarity>('RARE');
  readonly tier = input<EquipmentTier | null>(null);
  readonly level = input<number | null>(null);
  readonly context = input<'inventory' | 'medallion' | 'forge' | 'inspect'>('inventory');
  readonly instanceId = input<number | null>(null);
  readonly appearance = input<EquipmentArtFamily | null>(null);
  readonly definition = computed(() => EQUIPMENT_DEFS[this.definitionId()]);
  readonly label = computed(() => this.definition()?.name ?? 'อุปกรณ์');
  readonly animated = computed(() => this.context() === 'forge' || this.context() === 'inspect');
  readonly family = computed(() => this.appearance() ?? equipmentArtFamily(this.definitionId(), this.instanceId()));
  readonly foreground = computed(() => {
    const src = equipmentForeground(this.definitionId(), this.rarity(), this.tier(), this.instanceId(), this.animated(), this.appearance());
    return src && !this.animated() ? smallArt(src) : src; // the big picture is for the forge altar and the close look
  });
}

/** Shoppen (P): avdelningar till vänster, varor som kort, en stor bild med uppgifter till höger. Styrs med mus, pilar eller handkontroll. */
import { el, esc } from './hud'; import { usd } from '../game/store';
export interface Offer { id: string; name: string; info: string; price: number; img?: string; /** ritad bild (vapen) */ art?: string; tone?: string; /** text i stället för pris, t.ex. "Yours" */ tag?: string }
export interface Act { label: string; info?: string; right?: string; off?: boolean; main?: boolean; run: () => void }
export interface Dept { id: string; name: string; note?: string; offers: () => Offer[] }
export interface Card { title: string; sub: string; text: string; stats?: [string, number, string][]; colors?: { name: string; tone: string; on: boolean; run: () => void }[]; acts: Act[] }
export interface Seller { depts: () => Dept[]; card: (dept: string, id: string) => Card; money: () => number; close: () => void }
const pic = (o: Offer, big = false): string => o.img ? `<img src="${o.img}" alt="" ${big ? '' : 'loading="lazy"'} onerror="this.remove()">` : o.art ? `<img class="ritad" src="${o.art}" alt="">` : o.tone ? `<i style="background:${o.tone}"></i>` : '';
export class Storefront {
  readonly e = el('div', 'butik', '', document.getElementById('ui')!); private head = el('header', '', '', this.e); private tabs = el('nav', '', '', this.e); private grid = el('main', '', '', this.e); private side = el('aside', '', '', this.e); private dept = ''; private id = ''; private note = ''; private f: HTMLElement | null = null;
  constructor(readonly s: Seller) { this.e.addEventListener('mouseover', e => { const b = (e.target as HTMLElement).closest('button'); if (b && !b.disabled) this.focus(b, false); }); }
  get open(): boolean { return this.e.classList.contains('pa'); }
  show(dept?: string): void { const D = this.s.depts(); if (dept || !D.some(d => d.id === this.dept)) this.dept = dept ?? D[0]!.id; this.note = ''; this.e.classList.add('pa'); this.draw(true); }
  hide(): void { this.e.classList.remove('pa'); }
  say(t: string): void { this.note = t; this.draw(); }
  pick(id: string): void { this.id = id; this.note = ''; this.draw(); }
  draw(top = false): void {
    const s = this.s, D = s.depts(), d = D.find(x => x.id === this.dept) ?? D[0]!, O = d.offers(), was = this.f?.dataset.k, y = top ? 0 : this.grid.scrollTop; if (!O.some(o => o.id === this.id)) this.id = O[0]?.id ?? '';
    this.head.innerHTML = `<h2>Neon Market</h2><p>${esc(d.note ?? '')}</p><b>${usd(s.money())}</b>`; this.tabs.innerHTML = ''; this.grid.innerHTML = ''; this.side.innerHTML = '';
    const mk = (p: HTMLElement, cls: string, html: string, k: string, run: () => void, off = false): HTMLButtonElement => { const b = el('button', cls, html, p); b.dataset.k = k; b.disabled = off; b.onclick = run; return b; };
    for (const x of D) mk(this.tabs, x.id === d.id ? 'vald' : '', esc(x.name), 'd' + x.id, () => { this.dept = x.id; this.id = ''; this.note = ''; this.draw(true); }); mk(this.tabs, 'stang', 'Close', 'stang', () => s.close());
    for (const o of O) mk(this.grid, 'kort' + (o.id === this.id ? ' vald' : ''), `<span class="bild">${pic(o)}</span><span class="n">${esc(o.name)}</span><span class="p">${o.tag ? esc(o.tag) : usd(o.price)}</span>`, 'o' + o.id, () => this.pick(o.id)); this.grid.scrollTop = y;
    const o = O.find(x => x.id === this.id); if (o) { const c = s.card(d.id, o.id), S = this.side; el('div', 'stor', pic(o, true), S); el('h3', '', esc(c.title), S); el('div', 'under', esc(c.sub), S); if (c.text) el('p', '', esc(c.text), S); if (c.stats?.length) { const t = el('dl', '', '', S); for (const [n, v, w] of c.stats) el('div', '', `<dt>${esc(n)}</dt><dd><i style="transform:scaleX(${Math.max(.03, Math.min(1, v)).toFixed(3)})"></i></dd><span>${esc(w)}</span>`, t); }
      if (c.colors?.length) { const q = el('div', 'farger', '', S); for (const k of c.colors) { const b = mk(q, k.on ? 'vald' : '', `<i style="background:${k.tone}"></i>`, 'c' + k.name, k.run); b.title = k.name; b.setAttribute('aria-label', k.name); } }
      for (const a of c.acts) mk(S, 'gor' + (a.main ? ' main' : ''), `<span>${esc(a.label)}${a.info ? `<small>${esc(a.info)}</small>` : ''}</span>${a.right ? `<b>${esc(a.right)}</b>` : ''}`, 'a' + a.label, a.run, a.off); if (this.note) el('p', 'kvitto', esc(this.note), S); }
    const b = this.all().find(q => q.dataset.k === was) ?? this.all().find(q => q.dataset.k === 'o' + this.id); if (b) this.focus(b, false);
  }
  private all(): HTMLButtonElement[] { return [...this.e.querySelectorAll<HTMLButtonElement>('button:not([disabled])')]; }
  private focus(b: HTMLElement, scroll = true): void { this.f?.classList.remove('fokus'); this.f = b; b.classList.add('fokus'); if (scroll) b.scrollIntoView({ block: 'nearest' }); }
  /** Går till närmaste knapp åt det hållet. */
  private move(dx: number, dy: number): void { const B = this.all(), f = this.f && B.includes(this.f as HTMLButtonElement) ? this.f : B[0]; if (!f) return; const a = f.getBoundingClientRect(), ax = a.x + a.width / 2, ay = a.y + a.height / 2; let best: HTMLButtonElement | null = null, m = 1e9; for (const b of B) { if (b === f) continue; const r = b.getBoundingClientRect(), x = r.x + r.width / 2 - ax, y = r.y + r.height / 2 - ay, along = dx ? x * dx : y * dy, off = dx ? Math.max(0, Math.abs(y) - a.height / 2) : Math.max(0, Math.abs(x) - a.width / 2); if (along < 6) continue; const s = along + off * 2.4; if (s < m) { m = s; best = b; } } if (best) this.focus(best); }
  nav(k: { up: boolean; down: boolean; left: boolean; right: boolean; ok: boolean; back: boolean }): void { if (k.up) this.move(0, -1); if (k.down) this.move(0, 1); if (k.left) this.move(-1, 0); if (k.right) this.move(1, 0); if (k.ok && this.f && this.e.contains(this.f)) (this.f as HTMLButtonElement).click(); if (k.back) this.s.close(); }
}

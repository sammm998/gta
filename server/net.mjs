/** Onlinespelet: vem som är inne, var alla är, skott, chatt och vem som sitter i vilken bil. Varje spelare räknar ut sin egen figur och bil; servern delar ut det till dem som är i närheten och avgör skadan när någon träffas. */
import { WebSocketServer } from 'ws'; import { ARMS, damage } from './arms.mjs'; import { Accounts } from './accounts.mjs';
const RATE = 80, NEAR = 420, FAR = 1500, MAX = 60, num = (v, a = 1e5) => typeof v === 'number' && Number.isFinite(v) ? Math.max(-a, Math.min(a, v)) : 0, txt = (v, n) => typeof v === 'string' ? v.slice(0, n) : '', MODES = 'gjskcdbxfp', clean = s => txt(s, 160).replace(/[\u0000-\u001f\u007f\u200b-\u200f\u202a-\u202e]/g, '').trim();
const list = v => Array.isArray(v) ? v.slice(0, 3) : [];
const V3 = v => Array.isArray(v) && v.length === 3 ? v.map(q => +num(q, 9).toFixed(3)) : null;
const word = v => typeof v === 'string' && /^[a-z0-9_]{1,16}$/.test(v);
/** Utseende: figur, färger, saker på kroppen och bilen. Bara kända sorters värden släpps vidare. */
function face(o) { const l = o?.look ?? {}, look = {}; for (const k of ['top', 'bottom', 'hair', 'shoes', 'skin']) { const v = V3(l[k]); if (v) look[k] = v; } if (Array.isArray(l.ink)) look.ink = [0, 1].map(i => Math.max(0, Math.min(12, num(l.ink[i], 12) | 0))); const c = o?.car, w = Array.isArray(o?.wear) ? o.wear.slice(0, 6).map(s => txt(s, 16)) : []; return { kind: word(o?.kind) ? o.kind : 'cole', look, wear: w, car: c && word(c.kind) ? { kind: c.kind, color: V3(c.color) ?? [.1, .1, .1], color2: V3(c.color2) ?? [.8, .8, .8], gloss: num(c.gloss, 2), dirt: num(c.dirt, 2), plate: num(c.plate, 99) | 0, seats: Math.max(1, Math.min(12, num(c.seats, 12) | 0)), own: !!c.own } : null }; }
export function net(o = {}) {
  const acc = o.accounts ?? new Accounts(o.dir), wss = new WebSocketServer({ noServer: true, maxPayload: 6144, perMessageDeflate: false }), P = new Map(), tries = new Map(); let ids = 1, tick = null, round = 0;
  const send = (p, m) => { if (p.ws.readyState === 1 && p.ws.bufferedAmount < 3e5) p.ws.send(typeof m === 'string' ? m : JSON.stringify(m)); }, /* Bara de som är i samma stad ser varandra. */ all = (at, m, but) => { const s = JSON.stringify(m); for (const q of P.values()) if (q !== but && q.city === at.city) send(q, s); }, who = (p, id) => { const q = P.get(id); return q && q.city === p.city ? q : undefined; }, near = (p, m, r = NEAR) => { const s = JSON.stringify(m); for (const q of P.values()) if (q !== p && q.city === p.city && Math.hypot(q.x - p.x, q.z - p.z) < r) send(q, s); }, card = p => ({ id: p.id, name: p.a.name, face: p.face, k: p.k, d: p.d, fight: p.fight, ride: p.ride, seat: p.seat });
  const off = p => { if (!p.ride) return; p.ride = 0; p.seat = 0; all(p, { t: 'seat', id: p.id, ride: 0, seat: 0 }); }, empty = p => { for (const q of P.values()) if (q.ride === p.id) off(q); };
  const DO = {
    s(p, m) { const s = m.s; if (!Array.isArray(s) || s.length < 11 || s.length > 30) return; const mode = txt(s[0], 1); if (!MODES.includes(mode)) return; const v = [mode, ...s.slice(1, 9).map(q => num(q)), txt(s[9], 10), txt(s[10], 48), ...s.slice(11).map(q => num(q))]; const was = p.s; p.s = v; p.x = v[1]; p.y = v[2]; p.z = v[3]; p.hp = v[8]; p.at = Date.now(); if (was && was[0] === 'c' && mode !== 'c') empty(p); },
    me(p, m) { const had = p.face.car?.kind; p.face = face(m); if (had && had !== p.face.car?.kind) empty(p); all(p, { t: 'me', id: p.id, face: p.face }, p); },
    chat(p, m) { const s = clean(m.m), n = Date.now(); if (!s || n - p.said < 600) return; p.said = n; all(p, { t: 'chat', id: p.id, name: p.a.name, m: s }); },
    fight(p, m) { p.fight = !!m.on; all(p, { t: 'fight', id: p.id, on: p.fight }); },
    shot(p, m) { const n = Date.now(); if (!Object.hasOwn(ARMS, m.g) || n - p.shotT < 45) return; p.shotT = n; near(p, { t: 'shot', id: p.id, g: m.g, o: list(m.o).map(v => +num(v).toFixed(2)), e: list(m.e).map(v => +num(v).toFixed(2)) }, 600); },
    hit(p, m) {
      const q = who(p, m.id), a = Object.hasOwn(ARMS, m.g) ? ARMS[m.g] : null, n = Date.now(); if (!q || q === p || !a || !p.s || !q.s || !p.fight || !q.fight || q.hp <= 0 || p.hp <= 0 || n < q.safe || (p.s[10] !== q.s[10] && p.s[10] && q.s[10])) return; const c = Math.max(1, Math.min(a[4], num(m.n, 20) | 0)), h = Math.max(0, Math.min(c, num(m.h, 20) | 0));
      p.heat = Math.max(0, p.heat - (n - p.heatT) / 1000); p.heatT = n; if (p.heat > a[3] * 3 + .35) return; p.heat += a[3]; const d = Math.hypot(p.x - q.x, p.y - q.y, p.z - q.z); let w = damage(m.g, d, false) * (c - h) + damage(m.g, d, true) * h; if (q.s[0] === 'c' || q.s[0] === 'p') w *= .55; if (w <= 0) return;
      q.by = p.id; q.byT = n; q.byG = m.g; send(q, { t: 'hurt', id: p.id, g: m.g, w: +w.toFixed(3), head: h > 0, stun: m.g === 'elpistol' });
    },
    dead(p) { const n = Date.now(); if (n - p.deadT < 3000) return; p.deadT = n; p.safe = n + 14000; const k = n - p.byT < 12000 ? P.get(p.by) : null; p.d++; p.a.d = (p.a.d ?? 0) + 1; if (k) { k.k++; k.a.k = (k.a.k ?? 0) + 1; } acc.save(); all(p, { t: 'dead', id: p.id, by: k ? k.id : 0, g: k ? p.byG : '', d: p.d, k: k ? k.k : 0 }); },
    /** Sätta sig som passagerare hos någon som kör. */
    ride(p, m) { const q = who(p, m.id); if (!q || q === p || !q.s || q.s[0] !== 'c' || !q.face.car || Math.hypot(q.x - p.x, q.z - p.z) > 14) { send(p, { t: 'no', m: 'You are too far from the car.' }); return; } const took = new Set([...P.values()].filter(r => r.ride === q.id).map(r => r.seat)); let n = 1; while (took.has(n)) n++; if (n >= q.face.car.seats) { send(p, { t: 'no', m: 'The car is full.' }); return; } p.ride = q.id; p.seat = n; all(p, { t: 'seat', id: p.id, ride: q.id, seat: n }); },
    off(p) { off(p); },
    /** Ta över en tom, lånad bil som någon annan lämnat. */
    take(p, m) { const q = who(p, m.id), c = q?.face.car; if (!c || c.own || q.s?.[0] === 'c') { send(p, { t: 'no', m: c?.own ? 'It is locked.' : 'The car is gone.' }); return; } send(q, { t: 'taken', id: p.id }); q.face.car = null; all(q, { t: 'me', id: q.id, face: q.face }); send(p, { t: 'yours', id: q.id }); },
    ping(p, m) { send(p, { t: 'pong', c: num(m.c, 1e15), n: Date.now() }); p.at = Date.now(); },
  };
  function step() {
    const n = Date.now(); round++; for (const p of P.values()) { if (n - p.at > 45000) { p.ws.terminate(); continue; } } const L = [...P.values()].filter(p => p.s); for (const p of L) p.o = [p.id, n - p.at > 4000 ? 1 : 0, ...p.s];
    for (const p of L) { const l = []; for (const q of L) { if (q === p || q.city !== p.city) continue; const d = Math.hypot(q.x - p.x, q.z - p.z); if (d < NEAR || d < FAR && 'c'.includes(q.s[0]) && round % 3 === 0) l.push(q.o); } if (l.length) send(p, { t: 'w', n, l }); if (round % 12 === 0) send(p, { t: 'map', l: L.filter(q => q !== p && q.city === p.city).map(q => [q.id, Math.round(q.x), Math.round(q.z)]) }); }
  }
  const slow = ip => { const n = Date.now(), t = tries.get(ip) ?? { n: 0, t: n }; if (n - t.t > 60000) { t.n = 0; t.t = n; } t.n++; tries.set(ip, t); if (tries.size > 5000) tries.clear(); return t.n > 12; };
  wss.on('connection', (ws, req) => {
    const ip = String(req.headers['x-real-ip'] ?? String(req.headers['x-forwarded-for'] ?? '').split(',').at(-1) ?? '').trim() || String(req.socket.remoteAddress); let p = null, busy = false, count = 0, since = Date.now(); const late = setTimeout(() => { if (!p) ws.close(4001, 'login'); }, 120000); late.unref?.(); ws.on('error', () => {});
    ws.on('message', async raw => {
      const n = Date.now(); if (n - since > 1000) { since = n; count = 0; } if (++count > 90) { ws.close(4008, 'for many messages'); return; } let m; try { m = JSON.parse(raw.toString()); } catch { return; } if (!m || typeof m !== 'object') return; if (p) { if (Object.hasOwn(DO, m.t)) try { DO[m.t](p, m); } catch (e) { console.error('meddelande', m.t, e.message); } return; }
      if (busy || !['new', 'in', 'hi'].includes(m.t)) return; const no = s => { busy = false; if (ws.readyState === 1) ws.send(JSON.stringify({ t: 'out', m: s })); }; if (slow(ip)) { no('Too many tries. Wait a minute.'); return; } busy = true; let r; try { r = m.t === 'new' ? await acc.make(m.name, m.pw) : m.t === 'in' ? await acc.login(m.name, m.pw, m.r) : acc.resume(m.token, m.r); } catch (e) { console.error('inloggning', e); r = { no: 'Something went wrong. Try again.' }; } if (r.no) { no(r.no); return; } if (ws.readyState !== 1) return;
      for (const q of [...P.values()]) if (q.a === r.a) { q.ws.close(4002, 'other'); drop(q); } if (P.size >= MAX) { no('The city is full right now. Try again soon.'); return; }
      clearTimeout(late); const now = Date.now(); p = { id: ids++, ws, a: r.a, city: ['vegas', 'nyc', 'la'].includes(m.city) ? m.city : 'vegas', face: face(m.face), s: null, x: 0, y: 0, z: 0, hp: 1, at: now, k: 0, d: 0, said: 0, shotT: 0, heat: 0, heatT: now, by: 0, byT: 0, byG: '', deadT: 0, safe: now + 4000, fight: m.fight !== false, ride: 0, seat: 0 }; P.set(p.id, p); if (!tick) { tick = setInterval(step, RATE); tick.unref?.(); }
      send(p, { t: 'ok', id: p.id, name: r.a.name, token: r.token, r: r.receipt, n: now, tot: [r.a.k ?? 0, r.a.d ?? 0], l: [...P.values()].filter(q => q !== p && q.city === p.city).map(card) }); all(p, { t: 'join', p: card(p) }, p); console.log(`ONLINE ${P.size} inne`);
    });
    ws.on('close', () => { clearTimeout(late); if (p) drop(p); });
  });
  function drop(p) { if (P.get(p.id) !== p) return; P.delete(p.id); empty(p); all(p, { t: 'left', id: p.id }); console.log(`ONLINE ${P.size} inne`); if (!P.size && tick) { clearInterval(tick); tick = null; } }
  const host = s => { try { return new URL(s).host; } catch { return ''; } };
  return { acc, players: P, close() { if (tick) clearInterval(tick); acc.flush(); for (const p of P.values()) p.ws.terminate(); wss.close(); },
    /** Kopplas till http-serverns "upgrade". Bara vår egen sida får ansluta. */
    upgrade(req, sock, head) { if ((req.url ?? '').split('?')[0] !== '/net') return false; const from = req.headers.origin; if (from && host(from) !== (req.headers['x-forwarded-host'] ?? req.headers.host)) { sock.write('HTTP/1.1 403 Forbidden\r\n\r\n'); sock.destroy(); return true; } wss.handleUpgrade(req, sock, head, ws => wss.emit('connection', ws, req)); return true; } };
}

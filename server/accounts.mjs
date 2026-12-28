/** Konton: namn och lösenord. Lösenordet sparas aldrig, bara ett avtryck av det (scrypt). Ligger i en fil i DATA_DIR. */
import { createHmac, randomBytes, scrypt, timingSafeEqual } from 'node:crypto'; import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url)), DAY = 864e5, b64 = s => Buffer.from(s).toString('base64url');
const print = (pw, salt) => new Promise((ok, no) => scrypt(pw.normalize('NFKC'), salt, 32, { N: 16384, r: 8, p: 1 }, (e, k) => e ? no(e) : ok(k)));
const same = (a, b) => a.length === b.length && timingSafeEqual(a, b);
export const NAME = /^[A-Za-z0-9][A-Za-z0-9_ -]{1,14}[A-Za-z0-9]$/;
export class Accounts {
  constructor(dir = process.env.DATA_DIR || process.env.RAILWAY_VOLUME_MOUNT_PATH || join(here, 'data')) {
    this.dir = dir; this.all = new Map(); this.timer = null; try { mkdirSync(dir, { recursive: true }); } catch { /* skrivskyddad disk: konton lever tills servern startas om */ }
    try { for (const a of JSON.parse(readFileSync(join(dir, 'accounts.json'), 'utf8'))) this.all.set(a.name.toLowerCase(), a); } catch (e) { if (existsSync(join(dir, 'accounts.json'))) console.error('Kontofilen gick inte att läsa:', e.message); }
    this.key = process.env.NET_SECRET || this.secret();
  }
  secret() { const f = join(this.dir, 'secret'); try { return readFileSync(f, 'utf8'); } catch { const s = randomBytes(32).toString('hex'); try { writeFileSync(f, s, { mode: 0o600 }); } catch { /* gäller tills servern startas om */ } return s; } }
  save() { if (this.timer) return; this.timer = setTimeout(() => { this.timer = null; this.flush(); }, 800); this.timer.unref?.(); }
  flush() { try { const f = join(this.dir, 'accounts.json'); writeFileSync(f + '.ny', JSON.stringify([...this.all.values()]), { mode: 0o600 }); renameSync(f + '.ny', f); } catch (e) { console.error('Konton sparades inte:', e.message); } }
  sign(kind, s) { return createHmac('sha256', this.key).update(kind + ':' + s).digest('base64url'); }
  seal(kind, o) { const s = b64(JSON.stringify(o)); return s + '.' + this.sign(kind, s); }
  open(kind, t) { if (typeof t !== 'string' || t.length > 2000) return null; const [s, m] = t.split('.'); if (!s || !m || !same(Buffer.from(m), Buffer.from(this.sign(kind, s)))) return null; try { return JSON.parse(Buffer.from(s, 'base64url').toString()); } catch { return null; } }
  /** Kvitto som spelarens webbläsare sparar. Skulle servern tappa sin lista (ny installation utan fast disk) läggs kontot tillbaka när spelaren kommer. */
  receipt(a) { return this.seal('kvitto', { name: a.name, salt: a.salt, hash: a.hash, made: a.made, k: a.k, d: a.d }); }
  token(a) { return this.seal('in', { n: a.name.toLowerCase(), h: a.hash.slice(0, 12), t: Date.now() + 60 * DAY }); }
  restore(r, name) { const o = this.open('kvitto', r); if (!o || typeof o.name !== 'string' || (name && o.name.toLowerCase() !== name)) return; const k = o.name.toLowerCase(); if (!this.all.has(k)) { this.all.set(k, o); this.save(); } }
  out(a) { return { a, token: this.token(a), receipt: this.receipt(a) }; }
  async make(name, pw) {
    name = String(name ?? '').trim().replace(/\s+/g, ' '); pw = String(pw ?? ''); if (!NAME.test(name)) return { no: 'Names are 3 to 16 letters or numbers.' }; if (pw.length < 6 || pw.length > 100) return { no: 'The password needs at least 6 characters.' }; const k = name.toLowerCase(); if (this.all.has(k)) return { no: 'That name is taken.' };
    const salt = randomBytes(16).toString('hex'), hash = (await print(pw, salt)).toString('hex'); if (this.all.has(k)) return { no: 'That name is taken.' }; const a = { name, salt, hash, made: Date.now(), k: 0, d: 0 }; this.all.set(k, a); this.save(); return this.out(a);
  }
  async login(name, pw, r) { const k = String(name ?? '').trim().replace(/\s+/g, ' ').toLowerCase(); if (r) this.restore(r, k); const a = this.all.get(k), h = await print(String(pw ?? '').slice(0, 100), a?.salt ?? '0'.repeat(32)); if (!a || !same(h, Buffer.from(a.hash, 'hex'))) return { no: 'Wrong name or password.' }; return this.out(a); }
  resume(t, r) { const o = this.open('in', t); if (!o || o.t < Date.now()) return { no: 'Please log in again.' }; if (r) this.restore(r, o.n); const a = this.all.get(o.n); if (!a || a.hash.slice(0, 12) !== o.h) return { no: 'Please log in again.' }; return this.out(a); }
}

/** Filer från vår egen server hämtas om när nätet hackar eller servern startar om (ny version). Annars kunde en enda missad fil stoppa starten eller ge hål i världen. */
/** Provar f några gånger innan felet släpps igenom. */
export async function stubborn<T>(f: () => Promise<T>, tries = 6): Promise<T> { for (let i = 1; ; i++) { try { return await f(); } catch (e) { if (i >= tries) throw e; } await new Promise(r => setTimeout(r, 250 * 2 ** i)); } }
const real = globalThis.fetch?.bind(globalThis), TRIES = 6;
if (typeof window !== 'undefined' && real) window.fetch = async (u: RequestInfo | URL, o?: RequestInit): Promise<Response> => {
  const url = typeof u === 'string' ? u : u instanceof URL ? u.href : u.url, method = o?.method ?? (u instanceof Request ? u.method : 'GET');
  if (method !== 'GET' || !(url.startsWith('/') && !url.startsWith('//') || url.startsWith(location.origin + '/'))) return real(u, o);
  for (let i = 1; ; i++) {
    try { const r = await real(u, o); if (r.status < 500 && r.status !== 429 || i >= TRIES) return r; } catch (e) { if (i >= TRIES || (e as Error).name === 'AbortError' || (e as Error).name === 'TimeoutError') throw e; }
    await new Promise(r => setTimeout(r, 250 * 2 ** i));
  }
};

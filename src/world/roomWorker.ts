/** Bygger hotellobbyer, butiker, rum och hem i bakgrunden så att spelet inte hackar när man närmar sig en dörr. */
import { bakePlan, buffersOf } from './roombake'; import { makePlan, type Ask } from './roomplan';
self.onmessage = (e: MessageEvent<{ id: number; q: Ask }>) => { const { id, q } = e.data; try { const o = bakePlan(makePlan(q)); (self as unknown as Worker).postMessage({ id, o }, [...new Set(buffersOf(o))]); } catch (err) { (self as unknown as Worker).postMessage({ id, error: String((err as Error).stack ?? err) }); } };

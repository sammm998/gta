import type { IncomingMessage } from 'node:http'; import type { Duplex } from 'node:stream';
export interface Net { upgrade(req: IncomingMessage, sock: Duplex, head: Buffer): boolean; close(): void; players: Map<number, unknown>; acc: unknown }
export function net(o?: { dir?: string }): Net;

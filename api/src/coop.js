// Co-Op rooms for many players, and Duel rooms for two: one Durable Object per room code.
//
// Everyone connects here over a WebSocket, so nobody depends on the host's network or phone. The room keeps
// who is in, what was found and by whom, and the clock. It may be put to sleep between messages (WebSocket
// hibernation), so everything that matters is in storage and each socket carries its player id.
//
// Browser -> room                               Room -> browser
//   hi      {key, name, create?}                  state   everything (on joining, starting, playing again)
//   found   {i: [index, ...]}                     join / name / on   a player arrived, was renamed, came or went
//   start, finish, again          (host)          found   {p, i}     who found what
//   pause   {on}, lock {on}       (host)          pause, lock, host  changes of those
//   kick    {p}                   (host)          end     {ms}       the game is over
//   name    {name}                                err     {e}        not_found, taken, full, locked, kicked, replaced
//
// Duel rooms (create.mode and hi.mode are 'duel'): player 1 made the room, player 2 joined. The game starts when both
// are here and its clock only runs while both are. Either may pause; both must finish. Everyone gets a new state
// whenever someone comes or goes. state.mine is what this player named, including what the other claimed first.
//   finish  {}                                    finish  {p}        this player wants to end
//
// "ping" is answered with "pong" without waking the room.

import { cleanName } from './names.js';

export const CODE_RE = /^[A-HJ-NP-Z2-9]{6}$/;
const KEY_RE = /^[a-f0-9-]{16,40}$/;
const ORDERS = ['dex-gens', 'dex', 'random'];
const MAX_TIMER_MS = 12 * 3600 * 1000;
const MAX_POKEMON = 1100;
const HOST_AWAY_MS = 30 * 1000;          // then another player becomes the host
const EMPTY_ROOM_MS = 30 * 60 * 1000;    // an empty room is deleted after this
const MAX_AGE_MS = 24 * 3600 * 1000;
const DUEL_SILENT_MS = 75 * 1000;        // a Duel player who stopped pinging (phone asleep, network gone) is away
const HELLO_MS = 10 * 1000;              // a socket that does not introduce itself is closed
const SEATS_PER_PLAYER = 4;              // people may leave and others take their place, within reason

export class CoopRoom {
  constructor(ctx, env) {
    this.ctx = ctx;
    this.env = env;
    this.max = Math.max(2, Math.min(100, Number(env.COOP_MAX_PLAYERS) || 20));
    this.budget = new Map();
    ctx.blockConcurrencyWhile(async () => { this.room = (await ctx.storage.get('room')) || null; });
    if (typeof WebSocketRequestResponsePair !== 'undefined') {
      ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('ping', 'pong'));
    }
  }

  // The worker has already checked the origin, the code and (for a new room) the rate limit
  async fetch(request) {
    const pair = new WebSocketPair();
    const mayCreate = request.headers.get('X-Room-New') === '1';
    this.ctx.acceptWebSocket(pair[1]);
    pair[1].serializeAttachment({ p: 0, mayCreate, at: Date.now() });
    await this.plan();
    return new Response(null, { status: 101, webSocket: pair[0] });
  }

  // ── Sockets ──

  sockets() {
    const out = [];
    for (const ws of this.ctx.getWebSockets()) {
      const a = ws.deserializeAttachment();
      if (a && a.p && !a.gone) out.push([a.p, ws]);
    }
    return out;
  }
  duel() { return !!this.room && this.room.set.mode === 'duel'; }
  cap() { return this.duel() ? 2 : this.max; }
  online() { return new Set(this.sockets().map(s => s[0])); }
  send(ws, msg) { try { ws.send(JSON.stringify(msg)); } catch (e) { /* closing */ } }
  all(msg, except) {
    const text = JSON.stringify(msg);
    for (const [, ws] of this.sockets()) if (ws !== except) try { ws.send(text); } catch (e) { /* closing */ }
  }
  // Say why, then close. The player no longer counts as present.
  drop(ws, reason) {
    this.send(ws, { t: 'err', e: reason });
    const a = ws.deserializeAttachment() || {};
    ws.serializeAttachment(Object.assign(a, { gone: 1 }));
    try { ws.close(4000, reason); } catch (e) { /* already closed */ }
  }

  async webSocketMessage(ws, text) {
    const a = ws.deserializeAttachment();
    if (!a || a.gone || typeof text !== 'string' || text.length > 2000) return;
    if (text === 'ping') { ws.send('pong'); return; }
    let m;
    try { m = JSON.parse(text); } catch (e) { return; }
    if (!m || typeof m !== 'object') return;
    if (!a.p) { if (m.t === 'hi') await this.hello(ws, a, m); return; }
    const r = this.room, me = r && r.players[a.p];
    if (!me) return;
    if (!this.allow(a.p, m.t === 'found' && Array.isArray(m.i) ? Math.max(1, m.i.length) : 1)) return;
    const host = r.host === a.p;

    if (m.t === 'found') return this.found(ws, a.p, m.i);
    if (m.t === 'name') {
      const name = cleanName(m.name);
      if (name === me.name) return;
      me.name = name;
      await this.save();
      this.all({ t: 'name', p: a.p, name });
      return;
    }
    const now = Date.now();
    if (this.duel()) return this.duelAction(a.p, m, now);
    if (!host) return;
    if (m.t === 'start' && r.phase === 'lobby') {
      r.phase = 'play'; r.ms = 0; r.since = now; r.paused = false;
      await this.save();
      this.everyState();
    } else if (m.t === 'again' && r.phase === 'end') {
      r.phase = 'lobby'; r.game++; r.found = []; r.ms = 0; r.since = 0; r.paused = false;
      r.seed = randomSeed();
      for (const p of Object.values(r.players)) p.n = 0;
      await this.save();
      this.everyState();
    } else if (m.t === 'pause' && r.phase === 'play' && !!m.on !== r.paused) {
      r.ms = this.elapsed(now); r.paused = !!m.on; r.since = r.paused ? 0 : now;
      await this.save();
      this.all({ t: 'pause', on: r.paused, ms: r.ms });
    } else if (m.t === 'lock' && !!m.on !== r.locked) {
      r.locked = !!m.on;
      await this.save();
      this.all({ t: 'lock', on: r.locked });
    } else if (m.t === 'finish' && r.phase === 'play') {
      await this.end(now);
    } else if (m.t === 'kick' && r.players[m.p] && m.p !== a.p) {
      r.players[m.p].out = 1;
      await this.save();
      for (const [p, sock] of this.sockets()) if (p === m.p) this.drop(sock, 'kicked');
      this.all({ t: 'on', p: m.p, on: false, out: 1 });
    }
  }

  async webSocketClose(ws) { await this.left(ws); }
  async webSocketError(ws) { await this.left(ws); }
  async left(ws) {
    const a = ws.deserializeAttachment();
    if (!a || a.gone) return;
    ws.serializeAttachment(Object.assign(a, { gone: 1 }));
    try { ws.close(1000); } catch (e) { /* already closed */ }
    if (!a.p || !this.room) return;
    if (!this.online().has(a.p) && this.duel()) {
      this.duelClock(Date.now());
      this.everyState();
    } else if (!this.online().has(a.p)) {
      this.all({ t: 'on', p: a.p, on: false });
      if (a.p === this.room.host) this.room.hostGone = Date.now();
    }
    if (!this.online().size) this.room.emptyAt = Date.now();
    await this.save();
  }

  // ── Joining ──

  async hello(ws, a, m) {
    if (typeof m.key !== 'string' || !KEY_RE.test(m.key)) return this.drop(ws, 'bad_key');
    const now = Date.now();
    let r = this.room;
    if (r && now - r.made > MAX_AGE_MS && !this.online().size) r = this.room = null;

    if (m.create) {
      const st = settings(m.create);
      if (!a.mayCreate || !st) return this.drop(ws, 'bad_room');
      // The same browser asking again (its first answer was lost) simply gets its room
      if (r && r.players[1].key !== m.key) return this.drop(ws, 'taken');
      if (!r) {
        r = this.room = { made: now, game: 1, set: st, phase: 'lobby', host: 1, hostGone: 0, emptyAt: 0, locked: false,
          seed: randomSeed(), ms: 0, since: 0, paused: false, found: [], next: 1, players: {} };
        if (st.mode === 'duel') r.players[1] = { key: m.key, name: '', n: 0, mine: [] };
      }
    }
    if (!r || (r.set.mode || 'coop') !== (m.mode || 'coop')) return this.drop(ws, 'not_found');
    if (r.set.mode === 'duel') return this.duelHello(ws, m, now);

    let id = Number(Object.keys(r.players).find(p => r.players[p].key === m.key)) || 0;
    const online = this.online();
    if (id && r.players[id].out) return this.drop(ws, 'kicked');
    if (!id || !online.has(id)) {
      if (online.size >= this.max) return this.drop(ws, 'full');
      if (!id && r.locked) return this.drop(ws, 'locked');
      if (!id && r.next > this.max * SEATS_PER_PLAYER) return this.drop(ws, 'full');
    }
    const fresh = !id;
    if (fresh) {
      id = r.next++;
      r.players[id] = { key: m.key, name: cleanName(m.name), n: 0 };
    } else {
      // The same player in a second tab, or back before the old connection was noticed as dead
      for (const [p, old] of this.sockets()) if (p === id) this.drop(old, 'replaced');
    }
    ws.serializeAttachment({ p: id });
    r.emptyAt = 0;
    if (id === r.host) r.hostGone = 0;
    await this.save();
    this.send(ws, this.state(id));
    if (fresh) this.all({ t: 'join', p: id, name: r.players[id].name }, ws);
    else if (!online.has(id)) this.all({ t: 'on', p: id, on: true }, ws);
  }

  state(you) {
    const r = this.room, on = this.online();
    return { t: 'state', you, game: r.game, set: r.set, seed: r.seed, phase: r.phase, host: r.host, locked: r.locked, max: this.cap(),
      ms: this.elapsed(Date.now()), paused: r.paused, found: r.found,
      ...(this.duel() ? { mine: r.players[you].mine, fin: Object.keys(r.players).filter(p => r.players[p].fin).map(Number) } : {}),
      players: Object.entries(r.players).filter(([, p]) => !p.out).map(([id, p]) => ({ p: +id, name: p.name, n: p.n, on: on.has(+id) })) };
  }
  everyState() { for (const [p, ws] of this.sockets()) this.send(ws, this.state(p)); }

  // ── Duel ──

  // Two seats: the maker's and one more. Whoever has the link may take the second seat while it is empty, so a
  // friend can move from an in-app browser to their real one.
  async duelHello(ws, m, now) {
    const r = this.room, online = this.online();
    let id = Number(Object.keys(r.players).find(p => r.players[p].key === m.key)) || 0;
    if (!id) {
      if (r.players[2] && (online.has(2) || r.phase === 'end')) return this.drop(ws, 'full');
      id = 2;
      if (r.players[2]) r.players[2].key = m.key;
      else r.players[2] = { key: m.key, name: '', n: 0, mine: [] };
    }
    for (const [p, old] of this.sockets()) if (p === id) this.drop(old, 'replaced');
    ws.serializeAttachment({ p: id, at: now });
    r.emptyAt = 0;
    this.duelClock(now);
    await this.save();
    this.everyState();
  }
  // Start once both are here; from then on time only passes while both are here and nobody paused
  duelClock(now) {
    const r = this.room, online = this.online(), both = online.has(1) && online.has(2);
    if (r.phase === 'lobby' && both) { r.phase = 'play'; r.ms = 0; r.since = now; r.paused = false; return; }
    if (r.phase !== 'play') return;
    const run = both && !r.paused;
    if (run && !r.since) r.since = now;
    else if (!run && r.since) { r.ms = this.elapsed(now); r.since = 0; }
  }
  async duelAction(id, m, now) {
    const r = this.room;
    if (r.phase !== 'play') return;
    if (m.t === 'pause' && !!m.on !== r.paused) {
      r.paused = !!m.on;
      this.duelClock(now);
      await this.save();
      this.all({ t: 'pause', on: r.paused, ms: this.elapsed(now) });
    } else if (m.t === 'finish' && !r.players[id].fin) {
      r.players[id].fin = 1;
      await this.save();
      this.all({ t: 'finish', p: id });
      if (Object.values(r.players).every(p => p.fin)) await this.end(now);
    }
  }
  heardAt(ws, a) {
    const t = this.ctx.getWebSocketAutoResponseTimestamp(ws);
    return Math.max(a.at || 0, t ? t.getTime() : 0);
  }

  // ── The game ──

  elapsed(now) { const r = this.room; return r.ms + (r.since ? now - r.since : 0); }

  // found holds [index, player] pairs. The first to name a Pokémon gets it.
  async found(ws, id, list) {
    const r = this.room;
    if (!Array.isArray(list) || list.length > 60 || (r.phase !== 'play')) return;
    if (!this.have) this.have = new Set(r.found.map(f => f[0]));
    if (this.haveGame !== r.game) { this.have = new Set(r.found.map(f => f[0])); this.haveGame = r.game; }
    const fresh = [], mine = this.duel() ? new Set(r.players[id].mine) : null, had = mine && mine.size;
    for (const i of list) {
      if (!Number.isInteger(i) || i < 0 || i >= r.set.total) continue;
      if (mine) mine.add(i);
      if (this.have.has(i)) continue;
      this.have.add(i);
      r.found.push([i, id]);
      fresh.push(i);
    }
    if (mine && mine.size > had) r.players[id].mine = [...mine];
    if (!fresh.length) { if (mine && mine.size > had) await this.save(); return; }
    r.players[id].n += fresh.length;
    await this.save();
    // The finder gets it too: that confirms it and settles ties
    this.all({ t: 'found', p: id, i: fresh });
    if (!mine && r.found.length >= r.set.total) await this.end(Date.now());
  }

  async end(now) {
    const r = this.room;
    r.ms = this.elapsed(now);
    if (r.set.timerMs) r.ms = Math.min(r.ms, r.set.timerMs);
    r.since = 0; r.paused = false; r.phase = 'end';
    await this.save();
    this.all({ t: 'end', ms: r.ms });
  }

  // At most 10 actions a second on average, in bursts of up to 80
  allow(id, cost) {
    const now = Date.now(), b = this.budget.get(id) || { v: 80, at: now };
    b.v = Math.min(80, b.v + (now - b.at) / 100);
    b.at = now;
    this.budget.set(id, b);
    if (b.v < cost) return false;
    b.v -= cost;
    return true;
  }

  // ── Storage and the one alarm: time limit, missing host, silent sockets, empty room ──

  async save() {
    if (this.room) await this.ctx.storage.put('room', this.room);
    await this.plan();
  }
  async plan() {
    const r = this.room, when = [];
    for (const ws of this.ctx.getWebSockets()) {
      const a = ws.deserializeAttachment();
      if (a && !a.p && !a.gone) when.push(a.at + HELLO_MS);
    }
    if (r) {
      const n = this.online().size;
      if (r.phase === 'play' && r.since && r.set.timerMs) when.push(r.since + r.set.timerMs - r.ms);
      if (r.hostGone && n) when.push(r.hostGone + HOST_AWAY_MS);
      if (this.duel() && r.phase === 'play') {
        for (const [, ws] of this.sockets()) when.push(this.heardAt(ws, ws.deserializeAttachment()) + DUEL_SILENT_MS);
      }
      if (!n) when.push((r.emptyAt || r.made) + EMPTY_ROOM_MS);
    }
    const next = when.length ? Math.min(...when) : 0;
    if (next === this.next) return;
    this.next = next;
    if (next) await this.ctx.storage.setAlarm(next); else await this.ctx.storage.deleteAlarm();
  }
  async alarm() {
    const now = Date.now(), r = this.room;
    this.next = undefined;
    for (const ws of this.ctx.getWebSockets()) {
      const a = ws.deserializeAttachment();
      if (a && !a.p && !a.gone && now >= a.at + HELLO_MS) this.drop(ws, 'timeout');
    }
    if (!r) return this.plan();
    if (this.duel() && r.phase === 'play') {
      for (const [, ws] of this.sockets()) if (now >= this.heardAt(ws, ws.deserializeAttachment()) + DUEL_SILENT_MS) await this.left(ws);
    }
    const on = [...this.online()].sort((x, y) => x - y);
    if (!on.length && now >= (r.emptyAt || r.made) + EMPTY_ROOM_MS) {
      this.room = null;
      await this.ctx.storage.deleteAll();
      return;
    }
    if (r.phase === 'play' && r.since && r.set.timerMs && this.elapsed(now) >= r.set.timerMs) await this.end(now);
    if (r.hostGone && on.length && now >= r.hostGone + HOST_AWAY_MS) {
      r.host = on[0];
      r.hostGone = 0;
      this.all({ t: 'host', p: r.host });
    }
    await this.save();
  }
}

function randomSeed() { return Math.floor(Math.random() * 0x7fffffff); }

function settings(c) {
  const total = Number(c.total), timerMs = Number(c.timerMs) || 0;
  const gens = Array.isArray(c.gens) ? [...new Set(c.gens)].filter(g => Number.isInteger(g) && g >= 1 && g <= 10) : [];
  if (!Number.isInteger(total) || total < 1 || total > MAX_POKEMON || !gens.length || !ORDERS.includes(c.orderMode)) return null;
  if (timerMs < 0 || timerMs > MAX_TIMER_MS) return null;
  return { ...(c.mode === 'duel' ? { mode: 'duel' } : {}), total, gens, orderMode: c.orderMode, shadows: !!c.shadows, timerMs: Math.floor(timerMs) };
}

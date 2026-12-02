import { test } from 'node:test'
import assert from 'node:assert/strict'
import { fixed, pct, utc } from '../src/utils/format.ts'
import { SessionManager, ApiError } from '../src/features/auth/session.ts'
import { ControlState } from '../src/features/system/controlState.ts'
import { PassivePoll } from '../src/hooks/polling.ts'
import { decimal, instant, day } from '../src/api/decode.ts'
import { page, decision } from '../src/api/contracts.ts'
import { dashboard } from '../src/api/contracts.ts'
import { Pagination, EmptyState, ErrorNotice } from '../src/components/common.tsx'
import { renderToStaticMarkup } from 'react-dom/server'
import { createElement } from 'react'
import { readFile } from 'node:fs/promises'
import viteConfig from '../vite.config.ts'

const session = () => ({ authenticated: true, role: 'admin', csrf_token: 'A'.repeat(43), created_at:'2026-12-01T00:00:00Z', last_activity:'2026-12-01T00:00:00Z', absolute_expires_at:'2026-12-01T08:00:00Z', idle_timeout_seconds:1800, expires_in_seconds:1799.5 })
const response = (value, status = 200) => new Response(JSON.stringify(value), { status, headers: { 'Content-Type':'application/json' } })
const defer = () => { let resolve; const promise = new Promise(r => { resolve = r }); return { promise, resolve } }
const tick = () => new Promise(r => setTimeout(r, 5))

test('Decimal exact presentation and financial rounding', () => {
  assert.equal(fixed('9007199254740993.999'), '9,007,199,254,740,994.00')
  assert.equal(fixed('0E-14'), '0.00')
  assert.equal(fixed('-0.0000005',6), '-0.000001')
  assert.equal(fixed(null), 'No disponible')
  assert.equal(fixed('1e999999'), 'No disponible')
})
test('Decimal return converted to percentage exactly once, both signs', () => {
  assert.equal(pct(0.000647989145363681), '0.0648%')
  assert.equal(pct(-0.000647989145363681), '-0.0648%')
  assert.equal(pct(0), '0.0000%')
})
test('UTC dates and missing values', () => {
  assert.match(utc('2026-11-30T23:59:59Z'), /23:59:59 UTC/)
  assert.equal(day('2026-11-30'),'2026-11-30')
  assert.throws(() => day('2026-02-30'))
  assert.throws(() => instant('2026-01-01'))
  assert.equal(utc(null),'No disponible')
})
test('External values reject NaN, float money and malformed data', () => {
  for (const value of [NaN, Infinity, 5, {}, 'NaN', '']) assert.throws(() => decimal(value))
  assert.throws(() => decision({}))
  assert.deepEqual(page({items:[],limit:20,offset:0}, decision), {items:[],limit:20,offset:0})
  assert.throws(() => page({items:[],limit:-1,offset:0},decision))
})
test('Login and verified session use same-origin, no-store; logout clears state', async () => {
  const manager = new SessionManager(); const requests = []
  globalThis.fetch = async (url,init) => { requests.push([url,init]); return response(session()) }
  try {
    await manager.login('test-only')
    assert.equal(manager.getSnapshot().verification,'verified')
    assert.equal(requests[0][1].credentials,'same-origin')
    assert.equal(requests[0][1].cache,'no-store')
    await manager.logout()
    assert.equal(manager.getSnapshot().session,null)
    assert.equal(requests[1][1].body,'{}')
    assert.equal(requests[1][1].headers['X-CSRF-Token'],'A'.repeat(43))
  } finally { manager.dispose() }
})
for (const status of [401,403,429,503]) test(`Login failure ${status} cannot verify a session`, async () => {
  const manager = new SessionManager(); globalThis.fetch = async () => response({},status)
  try { await manager.login('test-only'); assert.equal(manager.getSnapshot().session,null); assert.equal(manager.getSnapshot().verification,'signed-out'); assert.ok(manager.getSnapshot().message) } finally { manager.dispose() }
})
test('Backend unavailable hides financial UI and never verifies session', async () => {
  const manager = new SessionManager(); globalThis.fetch = async () => { throw new TypeError('offline') }
  try { await manager.verify(); assert.equal(manager.getSnapshot().verification,'unavailable'); assert.equal(manager.getSnapshot().session,null) } finally { manager.dispose() }
})
test('Initial unsigned verification permits a subsequent login', async () => {
  const manager = new SessionManager(); globalThis.fetch = async () => response({},401)
  await manager.verify(); assert.equal(manager.getSnapshot().verification,'signed-out')
  globalThis.fetch = async () => response(session()); await manager.login('test-only')
  assert.equal(manager.getSnapshot().verification,'verified'); manager.dispose()
})
test('401 invalidates CSRF and aborts concurrent financial requests; late success is rejected', async () => {
  const manager = new SessionManager(); globalThis.fetch = async () => response(session()); await manager.login('test-only')
  const late = defer(); let pendingSignal
  globalThis.fetch = async (url,init) => { if (url.endsWith('dashboard')) { pendingSignal = init.signal; return late.promise } return response({},401) }
  const pending = manager.request('dashboard', v => v)
  const rejected = assert.rejects(pending)
  try {
    await assert.rejects(manager.request('orders',v => v), error => error instanceof ApiError && error.status === 401)
    assert.equal(manager.getSnapshot().session,null)
    assert.ok(pendingSignal.aborted)
    late.resolve(response({cash:'1'})); await rejected
    assert.equal(manager.getSnapshot().verification,'signed-out')
  } finally { manager.dispose() }
})
test('Late session verification cannot restore an invalidated session', async () => {
  const manager = new SessionManager(); const pending = defer(); globalThis.fetch = () => pending.promise
  const verify = manager.verify(); manager.invalidate(); pending.resolve(response(session())); await verify
  assert.equal(manager.getSnapshot().session,null); manager.dispose()
})
test('Focus revalidation cancels checks made before return', async () => {
  const manager = new SessionManager(); const old = defer(); let calls = 0
  globalThis.fetch = async () => ++calls === 1 ? old.promise : response({},401)
  const previous = manager.verify(); await manager.verify(true); old.resolve(response(session())); await previous
  assert.equal(manager.getSnapshot().session,null); manager.dispose()
})
test('Authenticated POST has strict empty body; errors are never retried automatically', async () => {
  const manager = new SessionManager(); globalThis.fetch = async () => response(session()); await manager.login('test-only')
  let calls = 0
  globalThis.fetch = async (_url,init) => { calls++; assert.equal(init.body,'{}'); assert.equal(init.headers['Content-Type'],'application/json'); assert.ok(init.headers['X-CSRF-Token']); return response({},503) }
  await assert.rejects(manager.request('agent/start',v=>v,{method:'POST',body:'{}'}))
  assert.equal(calls,1); manager.dispose()
})
for (const status of [403,429,503]) test(`Authenticated ${status} preserves session and reports rejection`, async () => {
  const manager = new SessionManager(); globalThis.fetch = async () => response(session()); await manager.login('test-only')
  globalThis.fetch = async () => response({},status)
  await assert.rejects(manager.request('dashboard',v=>v),error=>error instanceof ApiError && error.status===status)
  assert.equal(manager.getSnapshot().verification,'verified'); manager.dispose()
})
test('STOP and PAUSE remain available during START; older generations cannot overwrite STOP', () => {
  const controls = new ControlState(); const start = controls.begin('start'); const pause = controls.begin('pause'); assert.ok(pause); controls.finish(pause); const stop = controls.begin('stop')
  assert.ok(start); assert.ok(stop); assert.equal(controls.begin('start'),null)
  controls.accept({status:'STOPPED',generation:8},stop)
  controls.accept({status:'RUNNING',generation:7},start)
  controls.fail(start)
  assert.equal(controls.confirmed.status,'STOPPED'); assert.equal(controls.unknown,false)
})
test('Unconfirmed action requires authoritative read before manual retry', () => {
  const controls = new ControlState(); const id = controls.begin('start'); controls.fail(id); controls.finish('start')
  assert.equal(controls.begin('start'),null)
  controls.accept({status:'STOPPED',generation:1},undefined,false)
  assert.equal(controls.unknown,true)
  const read = controls.beginObservation('reconcile')
  controls.reconcile({status:'STOPPED',generation:1,preparing:false},read)
  assert.equal(controls.unknown,true) // A transient read cannot settle an unknown START.
  const stop = controls.begin('stop'); controls.accept({status:'STOPPED',generation:2},stop); controls.finish(stop)
  assert.ok(controls.begin('start'))
})
test('Polling has no overlapping reads, pauses while hidden and cancels on cleanup', async () => {
  let visible = true; let calls = 0; let signal; const pending = defer()
  const poll = new PassivePoll(async value => { calls++; signal = value; await pending.promise }, () => 5000, () => visible)
  poll.start(); void poll.refresh(); assert.equal(calls,1)
  visible = false; poll.visibility(); assert.ok(signal.aborted)
  pending.resolve(); await tick(); assert.equal(calls,1)
  visible = true; poll.visibility(); await tick(); assert.equal(calls,2)
  poll.stop(); await tick(); assert.equal(calls,2)
})
test('Pagination advances chronological pages and enforces the offset ceiling', () => {
  let offset = -1
  const props = {offset:0,size:20,total:45,busy:false,onChange:value=>{offset=value}}
  const markup = renderToStaticMarkup(createElement(Pagination,props))
  assert.match(markup,/1–20 de 45/)
  const buttons = Pagination(props).props.children.filter(child=>child.type==='button')
  assert.equal(buttons[0].props.disabled,true)
  buttons[1].props.onClick(); assert.equal(offset,20)
  const capped = Pagination({...props,offset:10000,total:20000}).props.children.filter(child=>child.type==='button')
  assert.equal(capped[1].props.disabled,true)
})
test('Empty and error states expose distinct accessible roles', () => {
  assert.match(renderToStaticMarkup(createElement(EmptyState,null,'Sin operaciones')),/role="status"/)
  assert.match(renderToStaticMarkup(createElement(ErrorNotice,null,'Consulta fallida')),/role="alert"/)
})
test('Actual controlled backend contract decodes with exact decimals and provenance', async () => {
  const raw = JSON.parse(await readFile(new URL('../../docs/evidence/dashboard-016-contract-controlled.json',import.meta.url),'utf8'))
  const value = dashboard(raw)
  assert.equal(value.provenance,'CONTROLLED_015A')
  assert.equal(value.portfolio.cash,'50000')
  assert.equal(value.latest_decision.prediction_link,'CONTEXT_PREPARED.run_id')
  assert.equal(value.counts.executions,0)
  assert.equal(value.observation.time_basis,'context_recorded_at')
})
test('Vite proxy is a bounded allowlist and excludes both LLM gateways', () => {
  const server = viteConfig.server
  assert.equal(server.host,'127.0.0.1'); assert.equal(server.port,5173); assert.equal(server.strictPort,true)
  assert.deepEqual(server.allowedHosts,['localhost'])
  const allowed = path => Object.keys(server.proxy).some(pattern=>new RegExp(pattern).test(path))
  for (const path of ['/api/v1/dashboard','/api/v1/dashboard/history/events?limit=20&offset=0','/api/v1/dashboard/decisions/00000000-0000-0000-0000-000000000001','/api/v1/orders?limit=20','/api/v1/agent/stop','/api/v1/auth/session']) assert.ok(allowed(path),path)
  for (const path of ['/api/v1/llm/propose','/api/v1/llm/diagnostic/propose','/api/v1/paper/buy','/api/v1/dashboard/history/secrets','/api/v1/dashboard/../llm/propose','/api/v1/orders/extra','/api/v1/healthcheck']) assert.equal(allowed(path),false,path)
  for (const proxy of Object.values(server.proxy)) { assert.equal(proxy.target,'http://127.0.0.1:8000'); assert.equal(proxy.changeOrigin,false) }
})

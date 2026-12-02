import { test } from 'node:test'
import assert from 'node:assert/strict'
import { ControlState } from '../src/features/system/controlState.ts'
import { ControlCoordinator } from '../src/features/system/controlCoordinator.ts'

const observation = (c,status='STOPPED',generation=3,preparing=false) => c.observe({status,generation,preparing},c.beginObservation())
const uncertainStop = c => { const id=c.begin('stop'); c.fail(id); c.finish(id); return id }
const deferred = () => { let resolve,reject; const promise=new Promise((yes,no)=>{resolve=yes;reject=no}); return {promise,resolve,reject} }
function transport() {
  const calls=[]; let verified=true
  const auth={isVerified:()=>verified,validateForControls:async()=>verified,request:(path,decode,init)=>{const d=deferred();calls.push({path,decode,init,...d});return d.promise}}
  const c=new ControlCoordinator(auth); observation(c)
  return {c,calls,revoke:()=>{verified=false;c.reset()}}
}

test('016.1 independent reproduction: late START generation 4 cannot resolve unknown STOP', () => {
  const c = new ControlState()
  c.accept({status:'STOPPED',generation:3})
  const start = c.begin('start')
  const stop = c.begin('stop')
  c.fail(stop)
  c.finish('stop')
  assert.equal(c.unknown,true)
  c.accept({status:'RUNNING',generation:4},start)
  c.finish('start')
  assert.equal(c.unknown,true)
  assert.equal(c.begin('start'),null)
})

for (const generation of [3,9]) test('Old START generation '+generation+' preserves later unknown STOP',()=>{
  const c=new ControlState(); observation(c); const start=c.begin('start'); uncertainStop(c)
  c.accept({status:'RUNNING',generation},start); c.finish(start)
  assert.equal(c.unknown,true); assert.equal(c.can('start',true),false)
})
test('Confirmed STOP fences late START success and failure',()=>{
  const c=new ControlState(); observation(c); const start=c.begin('start'); const stop=c.begin('stop')
  c.accept({status:'STOPPED',generation:5},stop);c.finish(stop)
  assert.equal(c.accept({status:'RUNNING',generation:4},start),false);c.fail(start);c.finish(start)
  assert.deepEqual(c.confirmed,{status:'STOPPED',generation:5});assert.equal(c.unknown,false)
})
test('Poll initiated before incident cannot settle or overwrite unknown STOP',()=>{
  const c=new ControlState();observation(c);const poll=c.beginObservation();uncertainStop(c)
  assert.equal(c.observe({status:'RUNNING',generation:8,preparing:false},poll),false);assert.equal(c.unknown,true)
})
test('Postincident authoritative read reconciles settled STOP with advanced generation',()=>{
  const c=new ControlState();observation(c);uncertainStop(c)
  assert.equal(c.reconcile({status:'STOPPED',generation:4,preparing:false},c.beginObservation('reconcile')),true)
  assert.equal(c.unknown,false);assert.match(c.message,/no confirma/)
})
test('Read preceding a new intention cannot reconcile its uncertainty',()=>{
  const c=new ControlState();observation(c);uncertainStop(c);const read=c.beginObservation('reconcile');uncertainStop(c)
  assert.equal(c.reconcile({status:'STOPPED',generation:8,preparing:false},read),false);assert.equal(c.unknown,true)
})
test('Transient read with pending START never settles lost STOP',()=>{
  const c=new ControlState();observation(c);const start=c.begin('start');uncertainStop(c)
  c.reconcile({status:'STOPPED',generation:5,preparing:false},c.beginObservation('reconcile'));assert.equal(c.unknown,true)
  c.finish(start)
})
test('Preparation and missing preparation evidence preserve uncertainty',()=>{
  for(const preparing of [true,undefined]){const c=new ControlState();observation(c);uncertainStop(c)
    c.reconcile({status:'STOPPED',generation:5,preparing},c.beginObservation('reconcile'));assert.equal(c.unknown,true)}
})
test('Lost START cannot be declared settled by a transient STOPPED read',()=>{
  const c=new ControlState();observation(c);const start=c.begin('start');c.fail(start);c.finish(start)
  c.reconcile({status:'STOPPED',generation:8,preparing:false},c.beginObservation('reconcile'));assert.equal(c.unknown,true)
})
test('STOP remains available during START, stale dashboard and unknown outcome',()=>{
  const c=new ControlState();observation(c);c.begin('start');assert.equal(c.can('stop',true),true)
  c.readingFailed(c.beginObservation());assert.equal(c.can('stop',true),true);uncertainStop(c);assert.equal(c.can('stop',true),true)
})
test('PAUSE available preparing or uncertain, blocked while STOP pending',()=>{
  const c=new ControlState();observation(c,'STOPPED',3,true);assert.equal(c.can('pause',true),true)
  const pause=c.begin('pause');assert.equal(c.can('pause',true),false);c.fail(pause);c.finish(pause)
  assert.equal(c.can('pause',true),true);c.begin('stop');assert.equal(c.can('pause',true),false)
})
test('START availability requires known fresh stopped or paused state',()=>{
  for(const status of ['STOPPED','PAUSED','RUNNING']){const c=new ControlState();observation(c,status);assert.equal(c.can('start',true),status!=='RUNNING')}
  const c=new ControlState();observation(c);c.readingFailed(c.beginObservation());assert.equal(c.can('start',true),false)
  observation(c,'STOPPED',4,true);assert.equal(c.can('start',true),false)
  for(const action of ['start','pause','stop'])assert.equal(c.can(action,false),false)
})
test('Equivalent STOP controls dispatch one POST while response pending',async()=>{
  const {c,calls}=transport();const one=c.send('stop');const two=c.send('stop')
  assert.equal(calls.length,1);assert.equal(c.can('pause',true),false)
  calls[0].resolve({status:'STOPPED',generation:4});await Promise.all([one,two]);assert.equal(c.unknown,false)
})
test('Ambiguous POST performs one revalidated GET and never retries POST',async()=>{
  const {c,calls}=transport();const sending=c.send('stop');calls[0].reject(new Error('transport'))
  await Promise.resolve();await Promise.resolve();await Promise.resolve()
  assert.deepEqual(calls.map(x=>x.path),['agent/stop','agent/status']);assert.equal(c.unknown,true)
  calls[1].reject(new Error('read unavailable'));await sending
  assert.equal(calls.filter(x=>x.init?.method==='POST').length,1);assert.equal(c.unknown,true);assert.match(c.readError,/STOP manual/)
})
test('View subscribers may unmount during preparation without discarding request',async()=>{
  const {c,calls}=transport();const detach=c.subscribe(()=>{});const start=c.send('start');detach()
  const view=c.subscribe(()=>{});assert.equal(c.isPending('start'),true);assert.equal(c.can('stop',true),true)
  calls[0].resolve({status:'RUNNING',generation:4});await start;view();assert.equal(c.confirmed.status,'RUNNING')
})
test('View changes preserve warning and pending request identities',()=>{
  const c=new ControlState();observation(c);const detach=c.subscribe(()=>{});uncertainStop(c);const message=c.message;detach()
  const second=c.subscribe(()=>{});assert.equal(c.unknown,true);assert.equal(c.message,message);assert.equal(c.can('stop',true),true);second()
})
test('Session revocation drops requests and rejects old response',async()=>{
  const {c,calls,revoke}=transport();const sending=c.send('start');revoke();calls[0].resolve({status:'RUNNING',generation:10});await sending
  assert.equal(c.confirmed,null);assert.equal(c.unknown,false);assert.equal(c.isPending('start'),false);assert.equal(c.can('stop',false),false)
})
test('Old session read and failure cannot contaminate a new session',()=>{
  const c=new ControlState();observation(c);const read=c.beginObservation('reconcile');const stop=c.begin('stop');c.reset();observation(c,'PAUSED',2)
  c.fail(stop);c.finish(stop);assert.equal(c.observe({status:'RUNNING',generation:99},read),false)
  assert.equal(c.confirmed.status,'PAUSED');assert.equal(c.unknown,false)
})
test('Failed read keeps persistent warning and safety controls',()=>{
  const c=new ControlState();observation(c);uncertainStop(c);const message=c.message;c.readingFailed(c.beginObservation('reconcile'))
  assert.equal(c.unknown,true);assert.equal(c.message,message);assert.equal(c.can('stop',true),true);assert.equal(c.can('pause',true),true)
})
test('Explicit manual confirmed STOP fences all older uncertain work',()=>{
  const c=new ControlState();observation(c);const start=c.begin('start');c.fail(start);c.finish(start);uncertainStop(c)
  const stop=c.begin('stop');assert.match(c.message,/Nuevo STOP manual/);c.accept({status:'STOPPED',generation:6},stop);c.finish(stop)
  assert.equal(c.unknown,false);assert.equal(c.confirmed.status,'STOPPED');assert.equal(c.can('start',true),true)
})
test('Late PAUSE cannot overwrite a newer confirmed STOP',()=>{
  const c=new ControlState();observation(c,'RUNNING');const pause=c.begin('pause');const stop=c.begin('stop')
  c.accept({status:'STOPPED',generation:5},stop);c.finish(stop);assert.equal(c.accept({status:'PAUSED',generation:4},pause),false);c.finish(pause)
  assert.equal(c.confirmed.status,'STOPPED')
})

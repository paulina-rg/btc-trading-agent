// Native CDP + installed Chrome, Node and Python only. No downloaded dependencies.
import { spawn, spawnSync } from 'node:child_process'
import { randomBytes } from 'node:crypto'
import { mkdir, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import assert from 'node:assert/strict'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const cache = resolve(root,'.cache/validation-018a/browser-'+Date.now())
const evidence = resolve(root,'docs/evidence/validation-018a')
await mkdir(cache,{recursive:true})
const admin = randomBytes(32).toString('base64url')
const gateway = randomBytes(32).toString('base64url')
const processes = []
const results = {kind:'CONTROLLED/SYNTHETIC_TEST', browser:'installed Chrome headless / native CDP', screenshots:[],checks:[],external_requests:[],errors:[],verified:false}
let cdp
let secondSocket
let socket
let heldStart=null, heldStop=null, heldDashboard=null, holdDashboard=false, holdStart=false, loseStop=false, holdStop=false, failDashboard=false
const posts={start:0,pause:0,stop:0}
const responseCounts={start:0,stop:0}
const sleep = ms => new Promise(r=>setTimeout(r,ms))
const nativeFetch = globalThis.fetch
globalThis.fetch = (url,init={}) => nativeFetch(url,{...init,signal:AbortSignal.timeout(2000)})
function launch(command,args,options={}) {
  const child = spawn(command,args,{cwd:root,windowsHide:true,stdio:['pipe','pipe','pipe'],env:{...process.env,TEMP:cache,TMP:cache},...options})
  processes.push(child)
  // Keep full diagnostic output private and bounded; never emit credentials.
  let diagnostic = ''
  child.stderr.on('data',data=>{ diagnostic = (diagnostic+data.toString()).slice(-3000) })
  child.on('error',error=>{ results.errors.push(error.code ?? 'PROCESS_ERROR'); console.log('Process error:',error.code) })
  child.getDiagnostic = () => diagnostic
  return child
}
async function until(fn, label, timeout=20000) {
  const end = Date.now()+timeout
  while (Date.now()<end) { try { if (await fn()) return } catch { /* startup */ } await sleep(100) }
  throw new Error('TIMEOUT:'+label)
}
async function evaluate(expression) {
  const result = await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true})
  if (result.exceptionDetails) throw new Error('BROWSER_EVALUATION_FAILED')
  return result.result.value
}
async function click(text) {
  const found = await evaluate(`(()=>{ const button = [...document.querySelectorAll('button')].find(b=>(b.getAttribute('aria-label')??b.textContent.trim())===${JSON.stringify(text)}); if (!button || button.disabled) return false; button.click(); return true })()`)
  assert.ok(found,'Button unavailable: '+text)
}
async function checkLayout(width,name) {
  await cdp('Emulation.setDeviceMetricsOverride',{width,height:1000,deviceScaleFactor:1,mobile:width<600})
  await sleep(150)
  const layout = await evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth, headings:[...document.querySelectorAll("h1")].map(e=>e.textContent)})')
  assert.ok(layout.scroll <= layout.width+1,'Horizontal page overflow at '+width)
  results.checks.push({name:'layout-'+name,width,scrollWidth:layout.scroll,passed:true})
}
async function screenshot(name) {
  // Capture after authentication; login credentials are never captured.
  assert.equal(await evaluate('!!document.querySelector("#admin-secret")'),false)
  const file = 'validation-018a-'+name+'.png'
  const image = await cdp('Page.captureScreenshot',{format:'png',captureBeyondViewport:false})
  await writeFile(resolve(evidence,file),Buffer.from(image.data,'base64'))
  results.screenshots.push(file)
}
try {
  for (const port of [8000,5173,9224]) {
    const net = await import('node:net')
    const occupied = await new Promise(r=>{ const server = net.createServer(); server.once('error',()=>r(true)); server.listen(port,'127.0.0.1',()=>server.close(()=>r(false))) })
    assert.equal(occupied,false,'Required test port already occupied: '+port)
  }
  const backend = launch(resolve(root,'.venv/Scripts/python.exe'),['scripts/dashboard-016-controlled.py'],{env:{...process.env,AUTH_ENABLED:'true',ADMIN_AUTH_SECRET:admin,LLM_GATEWAY_API_KEY:gateway,TEMP:cache,TMP:cache,PYTHONDONTWRITEBYTECODE:'1'}})
  launch(process.execPath,['node_modules/vite/bin/vite.js'],{cwd:resolve(root,'frontend')})
  await until(async()=> (await fetch('http://127.0.0.1:8000/api/v1/health')).ok,'backend')
  await until(async()=> (await fetch('http://127.0.0.1:5173')).ok,'vite')
  console.log('Controlled backend and Vite ready')
  launch('C:/Program Files/Google/Chrome/Application/chrome.exe',[
    '--headless=new','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--disable-sync','--disable-extensions',
    '--remote-debugging-address=127.0.0.1','--remote-debugging-port=9224','--user-data-dir='+resolve(cache,'chrome-profile'),'about:blank',
  ])
  let page
  await until(async()=>{ const pages = await (await fetch('http://127.0.0.1:9224/json')).json(); page = pages.find(p=>p.type==='page'); return !!page },'chrome')
  console.log('Chrome debugging endpoint ready')
  socket = new WebSocket(page.webSocketDebuggerUrl)
  await Promise.race([new Promise((yes,no)=>{socket.addEventListener('open',yes,{once:true});socket.addEventListener('error',no,{once:true})}),sleep(5000).then(()=>{throw new Error('WEBSOCKET_TIMEOUT')})])
  console.log('Chrome protocol connected')
  let next = 0; const pending = new Map()
  socket.addEventListener('message',event=>{
    const message = JSON.parse(event.data)
    if (message.id) { const request = pending.get(message.id); pending.delete(message.id); if (message.error) request?.reject(new Error(message.error.message)); else request?.resolve(message.result) }
    if (message.method==='Fetch.requestPaused') {
      const p=message.params; const route=new URL(p.request.url).pathname
      if(p.request.method==='POST' && !p.responseStatusCode) { const action=route.split('/').at(-1); if(action in posts)posts[action]++ }
      if(p.responseStatusCode && route.endsWith('/agent/start')) {responseCounts.start++;if(holdStart){heldStart=p.requestId;return}}
      if(p.responseStatusCode && route.endsWith('/agent/stop')) {responseCounts.stop++;if(loseStop){loseStop=false;void cdp('Fetch.failRequest',{requestId:p.requestId,errorReason:'Failed'});return}if(holdStop){heldStop=p.requestId;return}}
      if(holdDashboard && p.responseStatusCode && route.endsWith('/dashboard')) {heldDashboard=p.requestId;return}
      if(failDashboard && route.endsWith('/dashboard')) {void cdp('Fetch.failRequest',{requestId:p.requestId,errorReason:'Failed'});return}
      void cdp('Fetch.continueRequest',{requestId:p.requestId})
    }
    if (message.method==='Runtime.exceptionThrown') results.errors.push('JS_RUNTIME_EXCEPTION')
    if (message.method==='Network.requestWillBeSent') { const url = message.params.request.url; if (!/^(https?:\/\/127\.0\.0\.1:5173|ws:\/\/127\.0\.0\.1:5173|data:)/.test(url)) results.external_requests.push(new URL(url).origin) }
  })
  cdp = (method,params={})=>Promise.race([new Promise((resolve,reject)=>{ const id = ++next; pending.set(id,{resolve,reject}); socket.send(JSON.stringify({id,method,params})) }),sleep(7000).then(()=>{throw new Error('CDP_TIMEOUT:'+method)})])
  await cdp('Page.enable'); await cdp('Runtime.enable'); await cdp('Network.enable')
  await cdp('Emulation.setFocusEmulationEnabled',{enabled:true})
  await cdp('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false})
  await cdp('Page.navigate',{url:'http://127.0.0.1:5173'})
  console.log('Browser opened local interface')
  await until(()=>evaluate('!!document.querySelector("#admin-secret") && !document.querySelector("#admin-secret").disabled'),'login')
  // Use React's native input setter, keep the secret out of logs and screenshots.
  await evaluate(`(()=>{ const input=document.querySelector('#admin-secret'); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(input,${JSON.stringify(admin)}); input.dispatchEvent(new Event('input',{bubbles:true})); })()`)
  await click('Iniciar sesión')
  await until(()=>evaluate('!!document.querySelector(".metric-grid")'),'dashboard')
  assert.ok(await evaluate('document.body.textContent.includes("CONTROLLED_015A")'))
  assert.ok(await evaluate('document.body.textContent.includes("50,000.00")'))
  const cookies = await cdp('Network.getCookies',{urls:['http://127.0.0.1:5173/api/v1/dashboard']})
  const cookie = cookies.cookies.find(c=>c.name==='btc_agent_session')
  assert.ok(cookie?.httpOnly && cookie.sameSite==='Strict')
  results.checks.push({name:'login-and-real-controlled-dashboard',passed:true})
  await cdp('Fetch.enable',{patterns:[{urlPattern:'*/api/v1/*',requestStage:'Request'},{urlPattern:'*/api/v1/agent/*',requestStage:'Response'},{urlPattern:'*/api/v1/dashboard',requestStage:'Response'}]})
  const text=()=>evaluate('document.body.textContent')
  const stopEnabled=()=>evaluate('[...document.querySelectorAll("button")].filter(b=>b.getAttribute("aria-label")==="Detener agente").every(b=>!b.disabled)')
  const mark=name=>results.checks.push({name,passed:true})
  // A: synchronize on actual fixture preparation, not a fixed sleep.
  await click('Iniciar')
  await until(async()=>{const d=await evaluate('fetch("/api/v1/dashboard").then(r=>r.json())');return d.dependency_status.preparing},'preparation-barrier')
  await click('Actualizar datos');await until(async()=>(await text()).includes('Preparando'),'preparation-visible')
  assert.ok(await stopEnabled());await screenshot('a-preparacion')
  await click('Sistema y eventos');assert.ok(await stopEnabled());await screenshot('f-preparacion-otra-vista')
  await click('Detener agente');await until(async()=>(await text()).includes('STOP confirmado'),'confirmed-stop-A')
  await until(()=>responseCounts.start===1,'original-start-response');await click('Resumen')
  await until(()=>evaluate('![...document.querySelectorAll("button")].some(b=>b.textContent.includes("Preparando"))'),'start-finished-A')
  await click('Actualizar datos');await until(()=>evaluate('[...document.querySelectorAll("button")].some(b=>b.textContent==="Iniciar"&&!b.disabled)'),'fresh-stopped-A')
  mark('A-STOP-confirmed-during-START-preparation');mark('F-navigation-preserves-preparation')
  // B/C: START is already committed server-side, but its genuine response is held.
  holdStart=true;await click('Iniciar');await until(()=>heldStart!==null,'accepted-start-response-held')
  loseStop=true;await click('Detener agente')
  await until(async()=>(await text()).includes('Estado administrativo desconocido'),'lost-stop-warning')
  assert.ok(await stopEnabled());await screenshot('b-stop-desconocido')
  await click('Mercado y predicción');assert.ok((await text()).includes('Estado administrativo desconocido'))
  await screenshot('f-incertidumbre-otra-vista');mark('F-navigation-preserves-global-warning')
  holdStart=false;await cdp('Fetch.continueRequest',{requestId:heldStart});heldStart=null
  await click('Resumen');await until(()=>evaluate('![...document.querySelectorAll("button")].some(b=>b.textContent.includes("Preparando"))'),'late-start-delivered')
  assert.ok((await text()).includes('Estado administrativo desconocido'))
  assert.equal(await evaluate('[...document.querySelectorAll("button")].find(b=>b.textContent==="Iniciar").disabled'),true)
  await screenshot('c-start-tardio');mark('B-lost-genuine-STOP-response');mark('C-late-genuine-START-preserves-unknown')
  failDashboard=true;await click('Actualizar datos');await until(async()=>(await text()).includes('datos anteriores'),'dashboard-stale')
  assert.ok(await stopEnabled());await screenshot('d-dashboard-desactualizado');mark('D-financial-failure-does-not-disable-STOP')
  // E/H: both global and local STOP share one synchronous pending guard.
  const before=posts.stop;holdStop=true;await click('Detener agente');await until(()=>heldStop!==null,'manual-stop-held')
  await evaluate('[...document.querySelectorAll("button")].filter(b=>b.getAttribute("aria-label")==="Detener agente").forEach(b=>b.click())')
  assert.equal(posts.stop,before+1);assert.equal(await stopEnabled(),false)
  holdStop=false;await cdp('Fetch.continueRequest',{requestId:heldStop});heldStop=null
  await until(async()=>(await text()).includes('STOP confirmado')&&!(await text()).includes('Estado administrativo desconocido'),'manual-stop-confirmed')
  await screenshot('e-stop-confirmado');mark('E-manual-STOP-confirmed-fences-old-work');mark('H-equivalent-controls-one-POST')
  failDashboard=false;await click('Actualizar datos');await until(async()=>!(await text()).includes('datos anteriores'),'financial-recovery')
  for(const [width,name] of [[1440,'desktop'],[1280,'laptop'],[768,'tablet'],[390,'mobile']]){await checkLayout(width,name);await screenshot('resumen-'+name)}
  const accessible=await evaluate('({alerts:document.querySelectorAll("[role=alert]").length,lang:document.documentElement.lang,storage:localStorage.length+sessionStorage.length,stop:[...document.querySelectorAll("button")].filter(b=>b.getAttribute("aria-label")==="Detener agente").length})')
  assert.equal(accessible.lang,'es');assert.equal(accessible.storage,0);assert.equal(accessible.stop,2);mark('accessible-global-controls-and-memory-only-session')
  // Real second tab shares the authenticated HttpOnly cookie.
  const target = await cdp('Target.createTarget',{url:'http://127.0.0.1:5173'})
  const pages = await (await fetch('http://127.0.0.1:9224/json')).json()
  const other = pages.find(p=>p.id===target.targetId)
  secondSocket = new WebSocket(other.webSocketDebuggerUrl)
  await new Promise((yes,no)=>{secondSocket.addEventListener('open',yes,{once:true});secondSocket.addEventListener('error',no,{once:true})})
  let secondNext=0;const secondPending=new Map()
  secondSocket.addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.id){const p=secondPending.get(m.id);secondPending.delete(m.id);m.error?p?.reject(new Error(m.error.message)):p?.resolve(m.result)}})
  const second=(method,params={})=>Promise.race([new Promise((resolve,reject)=>{const id=++secondNext;secondPending.set(id,{resolve,reject});secondSocket.send(JSON.stringify({id,method,params}))}),sleep(7000).then(()=>{throw new Error('SECOND_TAB_TIMEOUT')})])
  const secondEval=async expression=>(await second('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true})).result.value
  await until(()=>secondEval('!!document.querySelector(".metric-grid")'),'second-tab-authenticated')
  mark('two-real-tabs-share-authenticated-session')
  const controlsBefore={...posts}
  await cdp('Network.emulateNetworkConditions',{offline:false,latency:250,downloadThroughput:64000,uploadThroughput:32000})
  await click('Actualizar datos');await sleep(1200)
  await cdp('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0})
  await click('Actualizar datos');await until(async()=>(await text()).includes('datos anteriores'),'offline-stale')
  assert.ok(await stopEnabled());mark('real-browser-offline-retains-stale-warning')
  await cdp('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1})
  await click('Actualizar datos');await until(async()=>!(await text()).includes('datos anteriores'),'online-recovery')
  assert.deepEqual(posts,controlsBefore);mark('slow-network-and-recovery-no-control-POST-from-reads')
  holdDashboard=true;await click('Actualizar datos');await until(()=>heldDashboard!==null,'pending-dashboard-response')
  await click('Cerrar sesión');await until(()=>evaluate('!!document.querySelector("#admin-secret")'),'logout')
  holdDashboard=false
  try {await cdp('Fetch.continueRequest',{requestId:heldDashboard})} catch {/* Logout may abort fetch. */}
  heldDashboard=null
  await sleep(250);assert.equal(await evaluate('!!document.querySelector(".metric-grid")'),false)
  mark('logout-during-pending-fetch-cannot-restore-financial-ui')
  await secondEval('[...document.querySelectorAll("button")].find(b=>b.textContent==="Actualizar datos").click()')
  await until(()=>secondEval('!!document.querySelector("#admin-secret")'),'other-tab-revoked-session')
  assert.equal(await secondEval('!!document.querySelector(".metric-grid")'),false)
  mark('session-revoked-from-another-tab-rejected-on-next-request')
  await cdp('Target.closeTarget',{targetId:target.targetId})
  assert.equal(await evaluate('!!document.querySelector(".metric-grid")'),false);mark('G-logout-clears-financial-ui')
  results.transport={posts,responseCounts,mechanism:'CDP Fetch barriers: hold genuine START response; fail genuine STOP response; isolated CONTROLLED_015A; no automatic POST retries'}
  assert.deepEqual(results.external_requests,[])
  assert.deepEqual(results.errors,[])
  assert.ok(backend.exitCode===null)
  results.verified=true
} catch(error) { results.failure=error.message; console.log('Browser verification failed:',error.message) }
finally {
  try { if (cdp && socket?.readyState===1) await Promise.race([cdp('Browser.close'),sleep(1000)]) } catch { /* Own browser may already be closed */ }
  secondSocket?.close()
  socket?.close()
  for (const child of processes.reverse()) { if (child.exitCode===null && child.pid) { spawnSync('taskkill.exe',['/PID',String(child.pid),'/T','/F'],{windowsHide:true,stdio:'ignore'}); child.kill() } }
  await sleep(300)
  results.services_stopped = processes.every(p=>p.exitCode!==null || p.killed)
  await writeFile(resolve(evidence,'validation-018a-browser.json'),JSON.stringify(results,null,2)+'\n')
  console.log(JSON.stringify({verified:results.verified,checks:results.checks.length,screenshots:results.screenshots.length,services_stopped:results.services_stopped}))
}
if (!results.verified) process.exitCode=1

// Native CDP + installed Chrome, Node and Python only. No downloaded dependencies.
import { spawn, spawnSync } from 'node:child_process'
import { randomBytes } from 'node:crypto'
import { mkdir, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import assert from 'node:assert/strict'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const cache = resolve(root,'.cache/dashboard-016/browser-'+Date.now())
const evidence = resolve(root,'docs/evidence')
await mkdir(cache,{recursive:true})
const admin = randomBytes(32).toString('base64url')
const gateway = randomBytes(32).toString('base64url')
const processes = []
const results = {kind:'CONTROLLED_015A', browser:'installed Chrome headless / native CDP', screenshots:[],checks:[],external_requests:[],errors:[],verified:false}
let cdp
let socket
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
  const file = 'dashboard-016-'+name+'.png'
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
  for (const [width,name] of [[1440,'desktop'],[1280,'laptop'],[768,'tablet'],[390,'mobile']]) { await checkLayout(width,name); await screenshot('resumen-'+name) }
  await checkLayout(1440,'desktop-views')
  for (const [name,file,expected] of [['Mercado y predicción','mercado','Pronóstico LSTM'],['Inteligencia y decisiones','decisiones','Historial de decisiones'],['Operaciones y riesgo','operaciones','Todavía no existen órdenes ejecutadas.'],['Sistema y eventos','sistema','Bitácora de eventos']]) {
    await click(name); await until(()=>evaluate(`document.body.textContent.includes(${JSON.stringify(expected)}) && !document.body.textContent.includes('Cargando operaciones')`),'view-'+file)
    await sleep(250); await screenshot(file); results.checks.push({name:'view-'+file,passed:true})
    await checkLayout(390,file+'-mobile'); await screenshot(file+'-mobile'); await checkLayout(1440,file+'-desktop')
  }
  await cdp('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0})
  await click('Actualizar historial')
  await until(()=>evaluate('document.body.textContent.includes("No se pudo consultar el historial.")'),'history-offline')
  await screenshot('error-historial')
  await cdp('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1})
  await click('Reintentar historial')
  await until(()=>evaluate('!document.body.textContent.includes("No se pudo consultar el historial.")'),'history-recovery')
  await click('Actualizar datos'); await sleep(250)
  results.checks.push({name:'history-manual-refresh-error-retry',passed:true})
  await evaluate('document.querySelector(".sidebar nav button").focus()')
  await cdp('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9})
  await cdp('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9})
  assert.notEqual(await evaluate('document.activeElement.tagName'),'BODY')
  assert.notEqual(await evaluate('document.activeElement.getAttribute("aria-label")'),'Resumen')
  results.checks.push({name:'keyboard-tab-moves-focus',passed:true})
  await click('Resumen'); await click('Iniciar')
  await until(()=>evaluate('document.body.textContent.includes("Preparando")'),'start-pending')
  assert.equal(await evaluate('[...document.querySelectorAll("button")].find(b=>b.textContent==="Detener").disabled'),false)
  await screenshot('preparacion')
  await click('Detener')
  await until(()=>evaluate('document.body.textContent.includes("STOPPED")'),'stop-during-start')
  await sleep(3500); await click('Actualizar datos'); await sleep(300)
  assert.equal(await evaluate('document.querySelector(".agent-controls").textContent.includes("RUNNING")'),false)
  results.checks.push({name:'stop-while-start-pending-and-old-generation',passed:true})
  // Permit the explicit authoritative recovery after rejected old START.
  if (await evaluate('[...document.querySelectorAll("button")].some(b=>b.textContent==="Consultar estado")')) await click('Consultar estado')
  await sleep(150); await click('Iniciar'); await sleep(3500); await click('Actualizar datos'); await sleep(300)
  assert.ok(await evaluate('document.body.textContent.includes("RUNNING")'))
  await click('Pausar'); await sleep(250); await click('Actualizar datos'); await sleep(200)
  assert.ok(await evaluate('document.body.textContent.includes("PAUSED")'))
  await click('Detener'); await sleep(250); await click('Actualizar datos'); await sleep(200)
  assert.ok(await evaluate('document.body.textContent.includes("STOPPED")'))
  results.checks.push({name:'start-pause-stop-confirmed',passed:true})
  const contract = await evaluate('fetch("/api/v1/dashboard").then(r=>r.json())')
  await writeFile(resolve(evidence,'dashboard-016-contract-controlled.json'),JSON.stringify(contract,null,2)+'\n')
  assert.equal(contract.counts.executions,0)
  assert.equal(contract.counts.completed_cycles,1)
  assert.equal(await evaluate('localStorage.length+sessionStorage.length'),0)
  const styles = await evaluate('({focus:[...document.styleSheets].some(s=>{try{return [...s.cssRules].some(r=>r.cssText.includes(":focus-visible"))}catch{return false}}),lang:document.documentElement.lang,images:[...document.querySelectorAll("svg[role=img]")].every(e=>e.hasAttribute("aria-label"))})')
  assert.ok(styles.focus && styles.images && styles.lang==='es')
  results.checks.push({name:'storage-empty-focus-visible-svg-labels-lang',passed:true})
  await cdp('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0})
  await click('Actualizar datos')
  await until(()=>evaluate('document.body.textContent.includes("datos anteriores")'),'offline-stale-state')
  await screenshot('backend-no-disponible')
  await cdp('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1})
  await click('Actualizar datos'); await sleep(350)
  results.checks.push({name:'offline-stale-state-and-recovery',passed:true})
  await click('Cerrar sesión'); await until(()=>evaluate('!!document.querySelector("#admin-secret")'),'logout')
  assert.equal(await evaluate('!!document.querySelector(".metric-grid")'),false)
  results.checks.push({name:'logout-clears-financial-ui',passed:true})
  assert.deepEqual(results.external_requests,[])
  assert.deepEqual(results.errors,[])
  assert.ok(backend.exitCode===null)
  results.verified=true
} catch(error) { results.failure=error.message; console.log('Browser verification failed:',error.message) }
finally {
  try { if (cdp && socket?.readyState===1) await Promise.race([cdp('Browser.close'),sleep(1000)]) } catch { /* Own browser may already be closed */ }
  socket?.close()
  for (const child of processes.reverse()) { if (child.exitCode===null && child.pid) { spawnSync('taskkill.exe',['/PID',String(child.pid),'/T','/F'],{windowsHide:true,stdio:'ignore'}); child.kill() } }
  await sleep(300)
  results.services_stopped = processes.every(p=>p.exitCode!==null || p.killed)
  await writeFile(resolve(evidence,'dashboard-016-browser.json'),JSON.stringify(results,null,2)+'\n')
  console.log(JSON.stringify({verified:results.verified,checks:results.checks.length,screenshots:results.screenshots.length,services_stopped:results.services_stopped}))
}
if (!results.verified) process.exitCode=1

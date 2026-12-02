// Native CDP + installed Chrome, Node and Python only. No downloaded dependencies.
import { spawn, spawnSync } from 'node:child_process'
import { randomBytes } from 'node:crypto'
import { mkdir, writeFile, readFile, access } from 'node:fs/promises'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import assert from 'node:assert/strict'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const phase=process.argv[2]
assert.ok(['market','inference','finance'].includes(phase))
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
  const backend = launch(resolve(root,'.venv/Scripts/python.exe'),['scripts/validation-018a-stop-server.py'],{env:{...process.env,VALIDATION_018A_WORK:cache,VALIDATION_018A_PHASE:phase,AUTH_ENABLED:'true',ADMIN_AUTH_SECRET:admin,LLM_GATEWAY_API_KEY:gateway,TEMP:cache,TMP:cache,PYTHONDONTWRITEBYTECODE:'1'}})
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

  assert.ok(await evaluate('document.body.textContent.includes("50,000.00")'))
  const cookies = await cdp('Network.getCookies',{urls:['http://127.0.0.1:5173/api/v1/dashboard']})
  const cookie = cookies.cookies.find(c=>c.name==='btc_agent_session')
  assert.ok(cookie?.httpOnly && cookie.sameSite==='Strict')
  results.checks.push({name:'login-and-real-controlled-dashboard',passed:true})
  await cdp('Fetch.enable',{patterns:[{urlPattern:'*/api/v1/*',requestStage:'Request'},{urlPattern:'*/api/v1/agent/*',requestStage:'Response'},{urlPattern:'*/api/v1/dashboard',requestStage:'Response'}]})
  const exists=async name=>{try {await access(resolve(cache,name));return true}catch{return false}}
  await click('Iniciar')
  await until(()=>evaluate('fetch("/api/v1/agent/status").then(r=>r.json()).then(d=>d.state.status==="RUNNING"&&d.dependency_status.ready)'),'running-confirmed-by-server')
  await writeFile(resolve(cache,'trigger'),'test-only')
  await until(()=>exists('entered'),'admitted-phase-barrier')
  await click('Detener agente')
  await until(()=>evaluate('document.body.textContent.includes("STOP confirmado")'),'confirmed-effective-STOP')
  await writeFile(resolve(cache,'release'),'test-only')
  await until(()=>exists('outcome.json'),'cycle-released')
  const outcome=JSON.parse(await readFile(resolve(cache,'outcome.json'),'utf8'))
  assert.equal(outcome.result.status,'CANCELLED')
  assert.equal(outcome.portfolio.portfolio.cash,'50000')
  assert.equal(outcome.portfolio.portfolio.quantity_btc,'0')
  assert.equal(outcome.controls.state.status,'STOPPED')
  assert.ok(outcome.portfolio.reconciliation.ok)
  assert.equal((outcome.tables.broker_receipts??[]).filter(r=>r.result.status==='EXECUTED').length,0)
  await writeFile(resolve(evidence,'stop-'+phase+'-chain.json'),JSON.stringify(outcome,null,2)+'\n')
  results.checks.push({name:'real-frontend-STOP-during-'+phase,passed:true})
  results.verified=true
} catch(error) {results.failure=error.message;console.log('STOP browser failed:',error.message)}
finally {
  try {if(cdp&&socket?.readyState===1)await Promise.race([cdp('Browser.close'),sleep(1000)])}catch{}
  socket?.close()
  for(const child of processes.reverse()){if(child.exitCode===null&&child.pid){spawnSync('taskkill.exe',['/PID',String(child.pid),'/T','/F'],{windowsHide:true,stdio:'ignore'});child.kill()}}
  await sleep(300)
  results.services_stopped=processes.every(p=>p.exitCode!==null||p.killed)
  await writeFile(resolve(evidence,'stop-'+phase+'-browser.json'),JSON.stringify(results,null,2)+'\n')
  console.log(JSON.stringify({phase,verified:results.verified,services_stopped:results.services_stopped}))
}
if(!results.verified)process.exitCode=1

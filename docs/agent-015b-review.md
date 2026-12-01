# Informe 015.B — Live Paper

**Implementación validada offline; activación pendiente por coherencia temporal.**
La comprobación real terminó en `MARKET_CLOCK_COHERENCE_UNVERIFIED` antes de cargar
modelos o iniciar FastAPI. Cartera STOPPED, reconciliada, 50000 USDT virtuales,
0 BTC, cero órdenes y cero ciclos. ADR-017 pendiente de revisión externa; no se
declara terminada 015 ni se inicia 016.

## Alcance, base y fases

Se implementó la composición independiente de mercado público MEXC, ensemble
original, Qwen3 local, gate, riesgo, broker, persistencia, scheduler, monitor y API.
Solo Paper Trading. Sin dinero real, exchange privado, entrenamiento, TE, replay,
dashboard, instalación de paquetes, descarga de modelos, commit o push.

| Fase | Resultado final |
| --- | --- |
| A — auditoría | main y HEAD esperado; Python 3.12.10; recursos y congelados comprobados |
| B — implementación | Frontera operativa independiente, adaptadores y regresiones implementados |
| C — offline | Tres suites de 1598, 84 Live Paper -O y demás verificaciones satisfactorias |
| D — preflight real | Reglas, ticker y 21 velas cerradas obtenidos; bloqueo por reloj |
| E — LSTM/Qwen3 reales en el flujo | NOT_EXECUTED: D bloqueada |
| F — primer ciclo legítimo | NOT_EXECUTED: sin reserva, predicción, propuesta o ejecución |
| G — controles/reinicio reales FastAPI | NOT_EXECUTED: servidor no iniciado |
| H — cierre e informe | STOPPED, integridad y reconciliación correctas, lease liberado, sin servicios propios activos; ZIP de revisión |

HEAD inicial y final: `f1e34509529a644d694ef6d359f46fd4168c0a4a`, rama main.
Árbol inicial limpio. HEAD y origin/main local tenían divergencia 0/0; no se hizo
fetch ni se acredita sincronización nueva con el servidor remoto. No había rebase
activo pese a la pestaña del IDE. No se modifica backup/before-author-correction.
[Preflight inicial](evidence/agent-015b-preflight.json).

## Configuración y arquitectura

Se conserva byte por byte config/risk.json, fingerprint
`e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`, y config/agent.json,
fingerprint `04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789`.
No cambian capital, sizing, porcentajes, costos, tiempos o estrategia.

`config/agent-live-paper-v1.json` referencia ambas políticas, LIVE_PAPER,
LLM_AGENT, OFFICIAL y Qwen3 `qwen3:4b-instruct-2507-q4_K_M`, digest
`0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`.
No confiere permiso por sí misma ni modifica los false históricos del perfil.

La composición nueva está en `backend/app/agent/live/`: activation, acquisition,
market, evidence, database, llm, broker, runtime, assembly y processes. La aplicación
normal permanece no operativa. La base fija exige identidad y procedencia, revisión,
integridad, exclusión OS y autenticación. Arranca STOPPED. Los adaptadores de prueba
se rechazan sobre la ruta operativa; solo se admiten en bases aisladas bajo .cache.
[Arquitectura y procedimientos completos](agent-live-paper.md).

| Componente aprobado modificado | Cambio acotado |
| --- | --- |
| market/client.py | Captura inicio/fin monotónicos y comienzo UTC por intento; mismos GET y reintentos |
| agent/broker.py | Reconstrucción UTC común; IntegratedTestBroker conserva rechazo de datos reales arbitrarios |
| agent/orchestrator.py | Hooks internos para evidencia, procedencia y dispatch; constructor controlado intacto |
| agent/monitor.py | Dispatch según composición, detección PAUSED verificada y NO_POSITION sin pedir precio |
| risk/engine.py y observation.py | Scope interno verificado de procedencia; diagnóstico continúa rechazando MEXC_TICKER |
| risk/operational.py, nuevo | Scope ligado a observaciones/contexto exactos, sin credenciales por hash/HTTP |
| trading/service.py | Tipo de autorización por composición y observación inicial a hora efectiva con observe_day existente |
| trading/contracts.py | REAL_MARKET como dato de observación, sin otorgar permisos |
| trading/reconciliation.py | Lee el tipo de recibo correspondiente; default controlado conservado |
| API/envolturas/main.py | Procedencia propia, mismas autenticaciones y cierre de recursos propios |

Se añaden fixtures y suites test_live_*, tres scripts 015b, documentación y evidencia.
El inventario lateral del ZIP enumera todos los archivos y hashes. No se duplican
ecuaciones financieras. No cambian migraciones anteriores, frontend, dependencias,
artefactos, escaladores, manifiesto, paridad o archivos LLM congelados.

## Mercado real y resolución del primer rechazo

La primera comprobación, a las 18:07 UTC, recibió exchangeInfo HTTP 200 y rechazó
PERCENT_PRICE_BY_SIDE porque aún no estaba implementada su validación. Esa evidencia
se conserva [sin sobrescribir](evidence/agent-015b-real-check-20261201T180722.json).

Se consultó la [definición oficial de MEXC](https://www.mexc.com/api-docs/spot-v3/market-data-endpoints/exchange-information).
Las bandas se anclan al último precio negociado. Para cualquier referencia positiva,
comparar el slippage Paper congelado con cada ratio demuestra compatibilidad de la
convención en ambos lados; la comprobación de compra es conservadora respecto de
los tipos LIMIT/IOC/FOK documentados. `0.0005 <= 0.005` en ambos lados observados.
Se añadió ese control, sin eliminar el filtro ni cambiar riesgo. Valores inválidos,
bandas incompatibles o campos desconocidos siguen bloqueando.
[Análisis y procedencia](evidence/agent-015b-percent-price-analysis.json).

Después de repetir la verificación completa sobre las nuevas fuentes, se hizo el
[segundo preflight real](evidence/agent-015b-real-check-20261201T194106.json), el
2026-12-01 a las 19:41 UTC, con la misma cartera. Sus cuatro GET públicos recibieron
HTTP 200, primer intento, sin reintentos: exchangeInfo, ticker/price, time y klines.
En total hubo cinco solicitudes públicas entre ambas comprobaciones. No se
provocaron 418/429 ni se consultaron endpoints privados.

| Metadato observado | Valor |
| --- | --- |
| symbol / baseAsset / quoteAsset | BTCUSDT / BTC / USDT |
| status / isSpotTradingAllowed / tradeSideType | "1" / true / 1 |
| orderTypes | LIMIT, MARKET, LIMIT_MAKER |
| baseAssetPrecision / quoteAssetPrecision / quotePrecision | 8 / 2 / 2 |
| baseSizePrecision | "0.000001", mínimo observado, no stepSize oficial |
| quoteAmountPrecisionMarket / maxQuoteAmountMarket | "1" / "4000000" |
| PERCENT_PRICE_BY_SIDE | bidMultiplierUp="0.005", askMultiplierDown="0.005" |
| makerCommission / takerCommission | "0" / "0.0005"; no sustituyen OFFICIAL/SENSITIVITY congelados |

La convención Paper sigue 0.000001 BTC. Se certifica su compatibilidad con los campos
observados, sin afirmar una malla oficial no recibida ni cumplimiento de órdenes
reales. [Reglas finales y alcance](evidence/agent-015b-market-rules-final.json).

## Ticker, ventana y bloqueo temporal

Ticker real MEXC_TICKER: **60749.04 USDT**, adquirido
2026-12-01T19:41:12.684021Z, UUID `65a453d4-39f9-418f-90a6-a4936b959802`.
Inicio/fin monotónicos: 2234570.062 / 2234570.859. Duración exitosa y lógica:
**0.7970000002533197 s**, un intento. Conserva endpoint, contexto y procedencia;
superó la comprobación local de adquisición, sin reutilizarse como cotización
de una decisión. Su frescura no certifica el instante del último intercambio ni
el preflight temporal global. [Evidencia](evidence/agent-015b-ticker.json).

Se solicitaron 22 klines y se persistieron **21 velas cerradas** continuas; la
ventana usada contiene 20 rendimientos, cierre exclusivo, fecha 2026-11-30,
close **59607.11**, SMA20 **62981.686**, distancia **-0.0535802741133351** y
volatilidad20 **0.023433937674983935**. Son datos reales e indicadores de Python,
no una inferencia del LSTM o Qwen3. [Ventana y campos íntegros](evidence/agent-015b-market-acquisition.json).

| Evidencia de reloj | UTC observado |
| --- | --- |
| Inicio local del intento de time | 19:41:12.703184 |
| Recepción local | 19:41:12.988159 |
| Hora pública MEXC | 19:41:12.335000 |

El offset servidor menos recepción fue **-0.653159 s**; el intento duró
0.2809999999590218 s por reloj monotónico. El intervalo del timestamp de servidor,
considerando su resolución de un milisegundo, no intersectó el intervalo local.
Se produjo **MARKET_CLOCK_COHERENCE_UNVERIFIED**. Esa diferencia observada no
identifica por sí sola cuál reloj tiene error ni separa toda la latencia de red.
No se inventó tolerancia de deriva ni se modificó Windows. Antes de activar se
requiere resolver la coherencia temporal o formalizar una decisión de tolerancia
justificada, conforme a la sección 16 del prompt.
[Datos completos del rechazo](evidence/agent-015b-clock.json).

## Modelos, gateway y primer ciclo

E/F/G **NOT_EXECUTED** por el bloqueo de D. No se cargaron modelos ni se ejecutó
inferencia LSTM/Qwen3 sobre esa ventana real. No hay propuesta real, herramientas
reales de Qwen3, latencia de predicción, validación financiera de una decisión,
ejecución Paper o NO_ORDER real. El rechazo temporal no se presenta como ciclo
integral ni como rechazo financiero. No se inició Ollama ni el servidor FastAPI.

La implementación conserva ensemble original CPU, tres semillas, escaladores TR,
20 rendimientos y media tras inversión individual. LiveLLM reutiliza el servicio
congelado, grounded-v1, opciones, presupuesto 180 s, guardias 4.75/1.5 GiB y C: 4 GiB.
Captura eventos observados sin thinking; no convierte fixtures en inferencia real.
Las pruebas offline distinguen LSTM CPU, respuestas HTTP simuladas y pronósticos
de fixture de los dos días simulados. La versión/digest efectivos de Ollama no
se verificaron nuevamente en esta comprobación bloqueada.

Orquestador y gateway comparten ProposalGate y servicio. El flujo previsto usa
invocación interna equivalente; no se afirma una solicitud HTTP real al gateway.
La API key solo propone. Los controles autenticados START/PAUSE/STOP y reinicio
real de FastAPI permanecen no ejecutados. Los tests verifican esas fronteras;
no se confunden con una demostración real realizada aquí.

## Estado financiero, persistencia y cierre

Ruta local ignorada: `data/runtime/agent.sqlite3`, revisión b015a0000001. Una sola
inicialización, sin respaldo/migración operativa nuevos ni reinicio del capital:

- Cartera: `a111f559-46b3-4f8f-9e52-44f30a3a44e4`.
- Sesión: `16f8f862-b41a-4a99-a051-0460641d24f7`.
- Efectivo/patrimonio: **50000 USDT virtuales**; BTC **0**; sin posición ni SL/TP.
- Referencia inicial del 2026-12-01: 50000; observada a las 18:07:26.741312 UTC;
  pérdida 0, locked=false, procedencia explícita de capital inicial.
- STOPPED, generación **4**, reason APPLICATION_SHUTDOWN, cooldown vacío.
- Una sesión, una cartera, un snapshot; cero runs, órdenes, posiciones y recibos;
  21 velas y doce eventos de auditoría. Reconciliación ok, sin errores.

El cierre fue interno; no se afirma STOP HTTP autenticado. No hubo contextos de
propuesta ni permisos utilizables. La inspección posterior confirmó cero órdenes,
integridad ok, FK sin errores, lease liberado, sin listeners 8000/11434 ni registro
Ollama. La base se conserva fuera de Git/ZIP; no se borra para eludir el bloqueo.
No se acredita recuperación real con posición ni salida protectora real.
[Cierre y recursos finales](evidence/agent-015b-final-resources-194106.json).

La implementación mantiene scheduler 00:05 UTC, inicio tardío y unicidad de vela;
monitor nominal 60 s sin LSTM/LLM, NO_POSITION sin ticker, PAUSED solo observación
y STOPPED sin monitor financiero. STOP no liquida. Los casos reales del monitor
y recuperación FastAPI quedan pendientes; sus escenarios controlados pasan offline.

## Pruebas y congelados

Verificación final: [JSON oficial](evidence/agent-015b-verification-20261201T182530.json).
Fuentes estables durante los checks. Se conservan 1514 pruebas y se añaden **84**.

| Comprobación | Resultado | Tiempo pytest observado |
| --- | --- | --- |
| Completa normal | 1598 passed, 5 warnings | 279.77 s |
| APP_ENV inicialmente inválido | 1598 passed, 5 warnings | 267.63 s |
| APP_API_PREFIX inicialmente inválido | 1598 passed, 5 warnings | 2770.17 s |
| Live Paper -O | 84 passed, 2 warnings | 145.59 s |
| Agente -O | 165 passed, 4 warnings | 54.54 s |
| API/seguridad -O | 188 passed, 2 warnings | 36.71 s |
| Paper Broker -O | 148 passed, 2 warnings | 24.10 s |
| Riesgo -O | 175 passed, 3 warnings | 0.94 s |
| Ruff check / format / scripts nuevos | Correctos | Evidencia de comandos y JSON |
| pip check | No broken requirements found | JSON |
| Alembic upgrade / check aislados | Head; sin nuevas operaciones | JSON |
| SQLite aislada y operativa | integrity_check=ok; foreign_key_check vacío | JSON |
| Congelados | Cinco LSTM, paridad, políticas, 129 rutas y 12 hashes intactos | JSON |
| Evaluadores 011.7 compatibility/known/new | qualitative_pass=true | Offline, sin nueva inferencia |
| git diff --check cr-at-eol | Correcto; avisos CRLF visibles | JSON |

Los tiempos son los medidos, sin excluir pausas; no son un benchmark comparativo.
Las advertencias conocidas TestClient/HTTPX y serialización inválida deliberada
permanecen visibles. Los evaluadores conservan external_approval=false y
operational_use_authorized=false; no se aprueba nada automáticamente.

Se preservan los ensayos anteriores: uno tuvo PROPOSAL_EXPIRED con 1578 aprobadas
y un fallo; otro aprobó tres suites de 1588 antes de incorporar el filtro. No se
ocultan ni se cuentan como validación de las fuentes finales. No se amplió el
límite de 180 s para conseguir un pase.

## Recursos, limitaciones y entrega

Inicialmente: C: **4324179968 bytes**, D: **295525011456 bytes**, RAM disponible
**5554495488 bytes**. CIM falló por acceso y Get-PSDrive fue no fiable; se usaron
shutil.disk_usage y GlobalMemoryStatusEx. La inspección final registró C:
**5283069952 bytes**, D: **294539784192 bytes**, RAM **5793374208 bytes**.
El mínimo C: 4294967296 se mantuvo sin extender excepciones históricas.

No se hicieron evaluaciones TE, replay, optimización, comparación Buy & Hold,
veinte ciclos académicos ni afirmaciones de rentabilidad o puntos obtenidos.
La activación queda pendiente de resolver la coherencia temporal; no se presentan
las dependencias o funciones no probadas realmente como satisfechas.
[Estado por fase](evidence/agent-015b-stage-outcomes.json).

No hubo git add, commit o push; main/HEAD y la rama de respaldo se conservan.
Los cambios quedan sin preparar para revisión. El ZIP solicitado es
`D:\GitHub\btc-trading-agent-review-015b.zip`, con fuentes, tests, documentación y
evidencias sanitizadas. Excluye .git, .venv, node_modules, dist, cachés, bases/WAL/SHM,
respaldos, secretos, .env reales, logs, pesos Ollama, instaladores y CSV/TE.
CRC, inventario y bytes se verifican antes de copiarlo al destino solicitado.
El SHA-256 está en `btc-trading-agent-review-015b.zip.sha256` y el inventario en
`btc-trading-agent-review-015b.zip.inventory.json`, evitando la autorreferencia del
hash dentro del archivo que contiene este informe. ADR-017 sigue pendiente.

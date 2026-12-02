# Dashboard 016

## Consolidación 016.2 — ADR-018 aprobada externamente

La responsable aprueba el dashboard financiero autenticado exclusivamente Live Paper
virtual tras revisión independiente satisfactoria de 016.1. Las cinco vistas, contratos,
lecturas pasivas, precisión, procedencia, autenticación y controles descritos aquí quedan
consolidados conservando todos los bytes funcionales del ZIP aprobado.

La revisión externa comunicó 22/22 regresiones administrativas y 38 dashboard distintas
(también 38 -O), total 60 distintas; Linux/Python 3.13.5/Node 22.16.0. Inspeccionó cinco capturas:
START tardío, stale, STOP confirmado, incertidumbre en otra vista y móvil. No repitió íntegros
full de 1699, frontend de 47, build/CDP ni inspeccionó la base privada. La evidencia Windows anterior
y los checks offline actuales se registran separadamente en el informe de consolidación.

La invalidación por generación protege trabajo admitido por el backend bajo una generación
anterior; no se certifica un protocolo distribuido de ordenamiento global de solicitudes
todavía no admitidas. Una lectura posterior solo observa, no confirma necesariamente un
POST perdido. START perdido conserva la incertidumbre hasta la resolución conservadora
implementada. STOP/PAUSE no liquidan; cerrar sesión/pestaña o perder red no detiene backend.
Pruebas integrales de carreras, transporte y recuperación siguen en el alcance futuro 018.

Se conservan diferencias entre último ciclo, decisión, observación, valoración, predicción
vinculada y dependencias registradas: una observación antigua no es cotización en tiempo real.
Las capturas sintéticas no son resultados reales. 016 se completa con el commit local 016.2;
017 es siguiente etapa pendiente de autorización, 018/019 pendientes. Proyecto no finalizado.

[Informe de consolidación](dashboard-016.2-review.md). Las entradas siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


Estado vigente: ADR-018 aprobada externamente en Prompt 016.2. Exclusivamente Paper
Trading. No habilita evaluación, Historical Replay, backtesting, TE ni etapa 017.

## Arquitectura y presentación

React/TypeScript estricto conserva Vite y sus dependencias existentes. `App` contiene
el proveedor compartido y la frontera de sesión verificada. `app/AppShell` conserva
navegación interna, encabezado, estado y cierre de sesión. Las cinco vistas son
Resumen, Mercado y predicción, Inteligencia y decisiones, Operaciones y riesgo y
Sistema y eventos. No se instala un router ni biblioteca gráfica.

`api/decode.ts` valida valores `unknown`; `api/contracts.ts` define decodificadores
y tipos derivados. `features/auth/session.ts` concentra solicitudes, credenciales,
CSRF, generaciones de sesión, cancelación y errores. `features/*`, `components/`,
`hooks/` y `utils/` separan vistas, tablas, gráficas, controles y presentación.

Fondo #0B0F16, superficies #151B25 y acento #D4AF37 conservan la identidad oscura
y dorada. Tipografía del sistema, favicon SVG propio y recursos locales. No hay
fuentes remotas, trackers, imágenes descargadas ni CDN. La condición Paper es
visible; una composición sintética muestra además CONTROLLED_015A.

## Contratos nuevos de lectura

`GET /api/v1/dashboard` no admite query. Su contrato `Dashboard` reúne identidad,
estado/generación persistidos, cartera, políticas backend, posición/protección,
bloqueo, último estado diario registrado, totales, últimos ciclos iniciado y
completado por separado, última decisión y predicción vinculada, observación
persistida, hasta 60 velas y los últimos 100 snapshots de patrimonio.

`GET /api/v1/dashboard/decisions/{decision_id}` permite un detalle histórico sin
ampliar ni alterar el contrato de `/decisions`. Filtra la identidad de cartera;
un UUID ajeno o ausente devuelve 404. Los GET exigen sesión antes de validar
parámetros y vuelven a comprobar vigencia al terminar la lectura. Estas dos rutas rechazan query.
`GET /api/v1/dashboard/history/{resource}` complementa la proyección con decisiones,
orders, equity y events paginados; conserva limit 1–100, offset 0–10000 y el orden
cronológico original. Reutiliza repositorios y FinancialExecution sin cambiar las
rutas anteriores. En events devuelve payload vacío: el navegador recibe solo la
metadata necesaria. Esta ampliación evita renovar sesiones mediante refrescos
automáticos de historiales cuando cambia su conteo.
SensitiveBoundary y OpenAPI incluyen las nuevas rutas. AUTH_ENABLED=false devuelve
503 también en ellas. Se conservan Host local y headers no-store/nosniff/no-frame.

Cada respuesta se construye dentro de una única transacción SQLite breve, usando
la infraestructura existente BEGIN IMMEDIATE. No hay modelos, red, escrituras,
inicialización de referencias diarias ni archivos `docs/evidence` en el servicio.
La consulta no llama a `LiveRuntime.available`, a comprobadores de recursos ni a
dependencias. Los flags volátiles de preparación tienen timestamp independiente
de muestreo y se presentan expresamente como registros, sin garantía de salud actual.

Decimales financieros siguen siendo strings. PnL realizado suma exactamente los
recibos SELL/EXECUTED de esa cartera con el contexto Decimal aprobado; no usa SUM
flotante de SQLite. Las ejecuciones cuentan exclusivamente BUY/SELL con resultado
EXECUTED. NO_ORDER y valoraciones no son operaciones. Las fórmulas de presentación
backend de retorno, exposición y PnL no realizado no cambian la contabilidad o riesgo.

## Referencias exactas y recuperación

La decisión operativa de 015 tiene `prediction_id` nulo. No se corrige su registro.
El detalle primero respeta una FK explícita; cuando está ausente, usa exclusivamente
el `prediction_id` de CONTEXT_PREPARED del mismo run y cartera, y contrasta el objeto
completo con Prediction persistida y su fecha de vela. `prediction_link` informa
`decision.prediction_id` o `CONTEXT_PREPARED.run_id`. Una referencia ausente, inválida
o contradictoria se presenta como no disponible; nunca se toma la última predicción
global. La referencia LSTM procede de la misma evidencia vinculada, no de TypeScript.

Se recupera el contexto persistido y reconstruyen sus 20 rendimientos mediante la
función original backend y 21 velas persistidas; se contrastan cierre e indicadores.
La observación más reciente puede proceder de LIVE_DAILY_ACQUIRED, que LiveMarket
registra después de que MarketService valida ventana y corte temporal. Se mantienen
su acquired_at, registro y procedencia; puede no estar asociada a un run. Transporte
simulado se identifica como SYNTHETIC_FIXTURE. En el fallback de contexto,
`time_basis=context_recorded_at` aclara que el instante es el del registro contextual.
No se usa `last_snapshot` ni se mezcla un ticker antiguo como precio actual. La latencia LLM procede solo de total_seconds del testigo LIVE_DECISION_READY del mismo run, con propuesta y predicción exactas; no se exponen otros campos internos de inferencia.

Las propuestas conservan su justificación original. El detalle expone únicamente
los nombres de herramientas observadas, referencia permitida y procedencia conocida;
no context_id consumibles, salida interna de Ollama, thinking ni payloads arbitrarios.
Qwen3 selecciona opciones fundamentadas redactadas por Python; no se le atribuye
redacción libre o autorización financiera. Riesgo y resultado se muestran por separado.

## Autenticación y actividad

Cookie HttpOnly/SameSite Strict del backend y CSRF exclusivamente en memoria.
No se usan localStorage, sessionStorage, IndexedDB, service workers, URLs o VITE
para sesión o secretos. La pantalla financiera solo se monta con verificación
vigente. Al verificar de nuevo, cerrar sesión o invalidar, se desmonta y elimina
su estado; las consultas financieras se abortan. Un 401 invalida sesión y CSRF,
cancela solicitudes concurrentes e impide restauración mediante respuestas tardías.

Foco y visibilidad recuperados revalidan la sesión; una consulta anterior al retorno
no basta para verificarla. Se conserva un límite local conservador basado en los
segundos restantes comunicados por el servidor; el navegador no decide vigencia del
backend ni estado financiero. Si el backend no puede verificarse, se oculta el dashboard.

`/dashboard`, su detalle e historiales son lecturas **pasivas**: exigen sesión pero no llaman
a renew_admin_activity. Polling continuo no renueva los 1800 segundos de inactividad
ni la expiración absoluta de ocho horas. Las rutas existentes conservan su contrato:
`auth/session`, controles y las rutas históricas antiguas aceptadas son actividad
administrativa. La UI usa los historiales pasivos al abrir la vista, paginar o
cambiar sus conteos, por lo que ningún refresco automático renueva inactividad.
No se ejecutan consultas periódicas a `agent/status`, `portfolio` o `market/snapshot`.
agent/status se consulta expresamente para observar y, con evidencia causal suficiente, reconciliar incertidumbre; no confirma una respuesta perdida.
El temporizador cliente puede cerrar conservadoramente la UI antes de una sesión
renovada por una acción; una nueva verificación consulta la autoridad del servidor.

## Polling y errores

`PassivePoll` usa timeout recursivo: 5 s normalmente, 2 s cuando la preparación está
registrada. El periodo comienza al finalizar la consulta anterior. No solapa el mismo
recurso; refrescos manuales pendientes se agrupan. AbortController, desmontaje y
visibilidad oculta cancelan la solicitud y suspenden temporizadores. Volver a la
pestaña revalida autenticación y vuelve a montar la lectura.

401 vuelve a acceso; 403 indica rechazo de origen/CSRF; 429 informa limitación y no
reintenta automáticamente controles; 503/desconexión deja visible el aviso de consulta
fallida y marca datos anteriores sin actualizarlos ficticiamente. No hay éxito financiero
optimista. Los errores de historial no se convierten en una tabla vacía ficticia; cada historial permite actualizar y reintentar manualmente aunque no cambie su conteo.

## Controles y concurrencia

POST start/pause/stop conserva credenciales same-origin, Content-Type JSON, CSRF y
body `{}`. SessionManager posee el coordinador único; AppShell y vistas se suscriben.
El encabezado ofrece STOP incluso sin datos financieros. Navegar o revalidar temporalmente
la misma sesión conserva pendientes e incertidumbre; logout/401 invalida todo su ámbito.

| Acción | Disponibilidad con sesión verificada |
| --- | --- |
| START | Solo STOPPED/PAUSED conocidos y frescos; sin preparación, incertidumbre o controles pendientes |
| PAUSE | RUNNING, preparación, START pendiente o incertidumbre; bloqueado por PAUSE/STOP pendiente |
| STOP | Disponible con preparación, incertidumbre o fallo financiero; solo bloqueado por STOP pendiente |

Cada intención tiene id, secuencia y ámbito capturados al iniciar, independientes de
la generación observada. Cada GET tiene ticket con intención/incidente al inicio.
Una respuesta antigua o polling financiero no borra un incidente posterior. El aviso
permanece global y muestra observación/generación, datos anteriores, preparación e
incertidumbre como conceptos distintos. No hay éxito optimista ni POST automático.

Después de fallo ambiguo se conserva unknown y se intenta una lectura correlacionada
revalidando sesión. Solo un GET vigente, generación avanzada, preparing=false y ninguna
solicitud anterior pendiente permite reconciliar STOP/PAUSE inciertos. Ausencia del flag
no acredita fin de preparación. START perdido requiere conservadoramente STOP confirmado:
una lectura transitoria no prueba que el servidor no vaya a completar trabajo después.
STOP confirmado usa la invalidación por generaciones existente y cerca intenciones
anteriores; no cambia las garantías del servidor. Cancelar fetch no cancela trabajo remoto.

«Nuevo STOP manual» distingue una intención humana después de STOP perdido. Se intenta
consultar estado sin retrasar la detención si esa lectura falla. STOP no liquida posiciones;
cerrar sesión o pestaña no detiene backend. [Reproducción y pruebas 016.1](dashboard-016.1-review.md).

## Finanzas, gráficas y accesibilidad

El resumen muestra capital, patrimonio, efectivo, BTC, valor de posición, retorno,
PnL realizado/no realizado, ejecuciones y ciclos. Ausencia es «No disponible», no cero.
Un detalle ofrece valores originales exactos. Redondeo visual usa strings y BigInt,
incluyendo notación científica de Decimal; no reconstruye contabilidad con Number.
El retorno predictivo decimal se convierte a porcentaje una sola vez, también negativo.

EquityChart usa SVG sin suavizado. Orden: valued_at, recorded_at, UUID; los últimos
100 puntos aparecen cronológicamente, con rango registrado y detalle accesible exacto.
Una sola muestra es un punto. No se interpolan muestras; valores no disponibles cortan
la línea. El eje horizontal representa orden registrado, declarado bajo la gráfica;
fechas inicial/final y tabla conservan tiempos exactos, incluidos empates.
CandleChart usa OHLC persistidos, hasta 60 velas, sin fabricar extremos desde cierres.
SMA20 se muestra solo para la observación backend, no una serie recalculada en React.

Tablas desplazan dentro de su contenedor, navegación móvil horizontal local, etiquetas
de formulario, foco visible, aria-live/role alert-status, gráficas etiquetadas con tabla
alternativa y reduced-motion. Registros, velas y scheduler se presentan en UTC.
Las capturas controladas comprueban 1440, 1280, 768 y 390 px; no equivalen a auditoría
WCAG completa, uso con lector de pantalla o aceptación manual por la responsable.

La bitácora conserva código, fecha, run y generación. Descripción deriva de una tabla
de familias documentada en SystemView. FAILED/ERROR/REJECT/INVALID/UNAVAILABLE indican
error/rechazo; BLOCK/COOLDOWN/WAIT/STALE/RECOVER, advertencia/revisión; resto, información.
Esta clasificación visual no sustituye severidad o decisiones del backend. No se renderiza
payload interno. La demostración académica de nueve escenarios sigue en 018.

## Inicio y cierre locales deliberados

Estos comandos son para la responsable; **no se ejecutaron contra su cartera en 016**.
Desde la raíz, con dependencias existentes, en terminales dedicadas:

```powershell
& .\scripts\start-ollama.ps1
& .\scripts\start-live-paper-backend.ps1
```

El segundo lanzador solicita ambos secretos con Read-Host -AsSecureString, no los
guarda/imprime, restaura variables del proceso y usa temporales en D:. Deben cumplir
el formato aprobado de token_urlsafe(32), ser diferentes y no compartirse. No usar
credenciales de fixtures. No modifica el launcher diagnóstico histórico.

Comando backend exacto ejecutado por el launcher:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.agent.live.assembly:create_live_app --factory --app-dir backend --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers --no-access-log
```

`app.main:app` es la composición no operativa por defecto. La factoría Live arranca
STOPPED, no inicia Ollama por HTTP y exige START autenticado. START puede consultar
mercado y preparar modelos conforme a 015; esa activación real no se probó ni repitió aquí.

```powershell
Set-Location frontend
npm.cmd run dev
```

Abrir http://127.0.0.1:5173. Proxy limitado a rutas enumeradas; nunca `/api` genérico,
`llm/propose` o `llm/diagnostic/propose`. Destino 127.0.0.1:8000, changeOrigin=false,
host 127.0.0.1, strictPort y allowedHosts conservados. No hay CORS permisivo.

Para terminar: confirmar STOP desde UI; cerrar sesión; Ctrl+C en frontend/backend;
liberar modelo y detener **solo Ollama propio** con el procedimiento aprobado y
`scripts/stop-ollama.ps1`. STOP no vende ni requiere cerrar una posición existente.

## Reproducción controlada y límites

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests/integration/test_dashboard.py -q
.\.venv\Scripts\python.exe scripts/verify-dashboard-016.py
node scripts/dashboard-016-browser.mjs
Set-Location frontend
node --import ./tests/register.mjs --test tests/dashboard.test.mjs
```

El verificador general requiere el checkout Git de la línea base y los artefactos
locales existentes. La prueba de navegador requiere Chrome instalado, puertos
8000/5173/9224 libres y permiso para sus procesos locales. No instala Playwright,
Vitest, Selenium o paquetes. El loader de tests usa TypeScript ya instalado.
El runner de navegador construye CONTROLLED_015A aislado, con servicios sintéticos
existentes y riesgo/broker reales; su demora de preparación es explícitamente
simulada. No representa ejecución Live Paper, carga auténtica de modelos ni rentabilidad.
Las capturas excluyen el formulario con credenciales. Se cierran procesos propios.

Sin instalaciones, modelos nuevos, entrenamiento, ajuste de políticas, datos TE,
consultas MEXC/Ollama, nueva operación real, migración privada, commit o push.
El informe y evidencias distinguen pruebas automáticas, inspección visual y pendientes.

## Verificar la corrección 016.1

```powershell
.\.venv\Scripts\python.exe scripts/verify-dashboard-016.1.py
node scripts/dashboard-016.1-browser.mjs
Set-Location frontend
node --import ./tests/register.mjs --test tests/dashboard.test.mjs tests/control-revision.test.mjs
```

El navegador reutiliza CONTROLLED_015A intacto y barreras Fetch/CDP: retiene la respuesta
START auténtica, pierde STOP después de su ejecución y permite la llegada tardía.
No depende exclusivamente de sleeps ni altera la base privada. Conserva las 15 capturas
y evidencias 016. Dos arreglos de secuencia de las pruebas anteriores se actualizan:
PAUSE se registra antes de STOP pendiente (ahora bloqueado deliberadamente), y una
aceptación sin ticket se sustituye por lectura causal y STOP confirmado. Se mantienen
las 25 pruebas y sus garantías; no se convierte una respuesta antigua en reconciliación.

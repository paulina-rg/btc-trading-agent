# Arquitectura objetivo

## 017.A.2 — frontera sintética aprobada

ADR-019 aprobada externamente para el motor sintético y sus correcciones
financieras, checkpoints compactos, recuperación y trazabilidad. La consolidación
conserva todos los bytes funcionales del ZIP 017.A.1 aprobado: no cambia Live Paper,
riesgo, modelos, migraciones ni frontend. La aprobación no habilita datasets reales
o TE. [Alcance y verificación reducida](replay-017a.2-review.md).

## 017.A.1 - correcciones para revision externa

La frontera historica mantiene ledger propio y comparte funciones puras; no reutiliza integramente PaperBroker. NativeContext valida contratos financieros tipados; el commit verifica predecesor persistido, dataset, cartera, decision, precio, costos, proteccion y observacion posterior. Persistencia compacta por streams/objetos, sin listas acumulativas por checkpoint. Operacion Live Paper y migraciones intactas. [Detalle](replay-017a.1-review.md).

## 017.A - frontera historica aislada

app/replay separa proveedor causal, estrategias/predicciones controladas, autorizacion historica, diario SQLite propio y evaluadores. Comparte reference_action, _plan y movement sin modificar broker Live Paper o sus autorizaciones. ReplayIdentity incorpora LINEAR_REFERENCE sin ampliar el enum operativo o el esquema SQLite. [Diseno y limitaciones](replay.md).

## Consolidación 016.2 — Arquitectura de dashboard aprobada

ADR-018 aprobada externamente para React/TypeScript modular, cinco vistas, contratos
validados, proyección SQLite persistida pasiva y coordinador administrativo por sesión.
SVG sin dependencias nuevas, identidad oscura/dorada y diseño responsivo. El backend
permanece modular en el monorepositorio y conserva riesgo/broker como autoridades.
SessionManager posee ControlCoordinator; ControlState distingue observación, generación,
solicitud, ámbito, intención, incidentes y tickets causales. Las vistas y encabezado se
suscriben a la misma autoridad y deduplican controles equivalentes. Código y pruebas
permanecen idénticos al ZIP 016.1 aprobado en el directorio de trabajo.
No se certifica ordenamiento global de solicitudes todavía no admitidas por el servidor;
la generación invalida trabajo ya admitido bajo una generación anterior.

[Informe de consolidación](dashboard-016.2-review.md). Las entradas siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


## 016.1 — Coordinador administrativo por sesión

SessionManager posee un único ControlCoordinator que sobrevive al cambio de vista y
al desmontaje temporal de AppShell durante revalidación. ControlState separa última
observación, generación, identificadores, secuencias de intención, pendientes e incidentes.
Las lecturas tienen tickets inmutables desde su inicio; las vistas solo se suscriben.
El encabezado y Resumen comparten STOP y bloqueo síncrono contra duplicados. Los efectos
HTTP pertenecen al coordinador, no a componentes desmontables. No hay nueva autoridad
administrativa ni cambios del backend. [Modelo y evidencia](dashboard-016.1-review.md).


## 016 — UI y proyección pasiva

AppShell y proveedor único de sesión separan autenticación, API tipada validada, polling, controles y vistas. Un módulo backend dashboard construye una lectura SQLite consistente y acotada; no inicia dependencias ni modifica riesgo/broker. Tres formas de lectura GET nuevas, autenticadas y sin renovación de inactividad. [Arquitectura detallada](dashboard.md). ADR-018 pendiente de revisión externa.


## Consolidación 015.B.3 — ADR-017 aprobada externamente

ADR-017 aprobada externamente para la composición operativa Live Paper: cliente público compartido y restricciones, datos/tiempo/recibos verificados, LSTM original y Qwen3 local, herramientas de lectura, riesgo/Paper Broker, persistencia y API autenticada. Se preserva monorepositorio modular y todos los bytes funcionales del ZIP aprobado. No se amplía el backend normal, el proxy Vite ni la exposición del gateway a React.

[Informe de consolidación](agent-015b.3-review.md). Las secciones siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


## Continuación 015.B.2

Las lecturas UTC se capturan entre dos monotónicas y conservan resolución/procedencia en el recibo. Recepción, parseo y normalización son fases distintas. START coordina preparación en LiveRuntime fuera de transacciones financieras y confirma generación en Controls. Sin procesos nuevos ni cambios del motor financiero.

[Informe y evidencia](agent-015b.2-review.md). Las secciones siguientes conservan los antecedentes.


## Continuación 015.B.1

Recibos locales por solicitud sustituyen índices del historial global. Una
política complementaria verifica intervalos antes de admitir ventanas/quotes.
DailyPreparation coordina monitor/ciclo sin red dentro de transacciones financieras.
No se añaden servicios, dependencias, migraciones o modelos.

[Informe y evidencia vigente](agent-015b.1-review.md).


## 015.B — composición operativa explícita

app/agent/live separa activación, admisión compartida, evidencia, base, LLM, broker y runtime. Reutiliza orquestador, scheduler, monitor, controles y matemáticas; conserva la composición controlada y la aplicación normal. ADR-017 pendiente de revisión externa. [Fronteras y cambios concretos](agent-live-paper.md).

## Consolidación 015.A.2 — ADR-016 aprobada

Se aprueba la arquitectura de integración controlada de 015.A/015.A.1: un proceso,
backend modular, puertos sintéticos explícitos, scheduler/monitor stdlib, control
persistente por generación y commit financiero transaccional, recuperación aislada
e historial canónico desde recibos. Código, ORM, migraciones y dependencias intactos.
No es autorización de dependencias reales ni garantía global de concurrencia de
adquisiciones. Cliente MEXC, restricciones y exclusión compartidas, frontera Paper
operativa y referencia UTC real permanecen en 015.B sin autorización.
[Aprobación y pendientes completos](agent-015a.2-review.md). Antecedentes debajo.

## Actualización 015.A — integración controlada

Se añade app/agent: puertos controlados, orquestación, scheduler/monitor stdlib, generaciones transaccionales y frontera persistente aislada. Riesgo y broker conservan sus matemáticas y contratos diagnósticos.

[Diseño, contratos y límites](agent-orchestration.md) — [Informe y verificaciones](agent-015a-review.md).


## Consolidación 014.2 — broker controlado aprobado

ADR-015 aprobado por la responsable tras revisión independiente satisfactoria,
solo para simulación financiera aislada. Se conserva la arquitectura modular
app/trading y SQLite, sin cambios de código, ORM, repositorios o tests. Seis tablas
financieras y fases/cursor persistidos complementan la frontera interna de pruebas;
BEGIN IMMEDIATE, savepoints y reconciliación no convierten planes diagnósticos en
credenciales operativas. Sin servicios nuevos o ejecución autónoma.
Recuperación probada entre conexiones/instancias dentro del contexto vivo; reinicio
de proceso e integración LSTM/Qwen3/riesgo/broker pendientes de 015. Scheduler,
monitor protector 60 s y endpoints autenticados no se habilitan aquí.
014 consolidado; 015 pendiente de autorización. Antecedentes conservados debajo.
[Alcance, evidencia y límites](paper-014.2-review.md).

## Actualización Prompt 014 — simulación controlada

Se añade app/trading con frontera backend de bases temporales, contratos internos, contabilidad pura, coordinación transaccional y reconciliación. No se conecta a FastAPI, MEXC, Ollama ni scheduler. Los planes risk siguen siendo diagnósticos. ADR-015 pendiente de revisión externa.

[Diseño y límites](paper-broker.md) · [Informe y evidencia](paper-014-review.md).


## Consolidación 013.2 — riesgo matemático y diagnóstico aprobado

ADR-014 aprobado tras revisión externa satisfactoria de 013.1. Motor puro,
contratos internos, observación financiera independiente y separación de relojes
consolidados, conservando código y pruebas byte por byte. La frontera mantiene
planes diagnósticos y autorización operativa false; no cambia FastAPI/React/SQLite.
Persistencia de planes/bloqueos, apertura efectiva, observaciones posteriores a
apertura, reconciliación, revalidación transaccional y separación de salidas
intradiarias/ciclos diarios deberán resolverse en 014/015. [Límites](risk-013.2-review.md).
013 consolidado; 014 Paper Trading siguiente etapa pendiente de autorización.

## Prompt 013 — motor puro independiente

`app/risk/{config,types,market,daily,protection,engine}.py` recibe contratos explícitos,
revalida entradas y produce RiskAssessment/OrderPlan y RiskValidation público.
No depende de FastAPI, HTTPX, Ollama, scheduler, sesiones administrativas o SQLite;
adaptadores leen SymbolRules/Ticker sin red. Configuración fija del backend, sin
overrides del LLM/HTTP/UI. Sin ejecución o cambios en módulos aprobados.
[Diseño, idempotencia y límites](risk-engine.md). Persistencia y revalidación
transaccional, PaperBroker y monitor quedan pendientes de 014/015.
ADR-014 pendiente de revisión externa. Los estados que siguen son históricos.

## Prompts 012/012.1 — frontera consolidada en 012.2

Implementación aprobada bajo ADR-013 para el alcance local actual. Configuración
independiente `core/security_config.py`, estado por aplicación `core/sessions.py`,
dependencias y frontera ASGI `core/security.py`, contratos `schemas/auth.py` y
routers auth/diagnostic. La frontera autentica gateway antes de recibir cuerpo;
estado acotado y concurrente. React usa cookie HttpOnly y CSRF en memoria mediante
proxy exacto Vite. No se mezcla sesión administrativa con sesión financiera SQLite.
Sin cambios ORM, migraciones, código LLM/market/forecasting congelado o perfiles.
Ejecutor diagnóstico real ausente; la inyección interna se prueba con transporte
simulado. Operación financiera y supervisión real HTTP pendientes de etapa 015.
[Detalles y amenazas](security.md), [consolidación y pruebas](security-012.2-review.md).
OpenAPI declara cookie/CSRF y gateway independientes; React revalida al recuperar
foco. Sesiones opacas con digest, 1800 s inactividad y 28800 s absolutos, rotación
y revocación, sin renovación tras rechazos. Validación manual 9/9 comunicada por
la responsable/revisión externa; pruebas avanzadas interactivas pendientes de 018.
012 consolidada; 013 motor de riesgo es siguiente etapa pendiente de autorización.
Los apartados siguientes conservan estados históricos.

## Consolidación 011.8 — componente LLM aprobado, sin operación

ADR-012 aprobado externamente por la responsable solo para selección fundamentada
011.7, Qwen3 2048 grounded-v1. El backend ofrece ambas acciones y construye los
textos; el LLM selecciona acción/texto; el validador exige pareja exacta. Python
no selecciona la acción ni ejecuta referencia u órdenes. El perfil/evidencia
experimental permanecen intactos, incluidos sus indicadores false y fecha null.

No se aprueban las versiones libres. Son pendientes el gateway autenticado,
riesgo, Paper, ciclo/scheduler, persistencia operativa de contexto/herramientas/
opciones/propuesta, reconstrucción integral y dashboard. La futura integración
requerirá configuración operativa expresamente autorizada. [Informe](llm-011.8-review.md).
[Rúbrica y roadmap](academic-rubric.md); no se implementa 012 en esta consolidación.

## Prompt 011.7 - selección fundamentada independiente

Resultados reales: compatibilidad 1/1, conocidos 10/10 y E-H 4/4 válidos y
fundamentados; todas las selecciones coincidieron con la referencia. Cero reparaciones,
truncamiento o aborto; RAM mínima 3.053 GiB. 933 pruebas por cada modo, sin fallos.
Propuesta solo para revisión externa de selección restringida, sin aprobación operativa.

Nueva arquitectura: herramientas reales -> hechos verificados -> dos textos
construidos por backend -> selección de acción y texto completo por Qwen3 ->
validación independiente de pertenencia y correspondencia. Sin fallback o reparación.
Ambas acciones compatibles siempre disponibles, orden alfabético independiente
de referencia. El texto no es redacción libre ni evidencia de razonamiento privado.
Perfil grounded-v1 separado; v4/v5 y evidencia histórica intactos. Límites 2048,
512, 180 s, 4.75/1.5 GiB y CPU conservados. Sin autorización financiera.
[Informe 011.7](llm-011.7-review.md). ADR-012 pendiente de revisión externa.


## Servicio LLM interno — Prompt 011, bajo revisión

`app/llm/{config,client,errors,context,prompts,tools,validation,service,diagnostics}.py`
separa transporte local restringido, identidad fijada, contexto preparado protegido,
tool calling nativo y generación JSON con contrato aprobado. Herramientas sin E/S,
conversaciones aisladas, límites de tiempo/tamaño y errores explícitos sin fallback.
No se conecta a FastAPI, SQLite, MEXC, cartera operativa ni ejecución. No hay endpoint
LLM ni autenticación del gateway todavía. [Diseño y límites](llm-integration.md).
Flujo real observado con v3: 5/6 propuestas válidas; 3B sin seleccionar por fallos de
fecha/calidad. La validación estructural no aplica transiciones financieras: un
HOLD_CASH con BTC puede pasar el esquema y deberá rechazarse por el futuro riesgo.
Los apartados siguientes conservan el estado histórico de las etapas anteriores.

## Inferencia aprobada — Prompts 010/010.1, consolidación 010.2

ADR-011 aprobado tras revisión externa satisfactoria comunicada por la responsable.
577 pruebas oficiales Windows, paridad histórica y tensor idéntico entre rutas;
Prediction persistida corresponde con la certificada y las 21 velas recuperadas
coinciden integralmente. Las garantías de 010.1 no se atribuyen a evidencia 010 previa.
La siguiente etapa es Ollama local, aún sin iniciar; no hay agente operativo completo.

`app/forecasting/{config,model,artifacts,inference,service,errors,diagnostics}.py`
separa arquitectura, integridad, carga explícita, transformaciones, ensemble,
persistencia y diagnóstico offline. `ForecastService.initialize()` carga los cinco
originales una vez por instancia; `predict(MarketSnapshot)` utiliza solo returns20.
`predict_and_save` termina inferencia antes de la transacción breve del repositorio.
Sin carga por imports/arranque FastAPI ni endpoint nuevo. Paridad histórica CPU y
reapertura SQLite verificadas; sin ciclo del agente, LLM, riesgo, scheduler o simulador.
[Detalles](forecasting-integration.md). Los apartados siguientes conservan antecedentes
y arquitectura objetivo.

## Mercado implementado — Prompt 009

`app/market/{config,client,errors,types,normalization,indicators,service,diagnostics}.py`
separa configuración, GET públicos, resultados internos, validación temporal, indicadores
y persistencia. No está conectado al arranque de FastAPI ni al frontend. MarketService
obtiene el corte del servidor antes de adquirir velas, valida toda la ventana y calcula
MarketSnapshot antes de abrir una transacción corta SQLite del lote. Regla/ticker son
consultas separadas. Recuperación histórica explícita sin fallback operativo automático.
No hay llamadas al modelo, LLM, riesgo ni simulador. Cuatro endpoints MEXC públicos
verificados realmente, con una base temporal migrada; pruebas sintéticas separadas.
[Diseño y evidencia](market-integration.md), ADR-010 aprobado en Prompt 009.2 tras
revisión externa de 009/009.1. Cliente público consolidado: GET /api/v3/time,
/api/v3/klines, /api/v3/exchangeInfo y /api/v3/ticker/price. Normalización OHLCV,
exclusión de abiertas, continuidad/antigüedad, 20 rendimientos desde 21 cierres, SMA20,
distancia y volatilidad muestral. Persistencia atómica/idempotente y diagnóstico de
comparación integral del lote original completo, separado de la ventana predictiva.
501 pruebas aprobadas. La evidencia real de 009 no demuestra retroactivamente la
comparación integral añadida en 009.1; no se repiten consultas en 009.2.
Siguiente etapa: ensemble LSTM congelado, pendiente de autorización y auditoría de artefactos.
Los apartados siguientes conservan antecedentes de las etapas aprobadas anteriores.

## Persistencia implementada — Prompt 008

`app/db/{base,models,types,session,repositories,finalization}.py` separa ORM,
conversiones exactas, conexiones, cuatro repositorios y finalización transaccional.
Diez tablas, incluyendo sessions; migración Alembic explícita en backend/migrations.
El estado live es un singleton opcional; sesiones replay mantienen carteras independientes.
No hay inicialización de cartera/estado, endpoints nuevos ni migración automática.
SQLite garantiza claves y exclusión de ciclos; repositorios validan coherencia cruzada.
La finalización persiste contratos ya construidos sin calcular cantidades ni patrimonio.
[Diseño completo](database-design.md), aprobado para la infraestructura de persistencia
en Prompt 008.2 tras revisión externa de 008/008.1. Diez entidades ORM y migración inicial
e958db89272a consolidadas, con 335 pruebas verificadas. SQLAlchemy síncrono, dinero exacto
en TEXT y transacciones explícitas BEGIN IMMEDIATE; índices únicos parciales aseguran
idempotencia. Decisiones, órdenes, cartera y ciclos se confirman atómicamente; decisiones
fallidas, correlación de eventos y recuperación de evidencia también están verificadas.
Las invariantes cruzadas de repositorios pueden eludirse mediante SQL directo.
Integración MEXC es la siguiente etapa, pendiente de autorización; no se inicia aquí.
Los apartados objetivo y antecedentes siguientes conservan el contexto de etapas previas.

Arquitectura objetivo con base React/TypeScript y FastAPI implementadas. Salud y configuración están disponibles; los contratos Pydantic y enumeraciones de Prompts 007/007.1 están aprobados y consolidados en Prompt 007.2, con 188 pruebas verificadas, sin servicios financieros. Ollama será un servicio local separado. El diagrama representa componentes objetivo, no integración existente.

```mermaid
flowchart TD
  UI[React] --> API[FastAPI autenticado]
  M[MEXC público] --> V[Validación de velas cerradas]
  V --> F[Cálculo de variables]
  F --> L[LSTM]
  L --> C[Contexto estructurado]
  C --> G[Gateway autenticado]
  G --> O[Ollama local]
  O --> J[Validación de propuesta JSON]
  J --> R[Riesgo determinista]
  R --> P[Simulador Paper]
  P --> DB[SQLite]
  API --> A[Orquestador y programador]
  A --> V
  DB --> API
```

React se comunica exclusivamente con backend. `api` expone controles y consultas; `core` configuración y seguridad; `schemas` contratos; `db` persistencia; `market` datos y variables; `forecasting` modelo; `llm` gateway y validación; `agent` orquestación/programación; `trading` riesgo y simulación; `evaluation` replay y métricas. LSTM pronostica, LLM propone, riesgo autoriza y simulador ejecuta.

Fronteras: mercado y respuesta LLM son datos no confiables. Validar formato, tipos, símbolo, fecha de vela y acciones. Gateway requiere API key privada independiente; administrador autenticado para control/configuración. Cookie HttpOnly y CSRF son propuestas. Ollama en loopback, sin exposición a Internet; secretos solo en servidor, nunca React/VITE ni logs. Herramientas propuestas de solo lectura: get_market_snapshot, get_portfolio_state, get_reference_signal; limitadas al instante de decisión, sin secretos, comandos ni capacidad de ordenar.

Persistencia propuesta: market_candles, agent_runs, agent_state, predictions, decisions, paper_orders, portfolios, equity_snapshots, error_events. Transacciones atómicas para orden y cartera; restricción persistente de idempotencia por vela y sesión/cartera. Esquema definitivo pendiente. Recuperación conserva cartera y evita duplicados después de reiniciar.

Concurrencia prevista: serializar ciclos de una cartera, coordinar programador y controles, impedir solapamientos y respaldar exclusión con restricciones en SQLite. Registrar estado, errores y reintentos limitados con espera creciente; pausar nuevas decisiones ante fallos persistentes.

Live Paper: datos actuales, una decisión por vela diaria cerrada y precios disponibles en el instante; convención exacta de ejecución pendiente. Replay: reloj simulado, decisión al cierre t, ejecución propuesta en apertura t+1, valoración al cierre t+1, sin datos futuros y con carteras separadas. No acelerar la frecuencia diaria para aparentar nuevas observaciones.

## Contratos implementados — Prompt 007

`schemas/{common,market,prediction,decision,trading,portfolio,agent,events}.py`
separa entrada LLM, datos normalizados, autorizaciones y registros backend. No hay ORM
ni rutas financieras. [Relaciones y límites](data-contracts.md), [catálogo API](api-contracts.md).


El diseño inicial del catálogo API fue aprobado mediante revisión técnica externa.
La siguiente etapa es persistencia SQLite, pendiente de autorización; no se inicia
Prompt 008 ni se implementan rutas financieras durante esta consolidación.

# Contratos de datos — Prompt 007

## 017.A - contratos historicos internos

ReplayIdentity incorpora LINEAR_REFERENCE exclusivamente en contratos historicos; Strategy operativo conserva sus tres valores originales. OriginalClose preserva timestamps originales, incluido el de 16:00 UTC; no cambia MarketCandle operativo. Manifest, DecisionView, PhaseProof y recibos historicos son internos, sin rutas HTTP o credenciales Live Paper. CASH es un benchmark separado sin orden/decision ficticia. [Protocolo](experimental-protocol-v1.md).

## 015.B — autorización interna separada

LiveAuthorization distingue el recibo interno operativo por runtime, generación y evidencias persistidas; no es un contrato HTTP consumible. ObservationRequest admite REAL_MARKET como dato, que no confiere permisos. Quote, reglas, propuesta y contexto se contrastan con evidencia propia antes de mover fondos. OrderPlan, RiskAssessment, ProtectiveExitAssessment y ProposalResult conservan su semántica diagnóstica. [Frontera](agent-live-paper.md).

## Corrección 015.A.1 — ejecución financiera unificada

FinancialExecution es un contrato nuevo de la API de agente, todavía bajo revisión;
PaperOrder y los contratos públicos históricos conservan bytes. Cada ejecución
corresponde a un único recibo con movimiento confirmado. Incluye identidad,
posición, origen, cantidad, referencia/fill, costos, flujo de efectivo, PnL aplicable,
fechas UTC, políticas/escenario y referencia de evidencia realmente persistidos.
No se inventan predicción, propuesta o ciclo para una protección. No se expone la
autorización interna como credencial. Campos no aplicables son null y dinero se
serializa como cadena. [Contrato y correspondencia](agent-015a.1-review.md).

## Actualización 015.A — integración controlada

Contratos públicos originales, planes de riesgo y ProposalResult intactos. Nuevos contratos internos y ContextRequest opaco vinculan permisos a generación; ningún campo diagnóstico adquiere autoridad operativa.

[Diseño, contratos y límites](agent-orchestration.md) — [Informe y verificaciones](agent-015a-review.md).


## Consolidación 014.2 — autorización interna de prueba aprobada

ADR-015 aprobado en simulación controlada. Contratos públicos e internos del ZIP
014.1 intactos. Las fases persistidas acreditan secuencia backend, no autenticación
por UUID/hash ni autorización operativa. Referencia se deriva de posición persistida;
HOLD válido persiste NO_ORDER/NOT_APPLICABLE sin authorized_quantity, orden,
movimiento o PnL realizado. Señales y protecciones conservan procedencia propia.
Se mantienen diagnostic_only=true, operational_authorization=false y authorized=false
en detecciones. No se habilita mercado ni LLM operativo. Integración, reinicio de
proceso y ciclo siguen pendientes de 015. [Informe](paper-014.2-review.md).

## Actualización 014.1 — contratos internos y NO_ORDER

SignalRequest añade execution_phase_id opcional, ligado a decisión sin quote y
posterior incorporación de precio mediante el backend; no es una afirmación causal
autenticada por su UUID. HOLD válido conserva RiskValidation.NOT_APPLICABLE sin
authorized_quantity y persiste AgentDecision.NO_ORDER con recibo sin importes ni
orden. Contratos públicos permanecen byte por byte intactos. Reconciliación valida
correspondencia del recibo con decisión/riesgo y cursor temporal recuperable.
[Detalle y límites](paper-broker.md) · [Informe 014.1](paper-014.1-review.md).

## Actualización Prompt 014 — simulación controlada

Contratos públicos aprobados intactos. SignalRequest, ObservationRequest y SimulationAuthorization son internos de app/trading. Una autorización no es una entrada pública ejecutable ni un hash autenticador. Las detecciones conservan authorized=false; la procedencia de protección se persiste sin LLMProposal ficticia.

[Diseño y límites](paper-broker.md) · [Informe y evidencia](paper-014-review.md).


Implementados exclusivamente como esquemas Pydantic v2 en `backend/app/schemas/`.
No son entidades ORM, servicios, una máquina de estados ni evidencia financiera.
Diseño aprobado para la etapa de contratos en Prompt 007.2 tras revisión técnica
externa de Prompts 007/007.1; no aprueba parámetros de ADR-004/005.

## Convenciones y fronteras

Todos los contratos nuevos rechazan campos adicionales. El esquema de salud no cambia.
Los identificadores UUID son suministrados por el futuro backend: estos modelos no
fabrican IDs, versiones de modelo, predicciones ni timestamps.

Dinero, precios, cantidades y costos usan Decimal finito. Se aceptan cadenas decimales,
enteros y objetos Decimal; se rechazan bool y float para evitar introducir aproximaciones
binarias. JSON de salida usa cadenas (ejemplo sintético: `"0.00000001"`). JSON Schema de
validación admite número o cadena según Pydantic; la validación adicional restringe los
números a enteros. JSON Schema no representa necesariamente validadores personalizados
ni invariantes entre campos; no sustituye la validación Pydantic. El esquema de serialización declara cadenas. OpenAPI futuro deberá
usar el esquema de salida y documentar esta restricción de entrada. Estos modelos aún
no forman parte del OpenAPI servido porque no hay endpoints nuevos.

Rendimientos, distancia, volatilidad y pronósticos usan float finito; aceptan números,
no bool ni cadenas numéricas. Pronósticos no se recortan, incluso por debajo de -1.
Contadores/latencias son enteros estrictos no negativos, en milisegundos.
Texto acotado a 1000 caracteres; reason además rechaza contenido solo de espacios.
El límite 1000 es una propuesta técnica para respuestas breves, no financiera.

Fechas de vela y objetivo son date. Instantes requieren zona horaria y se normalizan
a UTC; no se consulta el reloj real. Una vela interna cerrada representa
`[open_time, close_time)`, medianoche UTC a medianoche siguiente, exactamente un día.
La integración deberá verificar los timestamps y semántica originales de MEXC y
normalizarlos; este contrato no prueba cierre efectivo, disponibilidad ni antigüedad.
No se realizan llamadas externas en esta etapa.

## Relaciones y separación de responsabilidades

MarketCandle es el dato normalizado, no la respuesta cruda del exchange.
MarketSnapshot es contexto interno: 20 rendimientos cronológicos, cierre e indicadores.
La continuidad, orden real y fórmulas quedan en market; los indicadores no entran al LSTM.
Prediction referencia la vela observada y el objetivo del día siguiente, con versión
obligatoria suministrada por el integrador. SeedPredictions permite resultados individuales
opcionales de 101/202/303; no calcula el ensemble ni presupone su agregación.

LLMProposal es entrada no confiable: exclusivamente action, symbol, candle_date y reason.
Valida JSON real sin coerción de fecha numérica, datetime, acción o justificación.
Desde JSON la fecha exige cadena YYYY-MM-DD y queda como date. Desde Python
admite date nativo o cadena ISO, pero rechaza datetime. Ambos modos permiten
reconstrucción con model_dump/model_dump_json, incluso en decisiones anidadas.
El futuro gateway deberá detectar claves JSON duplicadas antes de validar:
un parser convencional puede conservar solo el último valor. No se implementa gateway. No acepta cantidad, precio,
autorización, leverage, identificadores de orden ni claves. La coincidencia con contexto
real será responsabilidad del orquestador. No existe gateway implementado.

RiskValidation es salida del backend. REJECTED exige código o detalle no vacío. Los códigos no pueden contener
solo espacios y usan default_factory para su lista. El rechazo no puede llevar cantidad, ni siquiera cero. NOT_APPLICABLE tampoco lleva cantidad.
Solo APPROVED puede incluir cantidad no negativa; la ejecución exige cantidad positiva.
No se evalúa exposición, saldo, transición, pérdida diaria o antigüedad.

AgentDecision correlaciona ciclo, cartera, predicción y orden mediante UUID. Propuesta,
acción y riesgo pueden faltar en un fallo temprano. El benchmark puede registrar una
acción sin propuesta LLM. Una propuesta presente debe coincidir con fecha y acción.
EXECUTED requiere BUY/SELL, orden y riesgo aprobado con cantidad positiva. Los demás
resultados prohíben referencia a orden ejecutada. NO_ORDER exige HOLD y NOT_APPLICABLE.
REJECTED exige RiskValidation REJECTED y representa rechazo del motor de riesgo.
Fallos de formato o validación de propuestas se registrarán como FAILED y ErrorEvent;
la clasificación operativa de métricas permanece pendiente. Solo en Live Paper
el registro no puede preceder a la decisión; en replay pertenecen a relojes distintos. La consistencia entre registros distintos exige
verificación futura; un UUID no prueba existencia de su entidad.

PaperOrder representa exclusivamente ejecución simulada con cantidad/precio/importe
positivos y costos no negativos. No tiene campos de exchange real. El motor futuro
verificará importe bruto, precisión, mínimos y redondeos. El deslizamiento informado
no se volverá a descontar si ya está incorporado al precio de ejecución.

Portfolio distingue efectivo, posición y patrimonio. Precio ausente se expresa con null;
sin BTC, patrimonio es obligatorio e igual al efectivo, sin exigir precio.
Si hay BTC y falta precio, patrimonio debe ser null; con BTC y precio, patrimonio
es obligatorio. No se calcula automáticamente. EquitySnapshot aplica las mismas reglas
y separa instante de valoración de registro. No se calculan saldos ni patrimonio aquí.
El motor deberá verificar `equity = cash + quantity_btc * valuation_price`, costo promedio,
convenciones de redondeo con posición valorada y reconciliación de órdenes/costos. Capital inicial requerido
50,000 USDT y comisión 0% permanecen requisitos para inicialización y ejecución futuras;
los esquemas de registro no crean carteras ni fijan defaults financieros.

AgentRun representa un ciclo de sesión/cartera. Terminal exige fin no anterior al inicio;
IN_PROGRESS prohíbe fin y latencia total. COMPLETED exige candle_date y decision_id,
pero no orden. FAILED y CANCELLED pueden carecer de vela y decisión. Un fallo antes de
obtener vela admite fecha null. Replay requiere reloj simulado explícito; Live lo prohíbe.
Tiempo simulado y momentos reales no se comparan. La futura clave de idempotencia será
sesión/cartera + símbolo + fecha de vela, con alcance y restricción persistente por definir;
los fallos sin fecha no inventan clave de vela.
AgentState RUNNING exige session_id y portfolio_id; STOPPED puede conservar
referencias previas. No define transiciones ni estado inicial por defecto.

ErrorEvent es un registro backend con correlación opcional y mensaje seguro. Los códigos
MARKET_UNAVAILABLE/MARKET_RATE_LIMITED cubren CP-01; MARKET_STALE CP-02;
LLM_UNAVAILABLE CP-03; LLM_INVALID_JSON CP-04; AUTH_REJECTED CP-05;
INSUFFICIENT_BALANCE CP-06; DUPLICATE_CYCLE CP-07; BACKEND_RESTARTED CP-08;
AGENT_STOPPED CP-09. INTERNAL_FAILURE cubre fallos internos restantes.
No se incluyen payloads crudos, headers, trazas ni campos de credenciales.
La estructura no garantiza ausencia de secretos en texto libre: logging y API deberán
sanitizar y evitar exponer entradas de validación, tokens y respuestas completas.

## Enumeraciones consolidadas

- Action: BUY, SELL, HOLD_POSITION, HOLD_CASH.
- AgentStatus: STOPPED, RUNNING, PAUSED.
- RunStatus: IN_PROGRESS, COMPLETED, FAILED, CANCELLED.
- ExecutionMode: LIVE_PAPER, HISTORICAL_REPLAY.
- RiskResult: APPROVED, REJECTED, NOT_APPLICABLE.
- OrderSide: BUY, SELL.
- DecisionResult: EXECUTED, NO_ORDER, REJECTED, FAILED, CANCELLED.
- Severity: INFO, WARNING, ERROR, CRITICAL.
- Strategy: LSTM_REFERENCE, LLM_AGENT, BUY_AND_HOLD.
- EventCode: catálogo estable descrito arriba y definido en events.py.

Valores JSON iguales a sus nombres. Estados e invariantes son decisiones de diseño
aprobadas y consolidadas para esta etapa en Prompt 007.2; no implementan transiciones,
concurrencia, scheduler, autenticación, persistencia ni operaciones.

## Catálogo de campos

Generado a partir de los esquemas implementados. Obligatorio significa que la clave debe
estar presente; `null` solo se admite cuando figura explícitamente. Sin default de reloj,
ID ni valor financiero. Los defaults de colecciones vacías son independientes por instancia.

### MarketCandle

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| symbol | Sí | `{"const": "BTCUSDT", "type": "string"}` |
| interval | Sí | `{"const": "1d", "type": "string"}` |
| candle_date | Sí | `{"format": "date", "type": "string"}` |
| open_time | Sí | `{"format": "date-time", "type": "string"}` |
| close_time | Sí | `{"format": "date-time", "type": "string"}` |
| open | Sí | `{"gt": 0, "type": "string"}` |
| high | Sí | `{"gt": 0, "type": "string"}` |
| low | Sí | `{"gt": 0, "type": "string"}` |
| close | Sí | `{"gt": 0, "type": "string"}` |
| volume_base | Sí | `{"ge": 0, "type": "string"}` |
| volume_quote | No | `{"anyOf": [{"ge": 0, "type": "string"}, {"type": "null"}]}` |

### MarketSnapshot

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| symbol | Sí | `{"const": "BTCUSDT", "type": "string"}` |
| candle_date | Sí | `{"format": "date", "type": "string"}` |
| close | Sí | `{"gt": 0, "type": "string"}` |
| returns20 | Sí | `{"items": {"gt": -1, "type": "number"}, "maxItems": 20, "minItems": 20, "type": "array"}` |
| sma20 | Sí | `{"gt": 0, "type": "string"}` |
| sma20_distance | Sí | `{"type": "number"}` |
| volatility20 | Sí | `{"ge": 0, "type": "number"}` |

### SeedPredictions

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| seed_101 | No | `{"anyOf": [{"type": "number"}, {"type": "null"}]}` |
| seed_202 | No | `{"anyOf": [{"type": "number"}, {"type": "null"}]}` |
| seed_303 | No | `{"anyOf": [{"type": "number"}, {"type": "null"}]}` |

### Prediction

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| prediction_id | Sí | `{"format": "uuid", "type": "string"}` |
| symbol | Sí | `{"const": "BTCUSDT", "type": "string"}` |
| observed_candle_date | Sí | `{"format": "date", "type": "string"}` |
| target_date | Sí | `{"format": "date", "type": "string"}` |
| predicted_return | Sí | `{"type": "number"}` |
| model_version | Sí | `{"maxLength": 1000, "minLength": 1, "type": "string"}` |
| generated_at | Sí | `{"format": "date-time", "type": "string"}` |
| inference_ms | No | `{"anyOf": [{"minimum": 0, "type": "integer"}, {"type": "null"}]}` |
| seed_predictions | No | `{"anyOf": [{"$ref": "#/$defs/SeedPredictions"}, {"type": "null"}]}` |

### LLMProposal

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| action | Sí | `{"$ref": "#/$defs/Action"}` |
| symbol | Sí | `{"const": "BTCUSDT", "type": "string"}` |
| candle_date | Sí | `{"format": "date", "type": "string"}` |
| reason | Sí | `{"maxLength": 1000, "minLength": 1, "type": "string"}` |

### RiskValidation

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| result | Sí | `{"$ref": "#/$defs/RiskResult"}` |
| rejection_codes | No | `{"items": {"maxLength": 1000, "minLength": 1, "type": "string"}, "type": "array"}` |
| detail | No | `{"anyOf": [{"maxLength": 1000, "minLength": 1, "type": "string"}, {"type": "null"}]}` |
| authorized_quantity | No | `{"anyOf": [{"ge": 0, "type": "string"}, {"type": "null"}]}` |
| validated_at | Sí | `{"format": "date-time", "type": "string"}` |

### AgentDecision

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| decision_id | Sí | `{"format": "uuid", "type": "string"}` |
| run_id | Sí | `{"format": "uuid", "type": "string"}` |
| portfolio_id | Sí | `{"format": "uuid", "type": "string"}` |
| candle_date | Sí | `{"format": "date", "type": "string"}` |
| mode | Sí | `{"$ref": "#/$defs/ExecutionMode"}` |
| prediction_id | No | `{"anyOf": [{"format": "uuid", "type": "string"}, {"type": "null"}]}` |
| llm_proposal | No | `{"anyOf": [{"$ref": "#/$defs/LLMProposal"}, {"type": "null"}]}` |
| action | No | `{"anyOf": [{"$ref": "#/$defs/Action"}, {"type": "null"}]}` |
| risk | No | `{"anyOf": [{"$ref": "#/$defs/RiskValidation"}, {"type": "null"}]}` |
| result | Sí | `{"$ref": "#/$defs/DecisionResult"}` |
| order_id | No | `{"anyOf": [{"format": "uuid", "type": "string"}, {"type": "null"}]}` |
| decided_at | Sí | `{"format": "date-time", "type": "string"}` |
| recorded_at | Sí | `{"format": "date-time", "type": "string"}` |

### PaperOrder

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| order_id | Sí | `{"format": "uuid", "type": "string"}` |
| decision_id | Sí | `{"format": "uuid", "type": "string"}` |
| portfolio_id | Sí | `{"format": "uuid", "type": "string"}` |
| symbol | Sí | `{"const": "BTCUSDT", "type": "string"}` |
| side | Sí | `{"$ref": "#/$defs/OrderSide"}` |
| quantity_btc | Sí | `{"gt": 0, "type": "string"}` |
| execution_price | Sí | `{"gt": 0, "type": "string"}` |
| gross_amount | Sí | `{"gt": 0, "type": "string"}` |
| commission | Sí | `{"ge": 0, "type": "string"}` |
| slippage_cost | No | `{"anyOf": [{"ge": 0, "type": "string"}, {"type": "null"}]}` |
| executed_at | Sí | `{"format": "date-time", "type": "string"}` |
| candle_date | Sí | `{"format": "date", "type": "string"}` |
| mode | Sí | `{"$ref": "#/$defs/ExecutionMode"}` |

### Portfolio

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| portfolio_id | Sí | `{"format": "uuid", "type": "string"}` |
| mode | Sí | `{"$ref": "#/$defs/ExecutionMode"}` |
| strategy | Sí | `{"$ref": "#/$defs/Strategy"}` |
| base_currency | Sí | `{"const": "BTC", "type": "string"}` |
| quote_currency | Sí | `{"const": "USDT", "type": "string"}` |
| initial_capital | Sí | `{"gt": 0, "type": "string"}` |
| cash | Sí | `{"ge": 0, "type": "string"}` |
| quantity_btc | Sí | `{"ge": 0, "type": "string"}` |
| average_entry_price | No | `{"anyOf": [{"gt": 0, "type": "string"}, {"type": "null"}]}` |
| valuation_price | No | `{"anyOf": [{"gt": 0, "type": "string"}, {"type": "null"}]}` |
| equity | No | `{"anyOf": [{"ge": 0, "type": "string"}, {"type": "null"}]}` |
| updated_at | Sí | `{"format": "date-time", "type": "string"}` |

### EquitySnapshot

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| equity_snapshot_id | Sí | `{"format": "uuid", "type": "string"}` |
| portfolio_id | Sí | `{"format": "uuid", "type": "string"}` |
| mode | Sí | `{"$ref": "#/$defs/ExecutionMode"}` |
| valued_at | Sí | `{"format": "date-time", "type": "string"}` |
| cash | Sí | `{"ge": 0, "type": "string"}` |
| quantity_btc | Sí | `{"ge": 0, "type": "string"}` |
| valuation_price | No | `{"anyOf": [{"gt": 0, "type": "string"}, {"type": "null"}]}` |
| equity | No | `{"anyOf": [{"ge": 0, "type": "string"}, {"type": "null"}]}` |
| recorded_at | Sí | `{"format": "date-time", "type": "string"}` |

### AgentRun

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| run_id | Sí | `{"format": "uuid", "type": "string"}` |
| session_id | Sí | `{"format": "uuid", "type": "string"}` |
| portfolio_id | Sí | `{"format": "uuid", "type": "string"}` |
| symbol | Sí | `{"const": "BTCUSDT", "type": "string"}` |
| mode | Sí | `{"$ref": "#/$defs/ExecutionMode"}` |
| candle_date | No | `{"anyOf": [{"format": "date", "type": "string"}, {"type": "null"}]}` |
| status | Sí | `{"$ref": "#/$defs/RunStatus"}` |
| started_at | Sí | `{"format": "date-time", "type": "string"}` |
| finished_at | No | `{"anyOf": [{"format": "date-time", "type": "string"}, {"type": "null"}]}` |
| simulated_at | No | `{"anyOf": [{"format": "date-time", "type": "string"}, {"type": "null"}]}` |
| total_ms | No | `{"anyOf": [{"minimum": 0, "type": "integer"}, {"type": "null"}]}` |
| decision_id | No | `{"anyOf": [{"format": "uuid", "type": "string"}, {"type": "null"}]}` |

### AgentState

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| status | Sí | `{"$ref": "#/$defs/AgentStatus"}` |
| mode | Sí | `{"$ref": "#/$defs/ExecutionMode"}` |
| portfolio_id | No | `{"anyOf": [{"format": "uuid", "type": "string"}, {"type": "null"}]}` |
| session_id | No | `{"anyOf": [{"format": "uuid", "type": "string"}, {"type": "null"}]}` |
| last_candle_date | No | `{"anyOf": [{"format": "date", "type": "string"}, {"type": "null"}]}` |
| changed_at | Sí | `{"format": "date-time", "type": "string"}` |
| reason | No | `{"anyOf": [{"maxLength": 1000, "minLength": 1, "type": "string"}, {"type": "null"}]}` |

### ErrorEvent

| Campo | Obligatorio | Tipo JSON / referencia |
|---|---|---|
| event_id | Sí | `{"format": "uuid", "type": "string"}` |
| code | Sí | `{"$ref": "#/$defs/EventCode"}` |
| severity | Sí | `{"$ref": "#/$defs/Severity"}` |
| component | Sí | `{"maxLength": 1000, "minLength": 1, "type": "string"}` |
| message | Sí | `{"maxLength": 1000, "minLength": 1, "type": "string"}` |
| timestamp | Sí | `{"format": "date-time", "type": "string"}` |
| session_id | No | `{"anyOf": [{"format": "uuid", "type": "string"}, {"type": "null"}]}` |
| run_id | No | `{"anyOf": [{"format": "uuid", "type": "string"}, {"type": "null"}]}` |
| portfolio_id | No | `{"anyOf": [{"format": "uuid", "type": "string"}, {"type": "null"}]}` |
| decision_id | No | `{"anyOf": [{"format": "uuid", "type": "string"}, {"type": "null"}]}` |
| order_id | No | `{"anyOf": [{"format": "uuid", "type": "string"}, {"type": "null"}]}` |
| retryable | No | `{"anyOf": [{"type": "boolean"}, {"type": "null"}]}` |


## Relojes y entradas temporales — ajuste 007.1

Diseño aprobado para la etapa de contratos en Prompt 007.2:

| Campo | Semántica |
|---|---|
| candle_date, target_date | Fechas UTC de mercado |
| generated_at | Momento real de generación del pronóstico |
| decided_at, validated_at | Momentos efectivos de decisión y validación |
| executed_at, valued_at | Momentos efectivos de ejecución y valoración |
| recorded_at | Momento real de registro |
| started_at, finished_at | Tiempos reales de procesamiento |
| simulated_at | Reloj histórico explícito |

En Live Paper los instantes efectivos usan reloj real; en Historical Replay usan reloj
simulado. No se comparan recorded_at y decided_at/valued_at en replay. En Live se
conserva registro posterior o igual al instante efectivo. Inicio y fin siempre usan
el mismo reloj real y conservan su orden. No se implementa reloj ni scheduler.

Instant valida antes de las conversiones Pydantic: acepta datetime con zona o cadena
con fecha, T, hora con segundos, fracción opcional y Z u offset HH:MM explícito;
normaliza a UTC. Rechaza números Unix, cadenas numéricas, booleanos, fechas sin hora y
valores sin zona. MEXC deberá convertir sus timestamps en el adaptador futuro. No se
consulta datetime.now para contratos históricos ni se fijan fechas de evaluación.

EquitySnapshot exige equity_snapshot_id UUID suministrado por backend, sin generador
por defecto; permite desempate estable propuesto con valued_at, sin tabla ni índice.
Las etiquetas de obligatoriedad indican presencia de clave; las invariantes pueden
exigir valores no nulos condicionalmente aunque el campo tenga default null.


## Consolidación y límites — Prompt 007.2

13 modelos Pydantic, enumeraciones y generación JSON Schema aprobados; 188 pruebas
verificadas. El código coincide con el ZIP 007.1 aprobado y no se modifica aquí.
Quedan pendientes integridad referencial, consistencia entre decisiones/ciclos/órdenes
persistidas, idempotencia persistente, reconciliación monetaria y de patrimonio,
normalización externa, detección de claves JSON duplicadas y sanitización de errores y
texto libre. No se implementan en esta consolidación. SQLite es la siguiente etapa.

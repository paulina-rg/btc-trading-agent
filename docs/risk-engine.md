# Motor determinista de riesgo — Prompt 013

## 017.A.1 - correcciones para revision externa

No cambian wrappers ni helpers matematicos compartidos respecto a 017.A. La frontera historica valida proteccion antes de consumirla, control, referencia, bloqueo y exposicion antes del fill, y actualiza el bloqueo inmediatamente despues. BUY rechaza de antemano una infraccion causada por costos; SELL/proteccion permitidos conservan su fill aunque costos activen bloqueo. Contratos tipados sustituyen SimpleNamespace en la entrada financiera nativa. [Equivalencia y regresiones](replay-017a.1-review.md).

## 017.A - matematicas compartidas, autorizacion separada

La frontera historica comparte diagnostic_plan y diagnostic_protection; _plan y validate_protection conservan sus contratos y modelos por defecto. Se adaptaron exclusivamente los constructores internos de resultados, sin cambiar las formulas o risk-v1. NativePlanInput representa acciones nativas, sin fabricar una respuesta LLM. Los planes conservan diagnostic_only=true; no se otorga operational_authorization a diagnosticos anteriores. Observaciones historicas: apertura, nivel protector modelado antes del fill y cierre posterior; bloqueos previos persisten. [Detalles](replay.md).

## 015.B — procedencia operativa verificada

Se añade un scope interno acotado a la transacción Live Paper para validar las observaciones exactas verificadas por el broker. Fuera de ese scope, assess y observación diagnósticos continúan rechazando MEXC_TICKER. No cambian política, sizing, costos, protección o campos de autorización diagnósticos. [Diseño y regresiones](agent-live-paper.md).

## Actualización Prompt 014 — simulación controlada

El broker controlado reevalúa assess contra cartera, estado, día y protección persistidos. No modifica código/pruebas de risk ni sus campos diagnósticos. Valida observaciones posteriores a apertura antes de valorar; revalida costos y restricciones y persiste el resultado en una transacción. Excepciones de salida bloqueada pendientes.

[Diseño y límites](paper-broker.md) · [Informe y evidencia](paper-014-review.md).


`backend/app/risk/` implementa planificación pura, sin endpoints, red, procesos,
órdenes ni cambios de cartera. ADR-014 aprobado para planificación y diagnóstico
en Prompt 013.2, tras revisión independiente satisfactoria de 013.1. La aprobación
expresa de parámetros en Prompt 013 no autoriza operar Paper o dinero real.

## Consolidación vigente — Prompt 013.2

Se aprueban política versionada, Decimal, dimensionamiento/costos/exposición,
planes previos, transiciones de pérdida diaria, separación de relojes, validación
de valoración, detección diagnóstica y rechazo de procedencia/frescura no aprobadas.
Se conserva el código aprobado, sin nuevas funciones o cambios de pruebas.
`diagnostic_only=true`, `operational_authorization=false` y `authorized=false`
en detecciones permanecen vigentes. RiskValidation.APPROVED no basta para modificar
una cartera. [Procedencia de aprobación y verificaciones](risk-013.2-review.md).

Limitación adicional comunicada por revisión externa: una observación puntual
adquirida un segundo antes del instante efectivo del plan puede conservar
eligible=true en diagnóstico, con authorized=false. No existe posición operativa
persistida ni orden ejecutada. Antes de integrar protección operativa se exigirá
apertura efectiva verificada y rechazo de toda observación anterior a ella. La
elegibilidad diagnóstica actual no demuestra ese requisito; no se modifica aquí.

014/015 deben completar persistencia/recuperación de planes y bloqueo diario,
referencias diarias verificables, revalidación transaccional, reconciliación exacta
de efectivo/cantidad/costos/patrimonio y ausencia de duplicados; frescura operativa
de ticker y reglas vigentes de cantidad/incremento/precisión; apertura efectiva,
temporalidad de observaciones SL/TP y separación entre supervisión intradiaria y
ciclos diarios; prioridad de controles humanos/protección, gaps, excepciones de
salidas durante bloqueo y PAUSED, monitor y autorización operativa del ciclo.
Evaluación financiera fuera de muestra pendiente de 017, sin usar TE para ajustes.
No se aprueban esas excepciones o integraciones por asociación. Los apartados de
013/013.1 que siguen conservan su contexto histórico.

## Corrección vigente — Prompt 013.1

La revisión externa comunicada validó dimensionamiento/costos/exposición y detectó
cuatro problemas de relojes, orden de valoración diaria, elegibilidad protectora
y procedencia de frescura. Corregidos sin cambiar `config/risk.json`, fingerprint
o fórmulas financieras. ADR-014 continúa pendiente de revisión externa.
[Informe y evidencia nuevos](risk-013.1-review.md); evidencia 013 intacta.

## Política aprobada y justificación

`config/risk.json` usa cadenas decimales exactas y ruta fija del backend.
`RiskPolicy` es inmutable, exige todos los campos y rechaza extras, claves JSON
duplicadas, bool, floats financieros, NaN, Infinity y parámetros no aprobados.
No existen overrides del entorno, frontend o LLM. SHA-256 del JSON ordenado
validado identifica valores y representaciones; no es firma ni credencial.

| Parámetro | Valor aprobado |
| --- | --- |
| Mercado / monedas | BTCUSDT Spot, BTC / USDT |
| Capital inicial | 50000 USDT |
| Presupuesto por entrada | 0.01 del patrimonio validado |
| SL / TP desde entrada estimada | 0.04 / 0.08 |
| Exposición máxima al autorizar | 0.50 |
| Pérdida diaria sobre referencia UTC | 0.02 |
| Antigüedad desde cierre diario | 86400 segundos y última vela correcta |
| Deslizamiento adverso por lado | 0.0005 |
| Comisión OFFICIAL / SENSITIVITY por lado | 0.0000 / 0.0005 |
| Estado inicial / ejecución | STOPPED / exclusivamente Paper |
| Posiciones / dirección | Una, long-only, sin recompra, shorts ni leverage |
| Modelo / supervisión futura | Diario UTC / 60 segundos, sin scheduler |
| Ambos niveles OHLC sin orden temporal | SL primero |

El 1% presupuesta pérdida al stop, no inversión del 1%. SL 4% es margen fijo
propuesto para activo volátil y estrategia diaria, sin optimalidad estadística
demostrada ni pérdida máxima garantizada. TP 8% da relación teórica 2:1 antes de
costos; costos adversos y ventas por señal modifican el resultado efectivo.
Exposición 50% limita concentración al entrar; el movimiento posterior puede
superarlo y se detecta/bloquea sin liquidar automáticamente. El 2% diario incluye
pérdidas realizadas y no realizadas, sin garantía ante gaps, fallos o precios
no observados. Long-only corresponde a Spot sin préstamos. La comisión de
sensibilidad es supuesto experimental, no tarifa MEXC vigente garantizada.
No se seleccionaron parámetros mediante backtest, rentabilidad o TE.

## Contratos y resultado

`config.py`: política y Decimal acotado. `types.py`: CostScenario, Identity,
ExecutionQuote, MarketConstraints, DailyRiskState, PositionProtection, RiskContext,
OrderPlan, RiskAssessment y ProtectiveExitAssessment. `market.py`: adaptadores
sin red de SymbolRules/Ticker. `daily.py`: referencia/transiciones puras.
`protection.py`: detección puntual/OHLC independiente. `engine.py`: `assess`.
`observation.py`: `observe_finances(FinancialObservationContext, policy)`, independiente
de vela, predicción y propuesta. Devuelve FinancialObservationAssessment con
validez, estado diario conservado o derivado, indicador de actualización y códigos.
ReplayTiming separa corte histórico efectivo de procesamiento real opcional.

Modelos internos congelados, sin extras; contratos públicos anidados se
reconstruyen al evaluar para rechazar mutaciones y objetos sin validación.
No cambian los 13 contratos públicos, EventCode, ORM, índices ni migraciones.
Entrada que incumple el contrato produce error de validación; contexto tipado
incompatible produce REJECTED con código estable y sin fallback.

APPROVED lleva cantidad positiva BUY/SELL y plan completo; REJECTED carece de
cantidad/plan; NOT_APPLICABLE solo corresponde a HOLD compatible con contexto
válido. Se reutiliza RiskValidation explícitamente. Nunca se declara EXECUTED o
se crea PaperOrder. Hash del contexto completo y de los importes vincula estado,
identidades, estrategia, propuesta, fecha, precio, escenario y política; no
reemplaza autenticación ni reserva/revalidación transaccional.

## Decimal, fórmulas y redondeo

Dinero y parámetros usan Decimal sin pasar por float. Entradas: hasta 30 cifras,
exponente -18 a 18 y magnitud <=1e18; resultados derivados: hasta 110 cifras,
exponente -120 a 60. Son límites técnicos de representación. Contexto local
nuevo de 100 dígitos, Emin=-999/Emax=999, independiente de precisión, traps y
redondeo globales. Los float preexistentes de pronóstico/indicadores son datos
sin intervenir en dimensionamiento. Divisiones no terminantes usan 100 dígitos.

```text
P_buy=P*(1+s); P_sell=P*(1-s)
gross=Q*execution_price; commission=gross*f
buy_debit=gross+commission; sell_credit=gross-commission
slippage_cost=Q*abs(execution_price-P) [informativo; no volver a descontar]
R=E*0.01; SL=P_buy*0.96; TP=P_buy*1.08
D=P_buy*(1+f); C_stop=SL*(1-s)*(1-f); L=D-C_stop
Q_risk=R/L; Q_cash=cash/D; Q_committed=E*0.50/D
Q_exposure_post=0.50*E/(P+0.50*(D-P))
Q_candidate=min(Q_risk,Q_cash,Q_committed,Q_exposure_post,
                max_quantity si existe,max_notional/P_buy si existe)
Q=floor(Q_candidate/step)*step
post_cash=cash-Q*D; market_value=Q*P
post_equity=post_cash+market_value; post_exposure=market_value/post_equity
estimated_stop_loss=Q*L
estimated_target_profit=Q*(TP*(1-s)*(1-f)-D)
net_reward_risk=estimated_target_profit/estimated_stop_loss
```

La cota posterior resuelve la desigualdad de exposición considerando patrimonio
reducido por costos. Solo se cuantiza cantidad, siempre hacia abajo; no se
redondean precios, comisiones o importes a centavos en este modelo. Precisión
monetaria queda separada como metadato: si el broker futuro cuantiza, deberá
recalcular restricciones con importes efectivos. Se revisan cantidad final,
mínimos, máximos, efectivo, débito comprometido, riesgo y exposición. Nunca se
eleva Q para alcanzar mínimos. SELL exige cierre completo divisible por step;
si deja polvo o excede máximos, se rechaza sin venta parcial.

## Cartera, tiempo y acciones

Se valida sesión/cartera/modo/estrategia, monedas, capital inicial, fechas,
patrimonio positivo y `E=cash+quantity*valuation_price`. Con BTC: entrada media
y valoración obligatorias. Sin BTC: equity=cash y sin entrada media. Con posición,
valoración y timestamp deben corresponder explícitamente al quote suministrado;
el motor no reescribe carteras incoherentes ni actualiza valoración silenciosamente.

Sin BTC: BUY evalúa entrada; HOLD_CASH mantiene; SELL/HOLD_POSITION rechazan.
Con BTC: SELL evalúa cierre completo; HOLD_POSITION mantiene; BUY/HOLD_CASH
rechazan. No hay recompras ni short. La discrepancia del LLM con referencia
es admisible: riesgo no decide señal. La referencia congelada conserva las
condiciones estrictas `predicted_return > 0.0005 AND close > sma20`.
Buy & Hold permanece pendiente de 017.

Reloj efectivo y decisión UTC explícitos, sin consultar reloj del sistema.
Vela diaria debe ser la del día anterior tanto al decidir como al validar:
exactamente 86400 segundos no legitima una vela que dejó de ser última cerrada.
Snapshot, propuesta, predicción y objetivo deben corresponder. En LIVE_PAPER la
generación real sigue entre cierre y decisión real. HISTORICAL_REPLAY exige
`c.close_time <= replay_timing.data_cutoff <= decision_at <= effective_at`.
Prediction.generated_at conserva su instante real y no se compara con la decisión
simulada; si hay processed_at real, generated_at no puede ser posterior a este.
Sin esa evidencia real no se declara certificada su cronología. Datos y tiempos
de quote/valoración son efectivos en replay; generación y procesamiento pertenecen
al reloj real. No se modifica Prediction ni se inventan fechas históricas.
Estas comprobaciones no demuestran ausencia de leakage en todo el pipeline;
procedencia de ventanas completas pendiente de 017, sin ejecutar replay/backtest.

Quote y contexto distinguen REAL_MARKET, SYNTHETIC_DIAGNOSTIC e
HISTORICAL_DIAGNOSTIC. `freshness_scope` debe corresponder al ámbito diagnóstico
y al origen: SYNTHETIC para fixtures; REPLAY para histórico y modo replay. Texto
no vacío e intervalo numérico solos no prueban una política aprobada. Todo
MEXC_TICKER queda bloqueado con OPERATIONAL_FRESHNESS_UNAPPROVED, incluso si se
construye directamente con texto, intervalo o ámbitos arbitrarios. No se introduce
umbral operativo. Planes aprobados son diagnósticos (`diagnostic_only=true`),
con `operational_authorization=false`; ni fixtures ni reglas históricas certifican
reglas MEXC actuales. Ámbito real no admite quote sintético; reglas sintéticas no
se presentan como reglas verificadas del histórico. Los campos son metadatos del
backend, no credenciales: la futura frontera deberá verificar procedencia real y
configuración, sin confiar en declaraciones externas. Edad desde adquisición no
certifica último intercambio. Frescura sintética 60 s no es la supervisión futura.

## Día UTC, protección y bloqueos

Referencia diaria explícita de medianoche con evidencia identificada. Primera
cartera sin operaciones puede usar capital inicial identificado por el llamante;
el motor no infiere antecedentes ni fabrica evidencia. No se toma equity actual
como nueva referencia en cada evaluación ni se utiliza máximo intradiario.
`loss=max(0,reference_equity-current_equity)`; fracción=loss/reference_equity.
Desde 2% inclusive, observe_day conserva bloqueo aun al recuperarse equity.
Se validan identidad, día, reloj monotónico, importes y activación. Cambio de día
requiere nueva referencia verificable. Roundtrip serializado no equivale a
persistencia SQLite; captura, recuperación e integridad operativas son 014/015.

Antes de derivar pérdidas nuevas, observe_finances valida referencia/identidad y
cartera exacta; con BTC requiere precio no futuro, vigente según criterio
diagnóstico explícito y coincidente con valoración y timestamp de cartera. Usa
el instante efectivo de adquisición/valoración, sin antedatarlo o sustituirlo por
procesamiento. Observación inválida conserva solo el estado previo validado, con
`daily_state_updated=false`, sin nuevo bloqueo ni desbloqueo. Referencia futura,
de otra identidad o inválida no se devuelve como auténtica. Un estado de otro día
puede conservarse como evidencia anterior, sin autorizar el día actual. El motor
no reinicializa referencias. Efectivo se valora sin ticker a reloj efectivo; BUY
sigue exigiendo quote válido. HOLD_CASH válido no necesita ticker. Esta observación
es independiente de la acción o validez temporal de la propuesta diaria; una
propuesta inválida no impide detectar una pérdida financiera válida, y tampoco
se utiliza para inventar una venta protectora.

Plan BUY incluye SL/TP/cantidad/presupuesto antes de autorizar. Detección puntual
no depende de inferencia ni propuesta: <=SL detecta STOP_LOSS, >=TP TAKE_PROFIT.
Valida identidad/posición/política/escenario y niveles derivados. OHLC exige vela
terminada y propiedad/protección durante todo el intervalo; primero distingue
apertura ya cruzada, con posible gap adverso si open<SL. Sin cruce inicial,
ambos extremos alcanzados implican SL primero. No asume venta al precio del stop
ni fija precio ejecutable de gaps. Supervisión puntual y OHLC no observan eventos
temporales idénticos.

Detección, evidencia, elegibilidad y autorización se separan. `condition_detected`
puede conservar un cruce puntual obsoleto, futuro o potencial como diagnóstico;
`evidence_valid=false` y códigos explican su invalidez. `eligible=true` exige plan
compatible, observación financiera válida, vigente y de procedencia diagnóstica
coherente, sin bloqueos. La función independiente recibe FinancialObservationContext,
sin requerir Prediction/LLM; sin evidencia financiera nunca es elegible. No basta
con campos de precio/tiempo o una declaración externa de elegibilidad. Toda
detección lleva authorized=false; elegibilidad no autoriza ejecución ni certifica
reglas de mercado o revalidación transaccional. STOPPED, PAUSED y bloqueo
diario impiden autorizaciones. Se conserva intención independiente sin cambiar
propuesta original, convertir HOLD en SELL ni inventar fallback ante LLM inválido.
La función independiente permite detectar sin propuesta; el motor diario exige
contexto diario válido para autorizar, conservando intención/evidencia financiera
independientes aun si rechaza la propuesta.

Siguen pendientes excepciones para salidas protectoras/voluntarias durante
bloqueo, salidas durante PAUSED y prioridad definitiva. Bloquear salidas puede
mantener posición expuesta: no se garantiza protección ni liquidación automática.

## Mercado y ejecución futura

Fuente primaria consultada sin solicitudes al mercado:
[MEXC Spot exchangeInfo](https://mexcdevelop.github.io/apidocs/spot_v3_en/#exchange-information).
La documentación identifica baseSizePrecision como mínimo, sin confirmar stepSize.
Importes mínimos/máximos se mantienen separados de precisión monetaria/cantidad.
La evidencia histórica 009 no verifica incremento/aplicabilidad completa:
adaptador devuelve verified=false. No se deriva retícula de baseAssetPrecision
ni se certifican reglas actuales. Fixtures con step son explícitamente sintéticas.

La reserva existente y finalización BEGIN IMMEDIATE/savepoint correlacionan ciclo,
decisión, orden y cartera, con unicidad por vela y cartera activa. No cambian.
014 deberá revalidar transaccionalmente estado, saldo, posición, autorización,
identidades, precio, costos, cantidad y duplicados. Un plan antiguo no autoriza
indefinidamente. Salidas intradiarias pueden requerir extensión explícita del
registro: no se crean ciclos diarios duplicados ni cambian índices en 013.

Pendientes: PaperBroker, monitor, persistencia de planes/bloqueos, reconciliación,
precio de gaps, valoración/liquidación final de replay y rentabilidad. Sin nuevos
datos MEXC, inferencias LLM o backtests. Evidencia y ejemplos exactos en
[informe 013](risk-013-review.md) y `docs/evidence/risk-013-*.json`.

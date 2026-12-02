# Paper Broker v1 — Prompt 014

## 017.A.1 - correcciones para revision externa

La correccion afecta solo al ledger experimental separado; PaperBroker y Live Paper conservan comportamiento y bytes de 017.A. Se comparten diagnostic_plan, movement, reference_action y diagnostic_protection, sin afirmar reutilizacion integral del broker. Store verifica que cada movimiento provenga de una fase comprometida, no de una etiqueta del llamador. [Convencion de gaps y post-fill](experimental-protocol-v1.1.md).

## 017.A - proteccion del dia de entrada en frontera propia

PaperBroker, stage_decision/bind_execution y LiveBroker conservan sus contratos y bytes. La nueva frontera de replay verifica checkpoints, decision comprometida, opening vinculado, posicion, recibo y proteccion previa a OHLC; admite el dia de entrada solo con esa evidencia. No relaja la desigualdad temporal operativa ni permite OHLC en Live Paper. [Diseno y contabilidad reutilizada](replay.md).

## 015.B — reutilización transaccional

LiveBroker reutiliza el dispatch financiero original con controles, evidencia y frescura revalidados en la misma transacción. Se extrae la reconstrucción UTC común, se separa el tipo de autorización/lectura y se corrige la observación de inicialización fuera de medianoche usando observe_day existente. Los defaults controlados y todas las fórmulas se conservan. [Cambios y pruebas](agent-015b-review.md).

## Actualización 015.A — integración controlada

El broker y frontera temporal originales conservan bytes. IntegratedTestBroker añade controles de generación, posición y frescura dentro de su transacción. PersistentTestSimulation permite reinicio de procesos solo en directorios propios con procedencia y lease. Sin base operativa real.

[Diseño, contratos y límites](agent-orchestration.md) — [Informe y verificaciones](agent-015a-review.md).


## Consolidación vigente 014.2 — ADR-015 aprobada para simulación controlada

La responsable comunica revisión independiente satisfactoria de 014.1 y aprueba
ADR-015 solo para carteras y SQLite aislados. Código y tests se conservan byte
por byte con el ZIP aprobado, sin cambios funcionales. [Informe](paper-014.2-review.md).
La revisión externa ejecutó 323 pruebas combinadas (148 broker + 175 riesgo) en
18.26 s, y 323 con -O en 17.85 s; su regresión general no se completó. Las tres
ejecuciones completas anteriores de 1349 son del entorno Windows de Codex.
La consolidación registra nuevas comprobaciones locales separadamente.

Se aprueban referencia estricta derivada de BTC persistido y rechazo de acciones
incompatibles, con discrepancias legítimas del LLM; causalidad decisión/quote y
fases persistidas para igualdad de timestamps; HOLD válido como NO_ORDER sin orden,
cantidad autorizada, movimiento o PnL realizado; precio puntual en Live Paper y
OHLC solo en replay controlado, con cursor que impide ejecución retrospectiva.
Se conservan SL primero, bloqueos y ausencia de timestamps intravela inventados.

Se consolidan broker_accounts, broker_daily, broker_receipts, broker_positions,
broker_clocks y broker_signal_phases, con política/escenario fijos por cartera.
Cadena intacta: e958db89272a → b01400000001 → b01410000001. BEGIN IMMEDIATE,
savepoints, revalidación, posiciones/protección/bloqueo persistentes, idempotencia,
atomicidad y reconciliación mantienen un único movimiento canónico y separan
órdenes diarias de eventos protectores. Recuperación aprobada solo dentro del
contexto aislado todavía vivo mediante nuevas conexiones e instancias.

Permanecen diagnostic_only=true, operational_authorization=false y authorized=false
en detecciones de riesgo. Ningún plan diagnóstico es credencial operativa.
No se habilita ejecución con mercado real ni siquiera en Paper, LLM operativo,
scheduler, monitor, endpoints o dashboard. 014 consolidado; 015 requiere autorización.

Pendientes explícitos, sin resolverlos en esta consolidación:

- 015: frescura ticker, reglas MEXC, referencia diaria verificable, excepciones de
  salida bloqueada, PAUSED y prioridad operativa de protección; integración segura
  LSTM/Qwen3/riesgo/broker, scheduler, monitor 60 s y endpoints autenticados.
- 015: recuperación de base persistente después de reiniciar el proceso, sin
  duplicación, pérdida de bloqueos o fabricación de protección. No se declara
  recuperación operativa integral después de reiniciar FastAPI.
- 017: el broker exige posición anterior al inicio del intervalo OHLC. Definir
  convención causal verificable para proteger durante el mismo día de apertura
  t+1, sin futuro ni extremos previos a la entrada; evaluación financiera independiente.

La responsable amplía expresamente la excepción de almacenamiento a 014.2,
incluidas verificaciones y commit local, tras informar C inferior a 4 GiB.
No cambia el mínimo permanente. La sección 014.1 siguiente es un antecedente.

## Antecedente 014.1 — estado anterior a la aprobación de 014.2

Esta sección prevalece sobre los antecedentes de 014 que siguen debajo.
Se corrigen cuatro grupos: integridad de referencia, causalidad de ejecución,
HOLD/NO_ORDER y protección temporal (modo e intervalos). ADR-015 sigue pendiente.
[Informe 014.1](paper-014.1-review.md), reproducciones iniciales y evidencia nueva
`docs/evidence/paper-014.1-*.json`. La responsable autoriza expresamente omitir
el mínimo de almacenamiento también para 014.1; no es cambio permanente de ADR-006.

La acción de referencia se deriva de Prediction, snapshot y BTC **persistido**:
pronóstico > 0.0005 y cierre > SMA20 son estrictos. Cuando ambas se cumplen,
BUY sin BTC o HOLD_POSITION con BTC; en otro caso HOLD_CASH sin BTC o SELL con BTC.
Contradicción produce REFERENCE_ACTION_MISMATCH, sin reparación silenciosa ni
propuesta Qwen3 inventada. LLM_AGENT puede discrepar. `trading/signals.py`
concentra el predicado. DecisionContext también exige metadatos/model_version y
corte de cartera propios del gateway; no se reutiliza directamente ni se modifica.
Pruebas contrastan ambos predicados congelados en los límites estrictos.

BUY/SELL exige quote.acquired_at posterior a decision_at. Igualdad necesita dos
fases backend: `stage_decision` acepta SignalRequest **sin quote** y sin execution_phase_id;
solo después del commit, `bind_execution` incorpora ExecutionQuote y devuelve la
solicitud vinculada con execution_phase_id. El UUID no autentica: se verifica
registro, solicitud exacta, quote vinculado, orden real de registro y huella de
cartera/estado/día/revisión temporal. Valoración o control posterior invalida la
fase pendiente. Un booleano o UUID arbitrario no es prueba suficiente. Quote
anterior puede sostener valoración independiente válida, pero no ejecutar esa señal.
En replay, apertura t+1 igual al cierre exclusivo de t usa esas fases, sin datos
high/low/close de t+1 en la decisión ni cambios de Prediction.generated_at.
Esta frontera no certifica procedencia integral de ventanas ni implementa replay.

NOT_APPLICABLE con HOLD válido produce decisión y recibo NO_ORDER, sin cantidad
autorizada, PaperOrder, autorización de ejecución, movimiento o PnL realizado.
AgentRun finaliza coherentemente y se conserva idempotencia. HOLD_CASH en efectivo
no exige quote; HOLD_POSITION conserva protección/entrada/BTC, valora con evidencia
válida y conserva detección protectora independiente, sin convertirse en SELL.
Incompatibilidad, datos inválidos y bloqueos conservan rechazo. Reconciliación
contrasta recibo, decisión y riesgo. La etiqueta histórica SIGNAL_EXIT en un
recibo sin lado no cuenta como venta: decisión y side determinan movimiento;
acción y origen completos permanecen en solicitud/resultado. HOLD sintético no
acredita ciclos autónomos académicos.

LIVE_PAPER solo ejecuta protección puntual; `protect` con vela se rechaza.
HISTORICAL_REPLAY permite OHLC completo posterior a apertura, procesado exactamente
en su cierre disponible, con observación/quote de ese cierre y precio igual a
candle.close para valorar. Fill protector modelado conserva open/SL/TP, prioridad
de apertura y SL primero; se registra intervalo y disponibilidad, sin hora inventada.

`broker_clocks` persiste marca de evaluación, revisión, último evento e intervalo
consumido. Una valoración/control posterior no puede retrocederse refrescando
acquired_at de una vela antigua. Valoración al cierre permite protección en esa
misma fase solo si quote/procedencia coinciden; no después de avanzar el reloj.
Control incompatible durante el intervalo impide sus fills. Intervalo válido se
consume también sin cruce o con protección bloqueada. Repetición exacta recupera
recibo; otro evento no puede consumirlo otra vez. Rollback incluye el cursor.

Migración aditiva b01410000001 sobre b01400000001; anteriores intactas. Añade
broker_clocks y broker_signal_phases. Para carteras 014 siembra marca LEGACY
conservadora desde máximos persistidos, sin fabricar fase ni alterar finanzas.
No autoriza fills OHLC en igualdad con esa marca antigua. Recuperación y
reconciliación verifican cursor, recibos y fases. Downgrade pierde esas pruebas
causales y solo se prueba en SQLite temporal; no se migra la base operativa.

Se conservan las 1280 pruebas. Ajustes explícitos de fixtures: quote un microsegundo
posterior a decisión, BUY de referencia con ambas condiciones y metadatos temporales
en recibos rechazados. No se elimina cobertura ni se modifica riesgo, contratos
públicos, dependencias o evidencia 014. Importes OFFICIAL/SENSITIVITY, bloqueos y
pendientes financieros se conservan. Sin operación, MEXC/Ollama, scheduler, TE o 015.

Implementación autorizada de simulación controlada. ADR-015 pendiente de revisión
externa. Solo bases SQLite temporales creadas internamente; ningún servidor,
endpoint financiero, ciclo autónomo, scheduler, MEXC u Ollama operativo.
Las operaciones sintéticas no acreditan ciclos académicos ni rentabilidad.

## Política y alcance

Se conserva risk-v1 y `config/risk.json` byte por byte. Fingerprint:
`e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`.
Capital 50000 USDT; presupuesto 1%; SL 4%, TP 8%; exposición máxima 50%;
pérdida diaria 2%; slippage adverso 0.0005 por lado; comisión OFFICIAL cero y
SENSITIVITY 0.0005 por lado. Long-only, sin leverage, shorts, recompras,
llenados parciales, límites ni polvo silencioso. Una posición por cartera.

La responsable instruyó omitir el límite de almacenamiento para esta tarea.
Es excepción puntual; no modifica permanentemente AGENTS.md ni ADR-006.
No se instalan dependencias ni se eliminan archivos personales.

## Arquitectura y frontera

`app/trading/boundary.py` crea `TemporaryDirectory` bajo `.cache/paper-014` en D
y migra una base nueva, sin aceptar rutas, banderas de aprobación o bases
operativas. `ControlledSimulation` y `PaperBroker` requieren una capacidad interna
de construcción; una etiqueta SYNTHETIC por sí sola no crea esa capacidad.
El contexto cierra todos los engines antes de eliminar su directorio temporal.
`boundary.broker()` abre otra conexión/instancia sobre la misma base controlada,
para recuperación y pruebas de concurrencia dentro de la vida de la sesión.
No se ofrece adopción de bases de una sesión anterior ni ruta de recuperación
arbitraria. No se usa `data/runtime/agent.sqlite3` como fallback.

Esto es aislamiento de aplicación y prevención de uso accidental. No protege
frente a intérpretes, procesos o SQL locales privilegiados. Las pruebas de
corrupción utilizan deliberadamente ese acceso privilegiado y no representan
una API admitida. Sin nueva frontera operativa de 015 no se deben adoptar estas
bases ni conectar el broker a datos reales.

`contracts.py` define SignalRequest, ObservationRequest y una representación
interna SimulationAuthorization. `accounting.py` contiene matemática contable;
`service.py` coordina validación, persistencia y finalización;
`reconciliation.py` reconstruye el historial. Se adapta la distribución orientativa
para mantener una única coordinación transaccional y reutilizar detección y
planificación del módulo risk, cuyos archivos y pruebas permanecen intactos.

Ningún método público consume una autorización o un OrderPlan suministrado como
credencial. `signal` reconstruye contratos, carga cartera/estado/día/protección
persistidos y vuelve a ejecutar `risk.assess` con el precio actual solicitado.
La cartera y el estado del contexto diagnóstico anterior no sustituyen lo
persistido. Se contrastan de nuevo restricciones, cantidades e importes antes
de crear el movimiento. La autorización registra identidad completa, solicitud,
acción, estado financiero y humano, día, política, escenario, quote, restricciones,
plan/detección, posición e instante. Se consume dentro de la misma transacción;
su hash identifica contenido y no autentica al llamante.

Los campos existentes permanecen `diagnostic_only=true`,
`operational_authorization=false` y `authorized=false` en detecciones.
REAL_MARKET y MEXC_TICKER no permiten ejecutar. Las reglas y frescura de fixtures
son explícitamente sintéticas; 60 s de esas fixtures no son política real ni
autorización de un monitor.

## Estado, procedencia y relojes

Inicializar crea efectivo/patrimonio 50000, BTC cero, sin entrada ni posición,
snapshot inicial y STOPPED. No permite reinicializar ni retirar la marca de
cartera administrada. Identidad de sesión, modo, estrategia y escenario queda
fija. OFFICIAL y SENSITIVITY requieren carteras distintas.

LIVE_PAPER usa exclusivamente StateRow singleton `live`, vinculado a esa cartera;
una segunda cartera live necesita otra base controlada. HISTORICAL_REPLAY utiliza
`broker_accounts.replay_status`, aislado por cartera. Cambiar estado es explícito,
monótono en tiempo y no inicia ningún proceso. RUNNING se revalida en la
transacción, incluso si una planificación anterior indicaba RUNNING.

Las señales usan una reserva AgentRun existente, sin relajar índices por vela.
La decisión ejecutada/rechazada se finaliza mediante finalize_in_session.
REFERENCE_ADAPTER se conserva como adaptación en la solicitud; no se almacena
una respuesta LLM ficticia. La propuesta original del LLM se conserva para su
propia señal. Las protecciones usan identidad de posición/evento y no requieren
predicción, LLM, Run ni Decision artificiales.

Se conserva ReplayTiming, generated_at real y el reloj efectivo independiente.
La referencia de ejecución se revalida: un plan calculado antes no fija un fill
al cierre previo ni obliga a usar una cantidad antigua. El broker no implementa
el generador de señales, la reconstrucción de ventanas o el reloj completo de
replay. Eso sigue pendiente de 015/017; no se ejecuta TE ni backtesting.

## Contabilidad exacta

Todos los cálculos usan Decimal con localcontext(ARITHMETIC), sin alterar el
contexto global ni convertir dinero a float. SQLite usa ExactDecimal TEXT.
Los JSON contienen cadenas decimales. Se eliminan ceros finales sin redondear
cuando una cantidad derivada debe atravesar el límite de precisión de risk.

BUY: execution=P×(1+s), gross=Q×execution, fee=gross×f,
debit=gross+fee, cash'=cash−debit, equity'=cash'+Q×P.
SELL: execution=P×(1−s), gross=Q×execution, fee=gross×f,
credit=gross−fee, cash'=cash+credit, Q'=0, equity'=cash'.
Slippage informativo=Q×abs(execution−P); no se descuenta otra vez.
Precio medio=precio ejecutado sin comisión. Costo económico de entrada=
gross de compra+comisión de compra; PnL realizado=crédito neto de venta−costo
económico. Retorno de posición=PnL/costo económico. Valoración sin venta no
realiza PnL, no modifica efectivo/cantidad/entrada ni desplaza SL o TP.
`inspect` distingue PnL no realizado, retorno de cartera y reconciliación.
Las tarifas son supuestos académicos, no todas las condiciones reales de MEXC.

## Protección y día UTC

La apertura persiste en la misma transacción protección, plan original, cantidad,
entrada, costo total, recibo y tiempos efectivo/real. Un índice único parcial
impide dos posiciones abiertas. Se conservan posiciones cerradas y sus niveles.
No hay trailing stop, ampliación de SL ni modificación por predicciones nuevas.

Punto: observación estrictamente posterior a la apertura, adquirida antes o al
evaluar y fresca según fixture. Igual timestamp se rechaza por falta de fase
causal verificable. OHLC: solo intervalo completamente posterior a la apertura
y ya disponible; se rechaza también igualdad con su apertura, conservadoramente,
pues este broker no acepta una prueba de orden intratimestamp.

Se reutiliza detect_protection para intención y elegibilidad, sin consumir su
assessment como permiso. Observación puntual ejecuta al precio observado;
gap de apertura al open; cruce intravela al nivel SL/TP. Apertura cruzada precede
a extremos posteriores, y SL gana ante ambos niveles intravela. El recibo conserva
vela/intervalo, adquisición, evaluación y crossing; el instante efectivo es el
de disponibilidad/evaluación del OHLC completo, no una hora inventada del cruce.
Fill intravela es modelado y no demuestra liquidez histórica a ese precio.
Un gap puede superar el presupuesto de 1%.

STOPPED, PAUSED, bloqueo diario o exceso de exposición impiden ventas también
protectoras: puede quedar exposición abierta. No se liquida ni se sustituye una
orden rechazada. Se conserva detección diagnóstica cuando la evidencia es válida
y el estado humano/diario bloquea. Las excepciones siguen pendientes.

DailyRiskState se persiste por cartera/día con identidad completa. Bloqueo
`loss_fraction >= 0.02` es monótono durante el día y sobrevive otra instancia.
No se sustituye una referencia existente. Capital inicial de cartera nueva
identifica su primera referencia. En días posteriores: efectivo persistido sin
posición acredita referencia al cambio de día; una posición necesita observación
fresca exactamente a medianoche UTC. Un precio posterior no la sustituye.
Obtención real de esa evidencia pendiente de 015. Una apertura que activaría
el bloqueo solo con sus costos se rechaza preventivamente. Una salida válida
que cruza el límite por sus costos se confirma y persiste el bloqueo posterior.
Precios inválidos no cambian cartera ni generan bloqueos nuevos.

## Persistencia, idempotencia y atomicidad

Migración aditiva `b01400000001` sobre `e958db89272a`, histórica intacta.
Cuatro tablas: broker_accounts fija identidad/control/marca de bloqueo;
broker_daily conserva estado diario; broker_receipts conserva solicitudes,
rechazos y movimientos canónicos; broker_positions conserva aperturas/cierres
y planes protectores. FK, PK, índices UNIQUE parciales y CHECK complementan
validación Decimal de aplicación. Las nuevas autorizaciones están dentro del
recibo; no se crean tablas redundantes para copiar el mismo movimiento.

Las órdenes diarias permanecen en paper_orders; su recibo es su representación
canónica para reconciliar y no una segunda operación. Las protectoras solo usan
recibo, sin romper el contrato público PaperOrder. Se relacionan posiciones con
recibos de apertura/cierre y órdenes con decisiones/reservas originales.

Idempotencia vincula UUID, tipo de operación (SIGNAL/PROTECT/VALUE), entrada
original y contexto. Una repetición exacta devuelve recibo previo antes de
evaluar el estado mutable; contenido/tipo distinto es conflicto. Rechazos se
conservan y no se convierten silenciosamente en ejecución. Fallos transaccionales
no dejan recibo; se pueden reintentar. La recuperación no es otra autorización.

BEGIN IMMEDIATE serializa lectura, evaluación y escritura con conexiones
independientes. Savepoint abarca todas las escrituras, incluso si un llamante
interno captura una excepción y confirma una transacción exterior. Fallos de
escritura/commit propagan sin éxito anticipado. Los métodos públicos devuelven
después de commit. No hay llamadas externas dentro de transacciones.

ContextRepository.save_portfolio y finalize_in_session rechazan caminos antiguos
para carteras administradas. before_flush protege escrituras ORM de cartera,
orden, decisión, snapshot y nuevas entidades fuera del contexto interno del
broker. Las carteras históricas no administradas conservan sus contratos.
SQL directo/introspección local puede eludir esta protección y está fuera del
modelo de autorización; no se presenta como seguridad del intérprete.

## Reconciliación y verificación

La reconstrucción exacta parte de 50000 y suma débitos/créditos una sola vez;
verifica efectivo, BTC, patrimonio, movimientos/costos, autorización, posición,
entrada/protección, PnL, órdenes/decisiones/runs, snapshots y contratos diarios.
Una diferencia bloquea nuevas operaciones sin reparar importes ni inventar
protección. Otra instancia lee protección, recibos y bloqueos desde SQLite.

Las suites nuevas cubren contabilidad independiente en ambos escenarios,
protecciones, gaps, procedencia/relojes, reinicio, concurrencia con Barrier,
fallos inyectados, rollback con excepción capturada, migraciones e integridad.
Las verificaciones y ejemplos efectivamente producidos están en
[informe 014](paper-014-review.md) y `docs/evidence/paper-014-*.json`.
Downgrade solo se prueba en bases temporales: elimina las tablas nuevas y
perdería su evidencia financiera. No es una reversión segura de datos operativos.

Pendientes: frescura/reglas MEXC, prioridad definitiva de controles/protección,
excepciones de salida bloqueada y PAUSED, referencia real diaria, ciclo autorizado,
integración operativa LLM, monitor/scheduler, endpoints/dashboard, evaluación
fuera de muestra, convención de cierre final, Buy & Hold, 20 ciclos académicos y
nueve escenarios integrales. No se inicia Prompt 015 ni se aprueba ADR-015.

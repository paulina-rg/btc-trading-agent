# Persistencia SQLite — Prompt 008

## 017.A.1 - correcciones para revision externa

Esquema experimental 2 (application_id 170101): identity, journal compacto, blobs por hash, records append-only con ordinals y hashes, failures y recoveries inmutables. Indices por combinacion/cabeza, stream y fecha/checkpoint; FK de registros a su checkpoint. Una transaccion confirma datos financieros y observacion posterior; lease OS excluye escritores. Inspeccion y exportacion leen incrementalmente. Schema 1 preservado y rechazado explicitamente; ninguna tabla o migracion operativa cambia. [Informe](replay-017a.1-review.md).

## 017.A - persistencia experimental separada

data/experiments/<uuid>/replay.sqlite3 usa application_id 170001 y esquema propio version 1: identity, journal y failures. Checkpoints de fase unicos e inmutables, hash encadenado, transacciones FULL/BEGIN IMMEDIATE y lease OS entre procesos. No hay migracion operativa nueva ni cambio de tablas/ledger previos. La base operativa solo se verifica en modo lectura. [Recuperacion](replay.md).

## Continuación 015.B.1

La referencia diaria se guarda con snapshot histórico reconstruido desde los
recibos anteriores a medianoche y cierre persistido, sin sustituir cartera actual.
Una transacción y clave por cartera/día evitan referencias competidoras. Reloj y
recibos de transporte usan AgentEvidence existente. No se añaden migraciones.

[Informe y evidencia vigente](agent-015b.1-review.md).


## 015.B — identidad de la base operativa

Ruta fija desde raíz: data/runtime/agent.sqlite3, fuera de Git. Lease OS, manifiesto propio e identidad/evidencia persistidas impiden adopción automática y reinicialización. Se comprueban revisión, integridad y claves; cuatro migraciones anteriores intactas, sin nueva migración. La observación inicial se vincula al snapshot a su hora efectiva. [Inicialización y recuperación](agent-live-paper.md).

## Actualización 015.A — integración controlada

Nueva revisión b015a0000001 después de b01410000001: agent_controls (generación/huella/cooldown), agent_evidence (traza por run) y agent_test_provenance (identidad aislada). No duplica status ni modifica las tres migraciones anteriores. No se migra data/runtime.

[Diseño, contratos y límites](agent-orchestration.md) — [Informe y verificaciones](agent-015a-review.md).


## Consolidación 014.2 — persistencia del broker aprobada

ADR-015 aprobado exclusivamente para bases/carteras aisladas. Se consolidan
broker_accounts, broker_daily, broker_receipts, broker_positions, broker_clocks y
broker_signal_phases. Migraciones e958db89272a, b01400000001 y b01410000001 intactas.
Se conservan FK/UNIQUE/CHECK, dinero Decimal TEXT, política/escenario inmutables,
revalidación bajo BEGIN IMMEDIATE, savepoints, idempotencia, atomicidad y
reconciliación exacta, sin duplicar registros monetarios diarios/protectores.
Protecciones, posiciones abiertas/cerradas y bloqueo diario se recuperan dentro
del contexto aislado mediante nuevas conexiones/instancias. Recuperar una base
persistente tras reiniciar el proceso es pendiente de 015: no se declara resuelto
por recuperación en memoria ni por reinicio de FastAPI. No se migra base operativa.
[Consolidación y pruebas](paper-014.2-review.md); se conservan antecedentes siguientes.

## Actualización 014.1 — cursor y fases causales

Revisión aditiva b01410000001 sobre b01400000001, sin modificar migraciones previas.
broker_clocks guarda marca efectiva/revisión/intervalo consumido y evidencia;
broker_signal_phases vincula decisión sin precio con quote incorporado después.
Ambas entidades tienen FK a broker_accounts y guard de escritura administrada.
El upgrade conserva finanzas y siembra cursor LEGACY conservador; no reconstruye
autorización causal antigua. NO_ORDER se relaciona con DecisionRow mediante UUID
en el resultado del recibo y reconciliación, sin tabla monetaria redundante.
Savepoint incluye cursor/recibo/decisión y downgrade temporal elimina evidencia
causal nueva. [Diseño](paper-broker.md) · [Verificación](paper-014.1-review.md).

## Actualización Prompt 014 — simulación controlada

Migración aditiva b01400000001 sobre e958db89272a intacta: broker_accounts, broker_daily, broker_receipts y broker_positions. Recibo canónico único; las órdenes diarias mantienen sus relaciones, las protecciones no fabrican ciclos. BEGIN IMMEDIATE, savepoints, FK, CHECK e índice único de posición abierta. Downgrade pierde las tablas nuevas; solo bases temporales.

[Diseño y límites](paper-broker.md) · [Informe y evidencia](paper-014-review.md).


Diseño aprobado para la infraestructura de persistencia (ADR-009, Prompt 008.2), tras
revisión externa satisfactoria de Prompts 008/008.1. Diez entidades ORM y migración
e958db89272a consolidadas, con 335 pruebas verificadas. Infraestructura síncrona;
no constituye un agente operativo ni aprobación de parámetros financieros pendientes.
Los 13 contratos Pydantic se conservan intactos. No se inicializa una base poblada.

## Fortalecimiento transaccional — Prompt 008.1

La revisión externa comunicada aceptó la arquitectura del ZIP 008 (71 archivos, diez
entidades y 263 pruebas independientes) y detectó inconsistencias adicionales. Esta
corrección conserva contratos, dependencias, esquema SQL e índices. El fortalecimiento
008.1 fue aprobado posteriormente en Prompt 008.2 como actualización del mismo ADR-009.
La aprobación es de infraestructura; no implica aprobación académica ni financiera.

| Estado terminal del ciclo | Decisión permitida | Orden ejecutada |
|---|---|---|
| COMPLETED | EXECUTED, NO_ORDER o REJECTED, obligatoria | Solo con EXECUTED |
| FAILED | FAILED o ausencia | Prohibida |
| CANCELLED | CANCELLED o ausencia | Prohibida |
| IN_PROGRESS | Ninguna decisión final persistida | Prohibida |

EXECUTED exige orden coherente y cartera actualizada del mismo contexto, conservando
sesión, modo, estrategia, capital inicial e identidad. BUY exige quantity_btc estrictamente
mayor que la persistida; SELL exige estrictamente menor. Cantidad autorizada y ejecutada
siguen siendo iguales, sin llenados parciales. No se calcula cuánto comprar/vender ni se
concilia matemáticamente el cambio de posición con la cantidad de la orden: eso pertenece
al futuro motor financiero, junto con saldos, precios, costos, precisión y patrimonio.

NO_ORDER, REJECTED, FAILED y CANCELLED prohíben órdenes. Si aportan cartera, cash,
quantity_btc y average_entry_price deben permanecer idénticos a los persistidos. Pueden
cambiar valoración, equity y timestamp, sin cálculo automático. Un snapshot pasado a
finalización representa el estado final: cash/quantity_btc coinciden con la cartera efectiva
(actualizada o persistida); valuation_price/equity también coinciden cuando valued_at es
igual a updated_at. Valoraciones de instantes distintos pueden diferir. Los snapshots
históricos independientes siguen disponibles mediante EvidenceRepository.save_snapshot,
fuera de la semántica de snapshot final de una transacción.

finish_attempt(run, decision=None) conserva la interfaz previa y permite aportar la decisión
terminal. Delega en finalize_in_session y su savepoint: persiste atómicamente FAILED/FAILED
o CANCELLED/CANCELLED, reconstruyendo decision_id desde la relación inversa. Sin decisión
se admiten fallos tempranos, incluso sin fecha. Un decision_id sin su objeto coherente se
rechaza explícitamente: no se descarta ni se crea una referencia circular. El llamante debe
aportar el registro de decisión; no se adopta implícitamente una decisión ajena ya guardada.
Se verifica identidad, cartera, modo, fecha, resultado y contexto del ciclo activo. Un fallo
con fecha conocida no exige que la vela ya se haya obtenido/persistido. Una predicción
referenciada sí debe existir y corresponder a esa vela.

save_event comprueba existencia y coherencia entre todas las referencias proporcionadas,
incluidos sus ancestros: orden → decisión → ciclo → cartera → sesión. Detecta contextos
incompatibles aunque cada UUID exista, incluso ciclos distintos de la misma cartera.
El evento conserva exactamente las referencias suministradas, sin añadir ancestros;
admite eventos globales y una sola referencia válida. Sanitización externa aún pendiente.

Las nuevas comprobaciones se ejecutan bajo BEGIN IMMEDIATE y los savepoints existentes.
Fallar al escribir decisión, orden, cartera, snapshot o ciclo revierte la operación completa,
también si el llamante captura la excepción y confirma la transacción exterior. No hay
commits ocultos ni llamadas externas. FAILED/CANCELLED liberan la reserva para reintentos
y conservan sus decisiones; COMPLETED sigue bloqueando duplicados. No se define qué
ciclos contarán como válidos en la evaluación ni se implementa pause/stop/scheduler.

## Entidades y relaciones

```mermaid
erDiagram
    sessions ||--o{ portfolios : contiene
    sessions o|--o| agent_state : contexto_live
    portfolios o|--o| agent_state : cartera_activa
    portfolios ||--o{ agent_runs : intentos
    market_candles ||--o{ predictions : observada
    agent_runs ||--o| decisions : resultado
    predictions o|--o{ decisions : referencia
    portfolios ||--o{ decisions : evidencia
    decisions ||--o| paper_orders : simulada
    portfolios ||--o{ paper_orders : evidencia
    portfolios ||--o{ equity_snapshots : valoraciones
    sessions o|--o{ error_events : correlacion
    portfolios o|--o{ error_events : correlacion
    agent_runs o|--o{ error_events : correlacion
    decisions o|--o{ error_events : correlacion
    paper_orders o|--o{ error_events : correlacion
```

| Contrato | Entidad ORM / tabla | Adaptación |
|---|---|---|
| Sin contrato previo | ExecutionSession / sessions | SessionRecord inmutable: UUID, modo, created_at real, etiqueta opcional |
| Portfolio | PortfolioRow / portfolios | Añade session_id obligatorio; sesión, modo, estrategia y capital inicial inmutables al actualizar |
| AgentState | StateRow / agent_state | context_id='live', exclusivamente LIVE_PAPER |
| MarketCandle | CandleRow / market_candles | PK symbol/interval/candle_date; BTCUSDT y 1d |
| Prediction | PredictionRow / predictions | FK a vela observada; objetivo futuro sin FK |
| AgentRun | RunRow / agent_runs | decision_id reconstruido desde decisions.run_id |
| AgentDecision | DecisionRow / decisions | order_id reconstruido desde paper_orders.decision_id |
| PaperOrder | OrderRow / paper_orders | Una ejecución por decisión |
| EquitySnapshot | SnapshotRow / equity_snapshots | PK equity_snapshot_id; valoración sin orden permitida |
| ErrorEvent | EventRow / error_events | Referencias opcionales; las no nulas deben existir |

MarketSnapshot es contexto transitorio y no añade otra tabla. LLMProposal,
RiskValidation y SeedPredictions se guardan como JSON validado dentro de sus registros.
Los repositorios reconstruyen contratos anidados mediante Pydantic y retornan contratos,
SessionRecord o ausencia explícita, nunca ORM público. No hay respuestas crudas ni blobs.
Los servicios futuros deben sanitizar textos libres: Pydantic no detecta secretos dentro
de un mensaje. No se implementa todavía esa sanitización completa.

## Tipos y relojes

ExactDecimal almacena TEXT decimal fijo, sin exponente, sin ceros fraccionarios finales
ni punto sobrante, con todo cero representado como `0`. Ejemplos: `1.000` → `1`,
`1E+3` → `1000`, `0.0000100` → `0.00001`. Usa format(decimal, 'f') y recorte textual,
sin normalize(), aritmética, contexto de precisión ni float. Preserva el valor numérico
exacto y None; reconstruye Decimal. No conserva la escala original como metadato.
Rechaza bool, float, tipos incompatibles, NaN e infinitos. Se prueban muchos dígitos
significativos bajo un contexto Decimal de baja precisión y roundtrip ORM en disco.

TEXT no proporciona orden numérico ni SUM/AVG exactos. No usar CAST a REAL ni aritmética
SQL para dinero. Positividad, OHLCV y patrimonio condicional se validan reconstruyendo
los contratos en cada escritura de repositorio; no se inventan CHECK numéricos sobre
TEXT. Fórmulas, saldos, costos, precisión, mínimos y redondeo quedan al motor financiero.

UUIDText guarda UUID canónico con guiones/minúsculas y recupera UUID. Date usa
YYYY-MM-DD y recupera date. UTCInstant exige datetime consciente y guarda
`YYYY-MM-DDTHH:MM:SS.ffffff+00:00`, con seis decimales y UTC uniforme, comparable
cronológicamente como texto; recupera datetime con zona. Convierte offsets a UTC.
FiniteFloat rechaza NaN e infinitos; Pydantic valida también semillas JSON. Enumeraciones
usan valores aprobados (iguales a sus nombres actuales), mediante VARCHAR y CHECK.
No se generan IDs ni relojes en esta capa.

Se conserva ADR-008: candle_date/target_date son fechas UTC de mercado; generated_at,
started_at, finished_at, recorded_at y created_at son instantes reales de procesamiento
o registro. decided_at, risk.validated_at, executed_at y valued_at son efectivos;
en replay usan el reloj simulado explícito simulated_at, sin compararlos con recorded_at.
La vela representa [medianoche UTC, medianoche siguiente). MEXC comprobará el cierre
efectivo. No se fijan fechas definitivas de evaluación.

## Configuración y transacciones

DatabaseSettings es independiente de Settings HTTP. Lee SQLITE_PATH y
SQLITE_BUSY_TIMEOUT_MS del proceso, sin cargar .env. La ruta relativa predeterminada
data/runtime/agent.sqlite3 se resuelve contra la raíz real del repositorio, sin depender
de cwd. Las pruebas inyectan rutas temporales. Importar módulos no crea carpetas ni bases;
make_engine crea explícitamente la carpeta y la primera conexión crea el archivo.
FastAPI no importa ni inicializa esta infraestructura ni ejecuta migraciones al arrancar.

Todas las conexiones, incluidas migraciones, activan foreign_keys=ON, synchronous=FULL
y busy_timeout (5000 ms por defecto, configurable entre 0 y 60000 ms). El timeout limita
cada espera de bloqueo; no es un límite total de transacción ni un reintento operativo.
OperationalError de bloqueo no se convierte en DuplicateCycle.

Se evaluó WAL: favorece lectores concurrentes, pero esta etapa tiene transacciones
locales breves y serializadas, sin UI financiera. Se conserva journal DELETE, verificado
en bases nuevas; no se fuerza cambiar el journal de una base existente. No se activa
WAL ni se reduce durabilidad. Si una base explícita ya usa WAL, conserva ese modo:
-wal y -shm son auxiliares, distintos del archivo principal y excluidos de Git/ZIP.
Copiar únicamente un archivo activo no garantiza un respaldo consistente.

Python 3.12 sqlite3 utiliza control legacy por defecto, con diferencias para SELECT,
DDL y SAVEPOINT. Se configura isolation_level=None y el evento begin de SQLAlchemy
emite BEGIN IMMEDIATE, conforme al mecanismo de la
[documentación oficial](https://docs.sqlalchemy.org/en/20/dialects/sqlite.html#transactions-with-sqlite-and-the-sqlite3-driver).
DDL y savepoints quedan dentro de la transacción exterior; el rollback de ambos se
prueba. No se combina con autocommit=False ni AUTOCOMMIT de SQLAlchemy.

BEGIN IMMEDIATE serializa también las transacciones de lectura de este engine: una
sesión abierta puede bloquear otras hasta el timeout. Es una elección conservadora para
validaciones y escrituras coherentes. Usar sesiones breves, cerradas con context managers,
sin compartir Session entre hilos ni mantener transacciones durante MEXC, inferencia u
otras llamadas externas. Optimizar lecturas es trabajo futuro que requerirá nuevas pruebas.

transaction(engine) delimita commit/rollback explícito y cierra la Session. Los cuatro
repositorios reciben Session y solo hacen flush, nunca commit. reserve usa savepoint para
distinguir duplicados sin invalidar la transacción exterior. Fuera de los wrappers,
el llamante es responsable de propagar errores o efectuar rollback.

## Integridad e idempotencia

SQLite garantiza PK, FK, NOT NULL, CHECK de enumeraciones/par/símbolo, contexto compuesto
sesión-cartera-modo, una decisión por ciclo y una orden por decisión. No hay cascadas
destructivas ni borrado automático. Una sesión admite varias carteras y estrategias;
una cartera pertenece a una sola sesión y conserva su modo, sin mezclar Live y Replay.

Los índices únicos parciales de agent_runs garantizan exclusión persistente:

- uq_runs_candle_claim: session_id/portfolio_id/symbol/candle_date cuando la fecha es
  conocida y status está conjuntamente en IN_PROGRESS o COMPLETED. Un completado
  bloquea tanto un nuevo activo como otro completado; no son dos índices separados.
- uq_runs_active_portfolio: portfolio_id cuando status='IN_PROGRESS', incluso sin fecha.

FAILED y CANCELLED se conservan y permiten otro intento. La misma fecha puede procesarse
en otras carteras/sesiones. Si un intento sin fecha descubre una vela ya completada,
no puede finalizar: la colisión del índice revierte todas sus escrituras. Nunca se usa
INSERT OR REPLACE. DuplicateCycle reconoce únicamente violaciones concretas de esos
índices; FK, colisiones de run_id y otras IntegrityError permanecen diferenciadas.

Los repositorios validan dentro de transacciones serializadas: decisión-ciclo-cartera-
modo-vela, existencia de vela al completar, predicción de esa vela, orden con acción
BUY/SELL y cantidad igual a authorized_quantity, contexto de snapshot y estado.
Estas invariantes cruzadas no son triggers: SQL/ORM directo puede eludirlas. Los futuros
servicios deberán usar repositorios y finalización, sin escrituras crudas.

put_candle devuelve True para inserción nueva y False para una vela idéntica; contenido
contradictorio produce CandleConflict sin sobrescribir. No acredita cierre ni antigüedad.

## Atomicidad y recuperación

finalize(engine, run, decision, order, portfolio, snapshot) recibe contratos ya construidos,
los revalida y confirma conjuntamente evidencia y cambio desde IN_PROGRESS al estado
terminal compatible (COMPLETED, FAILED o CANCELLED).
finalize_in_session participa en una Session externa con savepoint propio: capturar una
excepción no conserva escrituras parciales de esa finalización. agent_runs es también
el registro de procesamiento; no se añade una tabla redundante.

COMPLETED exige decisión persistida coherente. EXECUTED exige exactamente una orden;
NO_ORDER y REJECTED la prohíben. La igualdad autorizada/ejecutada es la comprobación
técnica mínima elegida sin llenados parciales; el simulador deberá validar previamente
precisión y redondeo. No se calculan cantidades ni se autoriza riesgo. La cartera es
obligatoria para EXECUTED; el snapshot es opcional. Llegan calculados: no se demuestra
reconciliación de saldos, costos o
patrimonio con la orden. No hay pausa/stop ni prevención de órdenes posteriores a stop;
su comprobación definitiva deberá integrarse en esta frontera en una etapa posterior.

finish_attempt registra FAILED/CANCELLED y su decisión terminal opcional de forma atómica,
conservando contexto y referencias inversas; no es
una máquina de estados operativa. pending_reconciliation devuelve IN_PROGRESS por
started_at/run_id. Reabrir no cambia estados ni reejecuta nada. Los completados mantienen
el bloqueo de duplicados después de dispose y apertura de nuevas conexiones.
No se inicializa estado STOPPED/RUNNING: ausencia de fila indica estado no persistido.
El singleton live no se usa para sesiones independientes de evaluación.

Historiales estables: velas por fecha/símbolo; predicciones por fecha observada,
generated_at/UUID; ciclos por started_at/UUID; decisiones por decided_at/UUID; órdenes
por executed_at/UUID; snapshots por valued_at/recorded_at/UUID; eventos por timestamp/UUID.
Listas internas sin paginación; endpoints y cursores siguen pendientes. Snapshot no tiene
FK al ciclo: la evaluación futura deberá definir ese vínculo, sin inferir una operación.

## Migraciones, versiones y límites

Python 3.12.10, SQLAlchemy 2.0.58, Alembic 1.20.1 y SQLite 3.49.1. Transitivas nuevas:
greenlet 3.5.6, Mako 1.4.3, MarkupSafe 3.0.4. Dependencias anteriores conservadas y pip
sin actualizar. Migración inicial e958db89272a: tablas, restricciones e índices explícitos;
tipos físicos TEXT/FLOAT sin depender de futuros TypeDecorator; sin create_all ni FastAPI.
Solo migraciones online; SQL offline no implementado. Comandos en
[desarrollo local](local-development.md#persistencia--prompt-008).

Pruebas en disco: upgrade vacío/repetido, current al head, alembic check, integrity_check,
foreign_key_check, downgrade/nuevo upgrade solo desechables; reservas y finalizaciones
concurrentes con sesiones independientes, bloqueo acotado, rollback DDL/savepoints,
fallos en escrituras intermedias y reapertura. Resultados en
[estado](development-status.md#prompt-008--persistencia-sqlite-2026-11-28).

No hay MEXC, LSTM, Ollama, autenticación, scheduler, riesgo, cálculos Paper Trading,
inicialización de capital, TE ni métricas. ADR-004/005 y el estado inicial siguen pendientes.
RF-13/14/16 y CP-07/08 reciben únicamente evidencia parcial de infraestructura.

## Diccionario físico e índices

Catálogo de las entidades implementadas. PK indica clave primaria; NULL, columna
opcional. JSON es almacenamiento estructurado validado. Las validaciones monetarias y
temporales adicionales pertenecen a contratos/repositorios según lo descrito arriba.

### market_candles

| Campo | Tipo SQLite | Nulo | Clave / referencia |
|---|---|---|---|
| symbol | VARCHAR | NOT NULL | PK |
| interval | VARCHAR | NOT NULL | PK |
| candle_date | DATE | NOT NULL | PK |
| open_time | TEXT | NOT NULL |  |
| close_time | TEXT | NOT NULL |  |
| open | TEXT | NOT NULL |  |
| high | TEXT | NOT NULL |  |
| low | TEXT | NOT NULL |  |
| close | TEXT | NOT NULL |  |
| volume_base | TEXT | NOT NULL |  |
| volume_quote | TEXT | NULL |  |

Restricciones:

- `ck_market_candles_daily_pair`: CHECK symbol = 'BTCUSDT' AND interval = '1d'.
- `pk_market_candles`: PK (symbol, interval, candle_date).
- `uq_market_candles_symbol`: UNIQUE (symbol, candle_date).

### sessions

| Campo | Tipo SQLite | Nulo | Clave / referencia |
|---|---|---|---|
| session_id | TEXT | NOT NULL | PK |
| mode | VARCHAR(17) | NOT NULL |  |
| created_at | TEXT | NOT NULL |  |
| label | VARCHAR(1000) | NULL |  |

Restricciones:

- `ck_sessions_ExecutionMode`: CHECK sessions.mode IN ('LIVE_PAPER', 'HISTORICAL_REPLAY').
- `pk_sessions`: PK (session_id).
- `uq_sessions_session_id`: UNIQUE (session_id, mode).

### portfolios

| Campo | Tipo SQLite | Nulo | Clave / referencia |
|---|---|---|---|
| portfolio_id | TEXT | NOT NULL | PK |
| session_id | TEXT | NOT NULL | FK sessions.session_id |
| mode | VARCHAR(17) | NOT NULL | FK sessions.mode |
| strategy | VARCHAR(14) | NOT NULL |  |
| base_currency | VARCHAR | NOT NULL |  |
| quote_currency | VARCHAR | NOT NULL |  |
| initial_capital | TEXT | NOT NULL |  |
| cash | TEXT | NOT NULL |  |
| quantity_btc | TEXT | NOT NULL |  |
| average_entry_price | TEXT | NULL |  |
| valuation_price | TEXT | NULL |  |
| equity | TEXT | NULL |  |
| updated_at | TEXT | NOT NULL |  |

Restricciones:

- `ck_portfolios_ExecutionMode`: CHECK portfolios.mode IN ('LIVE_PAPER', 'HISTORICAL_REPLAY').
- `ck_portfolios_Strategy`: CHECK portfolios.strategy IN ('LSTM_REFERENCE', 'LLM_AGENT', 'BUY_AND_HOLD').
- `ck_portfolios_pair`: CHECK base_currency = 'BTC' AND quote_currency = 'USDT'.
- `fk_portfolios_session_id_sessions`: FK (session_id, mode) -> sessions.session_id, sessions.mode.
- `pk_portfolios`: PK (portfolio_id).
- `uq_portfolio_context`: UNIQUE (portfolio_id, session_id, mode).
- `uq_portfolio_mode`: UNIQUE (portfolio_id, mode).

Indices:

- `ix_portfolios_session`: (session_id, portfolio_id).

### predictions

| Campo | Tipo SQLite | Nulo | Clave / referencia |
|---|---|---|---|
| prediction_id | TEXT | NOT NULL | PK |
| symbol | VARCHAR | NOT NULL | FK market_candles.symbol |
| observed_candle_date | DATE | NOT NULL | FK market_candles.candle_date |
| target_date | DATE | NOT NULL |  |
| predicted_return | FLOAT | NOT NULL |  |
| model_version | VARCHAR(1000) | NOT NULL |  |
| generated_at | TEXT | NOT NULL |  |
| inference_ms | INTEGER | NULL |  |
| seed_predictions | JSON | NULL |  |

Restricciones:

- `fk_predictions_symbol_market_candles`: FK (symbol, observed_candle_date) -> market_candles.symbol, market_candles.candle_date.
- `pk_predictions`: PK (prediction_id).

Indices:

- `ix_predictions_observed`: (observed_candle_date, generated_at, prediction_id).

### agent_runs

| Campo | Tipo SQLite | Nulo | Clave / referencia |
|---|---|---|---|
| run_id | TEXT | NOT NULL | PK |
| session_id | TEXT | NOT NULL | FK portfolios.session_id |
| portfolio_id | TEXT | NOT NULL | FK portfolios.portfolio_id |
| symbol | VARCHAR | NOT NULL |  |
| mode | VARCHAR(17) | NOT NULL | FK portfolios.mode |
| candle_date | DATE | NULL |  |
| status | VARCHAR(11) | NOT NULL |  |
| started_at | TEXT | NOT NULL |  |
| finished_at | TEXT | NULL |  |
| simulated_at | TEXT | NULL |  |
| total_ms | INTEGER | NULL |  |

Restricciones:

- `ck_agent_runs_ExecutionMode`: CHECK agent_runs.mode IN ('LIVE_PAPER', 'HISTORICAL_REPLAY').
- `ck_agent_runs_RunStatus`: CHECK agent_runs.status IN ('IN_PROGRESS', 'COMPLETED', 'FAILED', 'CANCELLED').
- `ck_agent_runs_symbol`: CHECK symbol = 'BTCUSDT'.
- `ck_agent_runs_terminal_clock`: CHECK (status = 'IN_PROGRESS') = (finished_at IS NULL).
- `fk_agent_runs_portfolio_id_portfolios`: FK (portfolio_id, session_id, mode) -> portfolios.portfolio_id, portfolios.session_id, portfolios.mode.
- `pk_agent_runs`: PK (run_id).

Indices:

- `ix_runs_history`: (portfolio_id, started_at, run_id).
- `uq_runs_active_portfolio`: UNIQUE (portfolio_id) WHERE status = 'IN_PROGRESS'.
- `uq_runs_candle_claim`: UNIQUE (session_id, portfolio_id, symbol, candle_date) WHERE candle_date IS NOT NULL AND status IN ('IN_PROGRESS', 'COMPLETED').

### agent_state

| Campo | Tipo SQLite | Nulo | Clave / referencia |
|---|---|---|---|
| context_id | VARCHAR | NOT NULL | PK |
| status | VARCHAR(7) | NOT NULL |  |
| mode | VARCHAR(17) | NOT NULL | FK portfolios.mode |
| session_id | TEXT | NULL | FK portfolios.session_id; FK sessions.session_id |
| portfolio_id | TEXT | NULL | FK portfolios.portfolio_id; FK portfolios.portfolio_id |
| last_candle_date | DATE | NULL |  |
| changed_at | TEXT | NOT NULL |  |
| reason | VARCHAR(1000) | NULL |  |

Restricciones:

- `ck_agent_state_AgentStatus`: CHECK agent_state.status IN ('STOPPED', 'RUNNING', 'PAUSED').
- `ck_agent_state_ExecutionMode`: CHECK agent_state.mode IN ('LIVE_PAPER', 'HISTORICAL_REPLAY').
- `ck_agent_state_live_context`: CHECK context_id = 'live' AND mode = 'LIVE_PAPER'.
- `fk_agent_state_portfolio_id_portfolios`: FK (portfolio_id) -> portfolios.portfolio_id.
- `fk_agent_state_session_id_sessions`: FK (session_id) -> sessions.session_id.
- `fk_state_context`: FK (portfolio_id, session_id, mode) -> portfolios.portfolio_id, portfolios.session_id, portfolios.mode.
- `pk_agent_state`: PK (context_id).

### equity_snapshots

| Campo | Tipo SQLite | Nulo | Clave / referencia |
|---|---|---|---|
| equity_snapshot_id | TEXT | NOT NULL | PK |
| portfolio_id | TEXT | NOT NULL | FK portfolios.portfolio_id |
| mode | VARCHAR(17) | NOT NULL | FK portfolios.mode |
| valued_at | TEXT | NOT NULL |  |
| cash | TEXT | NOT NULL |  |
| quantity_btc | TEXT | NOT NULL |  |
| valuation_price | TEXT | NULL |  |
| equity | TEXT | NULL |  |
| recorded_at | TEXT | NOT NULL |  |

Restricciones:

- `ck_equity_snapshots_ExecutionMode`: CHECK equity_snapshots.mode IN ('LIVE_PAPER', 'HISTORICAL_REPLAY').
- `fk_equity_snapshots_portfolio_id_portfolios`: FK (portfolio_id, mode) -> portfolios.portfolio_id, portfolios.mode.
- `pk_equity_snapshots`: PK (equity_snapshot_id).

Indices:

- `ix_snapshots_history`: (portfolio_id, valued_at, recorded_at, equity_snapshot_id).

### decisions

| Campo | Tipo SQLite | Nulo | Clave / referencia |
|---|---|---|---|
| decision_id | TEXT | NOT NULL | PK |
| run_id | TEXT | NOT NULL | FK agent_runs.run_id |
| portfolio_id | TEXT | NOT NULL | FK portfolios.portfolio_id |
| candle_date | DATE | NOT NULL |  |
| mode | VARCHAR(17) | NOT NULL |  |
| prediction_id | TEXT | NULL | FK predictions.prediction_id |
| llm_proposal | JSON | NULL |  |
| action | VARCHAR(13) | NULL |  |
| risk | JSON | NULL |  |
| result | VARCHAR(9) | NOT NULL |  |
| decided_at | TEXT | NOT NULL |  |
| recorded_at | TEXT | NOT NULL |  |

Restricciones:

- `ck_decisions_Action`: CHECK decisions.action IN ('BUY', 'SELL', 'HOLD_POSITION', 'HOLD_CASH').
- `ck_decisions_DecisionResult`: CHECK decisions.result IN ('EXECUTED', 'NO_ORDER', 'REJECTED', 'FAILED', 'CANCELLED').
- `ck_decisions_ExecutionMode`: CHECK decisions.mode IN ('LIVE_PAPER', 'HISTORICAL_REPLAY').
- `fk_decisions_portfolio_id_portfolios`: FK (portfolio_id) -> portfolios.portfolio_id.
- `fk_decisions_prediction_id_predictions`: FK (prediction_id) -> predictions.prediction_id.
- `fk_decisions_run_id_agent_runs`: FK (run_id) -> agent_runs.run_id.
- `pk_decisions`: PK (decision_id).
- `uq_decisions_run_id`: UNIQUE (run_id).

Indices:

- `ix_decisions_history`: (portfolio_id, decided_at, decision_id).

### paper_orders

| Campo | Tipo SQLite | Nulo | Clave / referencia |
|---|---|---|---|
| order_id | TEXT | NOT NULL | PK |
| decision_id | TEXT | NOT NULL | FK decisions.decision_id |
| portfolio_id | TEXT | NOT NULL | FK portfolios.portfolio_id |
| symbol | VARCHAR | NOT NULL |  |
| side | VARCHAR(4) | NOT NULL |  |
| quantity_btc | TEXT | NOT NULL |  |
| execution_price | TEXT | NOT NULL |  |
| gross_amount | TEXT | NOT NULL |  |
| commission | TEXT | NOT NULL |  |
| slippage_cost | TEXT | NULL |  |
| executed_at | TEXT | NOT NULL |  |
| candle_date | DATE | NOT NULL |  |
| mode | VARCHAR(17) | NOT NULL |  |

Restricciones:

- `ck_paper_orders_ExecutionMode`: CHECK paper_orders.mode IN ('LIVE_PAPER', 'HISTORICAL_REPLAY').
- `ck_paper_orders_OrderSide`: CHECK paper_orders.side IN ('BUY', 'SELL').
- `ck_paper_orders_symbol`: CHECK symbol = 'BTCUSDT'.
- `fk_paper_orders_decision_id_decisions`: FK (decision_id) -> decisions.decision_id.
- `fk_paper_orders_portfolio_id_portfolios`: FK (portfolio_id) -> portfolios.portfolio_id.
- `pk_paper_orders`: PK (order_id).
- `uq_paper_orders_decision_id`: UNIQUE (decision_id).

Indices:

- `ix_orders_history`: (portfolio_id, executed_at, order_id).

### error_events

| Campo | Tipo SQLite | Nulo | Clave / referencia |
|---|---|---|---|
| event_id | TEXT | NOT NULL | PK |
| code | VARCHAR(20) | NOT NULL |  |
| severity | VARCHAR(8) | NOT NULL |  |
| component | VARCHAR(1000) | NOT NULL |  |
| message | VARCHAR(1000) | NOT NULL |  |
| timestamp | TEXT | NOT NULL |  |
| session_id | TEXT | NULL | FK sessions.session_id |
| run_id | TEXT | NULL | FK agent_runs.run_id |
| portfolio_id | TEXT | NULL | FK portfolios.portfolio_id |
| decision_id | TEXT | NULL | FK decisions.decision_id |
| order_id | TEXT | NULL | FK paper_orders.order_id |
| retryable | BOOLEAN | NULL |  |

Restricciones:

- `ck_error_events_EventCode`: CHECK error_events.code IN ('MARKET_UNAVAILABLE', 'MARKET_RATE_LIMITED', 'MARKET_STALE', 'LLM_UNAVAILABLE', 'LLM_INVALID_JSON', 'AUTH_REJECTED', 'INSUFFICIENT_BALANCE', 'DUPLICATE_CYCLE', 'BACKEND_RESTARTED', 'AGENT_STOPPED', 'INTERNAL_FAILURE').
- `ck_error_events_Severity`: CHECK error_events.severity IN ('INFO', 'WARNING', 'ERROR', 'CRITICAL').
- `fk_error_events_decision_id_decisions`: FK (decision_id) -> decisions.decision_id.
- `fk_error_events_order_id_paper_orders`: FK (order_id) -> paper_orders.order_id.
- `fk_error_events_portfolio_id_portfolios`: FK (portfolio_id) -> portfolios.portfolio_id.
- `fk_error_events_run_id_agent_runs`: FK (run_id) -> agent_runs.run_id.
- `fk_error_events_session_id_sessions`: FK (session_id) -> sessions.session_id.
- `pk_error_events`: PK (event_id).

Indices:

- `ix_events_history`: (timestamp, event_id).

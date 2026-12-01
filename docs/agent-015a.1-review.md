# Informe de revisión 015.A.1

Corrección de tres defectos de integración controlada. ADR-016 permanece **pendiente
de revisión externa**; no se declara terminada la etapa 015 ni se activa 015.B/016.

## Procedencia y reproducciones

Revisión independiente comunicada: ZIP 015.A con 410 archivos, CRC e inventario
correctos; SHA-256 a1f4412c11f8360d47da2823333cc01131dde6ca9b990082873bffef47f005c4.
Comparación con 014.1: 345 idénticos, 20 modificados, 45 nuevos y ninguno eliminado,
incluyendo consolidación 014.2. Resultados externos: 103 nuevas, 103 con -O y 323
riesgo/broker; no atribuirles las tres suites oficiales Windows de 1452.

Se verificaron los 410 miembros contra el árbol inicial y se ejecutó una copia del
ZIP en D:, aislada, con los fixtures originales. Reproducción local obtenida:

| Hallazgo | Resultado del código original del ZIP |
| --- | --- |
| 418 en ticker del monitor | FAILED/MONITOR_DEPENDENCY_FAILURE, estado RUNNING, cooldown vacío |
| STOP/START durante LLM y excepción antigua | FAILED/DEPENDENCY_OR_CONTRACT_FAILED y generación nueva PAUSED |
| BUY seguido de TAKE_PROFIT por HTTP autenticado | Cartera sin BTC, pero /orders devolvía solo BUY |

[Reproducciones locales](evidence/agent-015a.1-reproductions.json). No son consultas
MEXC ni inferencias reales; la copia usa el código de 015.A con dependencias sintéticas.

## Gestión común de fallos y restricciones

`failures.handle_failure` recibe la generación original, fuente y run_id interno.
Ciclo y monitor lo utilizan también para excepciones en ticker, reglas y preparación
de observación. Conserva EventCode y categoría MarketError/LLMError; registra solo
códigos y metadatos sanitizados, sin mensajes externos ni secretos. Distingue
restricción del proveedor, fallo externo, datos obsoletos/inválidos, rechazo financiero,
cancelación contextual e integridad financiera persistente.

El handler abre BEGIN IMMEDIATE y dentro de esa transacción lee generación/estado,
compone restricciones, determina cancelación, aplica una pausa elegible, finaliza la
reserva y registra causa/procedencia. No hay una lectura previa que autorice una
pausa posterior sin revalidación. Una operación ya confirmada conserva su recibo y
resultado si falla evidencia posterior; no se deshace una ejecución verdadera.

418 persiste review_required=true. 429 conserva un plazo verificable y bloquea
antes de nuevas llamadas; duración desconocida, no finita o desbordada exige revisión.
Restricciones anteriores no se acortan: se normalizan instantes conscientes a UTC y
se toma el máximo. Un error posterior ordinario no elimina review_required. START,
reinicio y recreación del cliente no constituyen bypass. No se añade un mecanismo
administrativo para ignorar restricciones ni se multiplican reintentos del cliente.

`Controls.market_call` comprueba generación, estado y restricción persistente antes
de cada adquisición. PAUSED permite únicamente observación controlada compatible;
STOPPED no permite nuevas consultas. Una consulta que ya estaba en curso puede
terminar después de STOP; su resultado/error se revalida, sin afirmar que se detuvo
la llamada remota ni liberar anticipadamente el guard.

## Generaciones y orden de confirmación

Un error ordinario de generación vigente puede producir PAUSED. Si STOP/START o
PAUSE/START invalidaron su generación, el intento termina CANCELLED y registra su
causa original sin pausar el contexto nuevo. Una restricción 418/429 todavía aplicable
se conserva aunque la tarea sea antigua y puede pausar RUNNING por restricción del
proveedor, con motivo distinto. Una inconsistencia financiera antigua solo tiene
efecto persistente si la reconciliación del ledger actual vuelve a comprobarla.
No es una autorización genérica de tareas antiguas para modificar estados nuevos.

Pruebas con eventos comprueban ambos órdenes: pausa automática confirmada antes
de STOP/START, y STOP/START confirmados antes de abrir la transacción del error.
En el primer caso STOP/START posteriores prevalecen; en el segundo la comparación
persistente rechaza la pausa antigua. No se usan sleeps como prueba de orden.
El guard permanece retenido mientras la dependencia bloqueada sigue ejecutándose.
No se borran intentos ni se pausa por un rechazo financiero ordinario del broker.

## Historial financiero unificado

La causa era consultar solo paper_orders: las protecciones del broker se registran
correctamente en broker_receipts y posiciones sin fabricar PaperOrder diario.
`execution_history` usa BrokerReceipt como fuente canónica; filtra EXECUTED y BUY/SELL,
verifica reconciliación y enlaza la posición por opening_id/closing_id. No combina
las dos fuentes ni duplica el movimiento que también tenga PaperOrder.

HOLD/NO_ORDER, rechazos, valoraciones, detecciones bloqueadas y recibos sin movimiento
se excluyen. La consulta filtra cartera y ordena effective_at, recorded_at, request_id
antes de OFFSET/LIMIT. La paginación corresponde al conjunto unificado. No acepta
cartera arbitraria por HTTP y conserva sesión administrativa y validaciones anteriores.

GET /api/v1/orders evoluciona a HistoryResponse[FinancialExecution], contrato nuevo
de agente pendiente de revisión. **PaperOrder histórico permanece byte por byte intacto**.

| Campo | Fuente o semántica |
| --- | --- |
| execution_id | request_id del recibo canónico |
| order_id | Orden diaria asociada; null para protección |
| position_id | BrokerPosition real vinculada; nullable si no disponible |
| session_id, portfolio_id, mode, strategy | Identidad verificada de la autorización/ledger |
| symbol, side, origin | BTCUSDT, BUY/SELL, SIGNAL_ENTRY/EXIT o STOP_LOSS/TAKE_PROFIT |
| quantity_btc, execution_price, gross_amount | Importes exactos del recibo |
| reference_price | Referencia persistida en authorization.movement |
| commission, slippage_cost | Costos persistidos; no se vuelven a calcular |
| net_cash_amount, cash_direction | Flujo neto positivo persistido y dirección DEBIT/CREDIT |
| realized_pnl | PnL persistido de SELL; null en BUY por no aplicable |
| executed_at, recorded_at | Timestamps efectivo y de registro UTC reales del recibo |
| policy_id, policy_hash, cost_scenario | Identidad de política/escenario verificada |
| evidence_reference | Hash del request como vínculo de evidencia, nunca credencial |

Todos los Decimal salen como cadenas, incluidos PnL y comisiones. No se añaden
fórmulas financieras ni valores históricos inventados. OpenAPI declara el contrato,
nulabilidad y alcance. El gateway no adquiere autoridad financiera ni se crean
endpoints BUY/SELL, prompts libres o configuración de riesgo desde el cliente.

## Pruebas nuevas, ejemplo y reconciliación

62 regresiones nuevas: 36 de fallos/generaciones/procesos y 26 de historial
en OFFICIAL/SENSITIVITY. Utilizan riesgo y broker reales del código con entradas
sintéticas. Se comprueban conectividad/datos obsoletos/invalidación, 418/429 en reglas
y ticker, cooldown compuesto y persistente, START bloqueado y errores tardíos.
Procesos Python diferentes recuperan restricciones y consultan historial mediante
TestClient autenticado. Siempre se recupera STOPPED.
Los procesos nuevos heredan explícitamente el modo de optimización de la suite;
sus resultados registran sys.flags.optimize para no atribuirles un -O no ejecutado.

El historial cubre cero ejecuciones, BUY, SELL por señal, SL/TP, posiciones sucesivas,
HOLD/rechazo/valoración/protección bloqueada excluidos, idempotencia, paginación mixta,
aislamiento con movimientos reales de otra cartera en la misma base y orden estable.
Las pruebas concilian cantidades, costos, flujo de caja, PnL, posición final y equity
con recibos y reconciliación. El ejemplo BUY + TAKE_PROFIT devuelve dos ejecuciones,
posición cero y una sola decisión diaria; no inventa ciclos/propuestas para la salida.
La proyección y el handler de fallos usan el contexto Decimal aprobado al reconciliar,
sin depender de la precisión del llamante. Dos regresiones reducen esa precisión a
cuatro dígitos y verifican que el historial conserve los importes exactos.
Durante el desarrollo, dos casos nuevos intentaron repetir un recibo después de
varios días y recibieron correctamente TICKER_STALE. Se corrigió el momento del
reintento en el fixture para probar idempotencia dentro de la vigencia aprobada;
no se relajó frescura ni se modificaron las pruebas históricas.

[Resultados y procesos obtenidos](evidence/agent-015a.1-corrections.json), incluyendo
un ejemplo SENSITIVITY con comisiones y PnL exactos. No es rentabilidad real, TE ni
evaluación histórica; repetir fixtures no acredita ciclos académicos.

Ejemplo realmente obtenido con precios sintéticos, escenario SENSITIVITY:

| Movimiento | BTC | Fill USDT | Comisión USDT | Flujo neto USDT | PnL realizado USDT |
| --- | --- | --- | --- | --- | --- |
| SIGNAL_ENTRY / BUY | 0.200897 | 60030 | 6.029923455 | 12065.87683345500000 DEBIT | null |
| TAKE_PROFIT / SELL | 0.200897 | 64967.5 | 6.52588792375 | 13045.24995957625000 CREDIT | 979.37312612125 |

Efectivo y patrimonio finales: 50979.37312612125 USDT; BTC final cero. El historial
contiene dos ejecuciones; solo BUY tiene orden diaria asociada. Los importes son
del ledger de prueba, no ganancias de mercado real ni valores garantizados.

## Verificación final

<!-- VERIFICATION_START -->
| Verificación local oficial | Resultado | Tiempo |
| --- | --- | --- |
| pytest-full | 1514 passed, 5 warnings in 146.27s (0:02:26) | 151.077 s |
| pytest-invalid-env | 1514 passed, 5 warnings in 144.55s (0:02:24) | 151.857 s |
| pytest-invalid-prefix | 1514 passed, 5 warnings in 137.14s (0:02:17) | 142.1 s |
| pytest-paper-optimized | 148 passed, 2 warnings in 22.65s | 25.739 s |
| pytest-risk-optimized | 175 passed, 3 warnings in 1.02s | 2.721 s |
| pytest-agent-optimized | 165 passed, 4 warnings in 89.56s (0:01:29) | 92.623 s |
| pytest-api-optimized | 188 passed, 2 warnings in 34.96s | 37.641 s |
| ruff-check | All checks passed! | 0.116 s |
| ruff-format | correcto | 0.125 s |
| ruff-script | All checks passed! | 0.119 s |
| ruff-script-format | correcto | 0.141 s |
| pip-check | correcto | 0.698 s |
| alembic-upgrade | correcto | 1.172 s |
| alembic-check | correcto | 1.118 s |
| diff-check | correcto | 0.053 s |

Python 3.12.10 y dependencias existentes, sin instalaciones. Fuentes de código
y pruebas idénticas durante todas las comprobaciones, verificadas por SHA-256.
Los comandos, versiones y salidas resumidas están en el JSON de verificación.
Las 1452 pruebas anteriores permanecen incluidas; sin fallos ni expectativas
históricas eliminadas o relajadas. Nuevas: 62, todas controladas. Los resultados
de esta tabla son ejecuciones Windows de Codex, no revisión externa.

Warnings visibles: HTTPX/Starlette y cuatro avisos Pydantic por datos
deliberadamente inválidos de fecha/dinero en las suites conservadas. Python -O
añade el aviso de assertions fuera de módulos de prueba. No se filtraron.
git diff --check correcto con core.whitespace=cr-at-eol; las advertencias de
CRLF/LF existentes se conservan, sin renormalización global.

SQLite integrity_check=ok y foreign_key_check vacío; Alembic upgrade/check
correctos sin nuevas migraciones. Cinco artefactos LSTM, paridad, 129 rutas
protegidas, 12 hashes 011.7 y tres evaluadores offline correctos. Evaluadores
solo releen evidencia histórica, sin inferencias nuevas.

Ambas políticas conservan bytes y fingerprints. Migraciones, evidencia 015.A,
riesgo, broker, Market, forecasting, LLM, frontend y dependencias intactos.
La comparación con el ZIP limita los cambios exactamente a los archivos
de integración y documentos autorizados; los restantes miembros son idénticos.

Espacio tras verificación: `{'C:/': 4121239552, 'D:/': 295699259392}` bytes libres.
C sigue bajo el mínimo general; se aplica solo la excepción expresa de 015.A.1.
<!-- VERIFICATION_END -->

Se conserva una pasada de desarrollo en agent-015a.1-verification-development.json:
sus 15 comandos terminaron sin fallos, pero el guard de hashes detectó los cambios
finales de precisión y pruebas realizados durante esa ejecución. Por ello no se
certificó como árbol final. La tabla definitiva corresponde a una nueva pasada
con fuentes estables; no se oculta el motivo de la certificación preliminar fallida.

## Archivos, conservación y alcance

Modificados respecto al ZIP 015.A: controls.py, monitor.py, orchestrator.py,
api_contracts.py; api/routes/agent.py y api/security_docs.py; fixture de ensamblaje
para seleccionar escenarios de costos aprobados; seis documentos de diseño/estado.
Nuevos: failures.py, executions.py, dos suites, worker de procesos, scripts de
verificación/evidencia/empaquetado, este informe y evidencia con prefijo agent-015a.1.
La comparación exacta con el ZIP se registra en el reporte de verificación y el
inventario lateral enumera archivos y hashes del paquete definitivo.

No fue necesaria migración ni cambio de esquema. Persistencia, matemáticas del
broker, Market, riesgo, contratos históricos, forecasting, LLM congelado, artefactos,
manifiesto, escaladores, paridad, 129 rutas protegidas, 12 hashes 011.7, frontend,
dependencias, migraciones y evidencia anterior se conservan. Las 1452 pruebas de
015.A siguen incluidas; no se elimina cobertura ni se modifica una expectativa
histórica para ocultar regresiones.

Políticas congeladas: risk-v1 e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66;
agent-operational-v1 04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789.
config/risk.json y config/agent.json conservan bytes. Sin flags reales, dinero real,
nuevas inferencias, consultas externas, base operativa, dashboard, TE, backtesting,
excepciones de salida durante bloqueo, instalaciones o cambios globales.
Las suites conservadas mantienen sus pruebas de forecasting; no se realizan
inferencias nuevas fuera de ellas ni inferencias reales en las regresiones nuevas.

## Almacenamiento, Git y entrega

Inicial C: 3927547904 bytes; D: 296490311680 bytes. Mínimo general C: 4294967296.
La responsable autorizó expresamente la excepción **solo para 015.A.1**, tras esta
medición; no se infirió de 015.A. Medición intermedia: C 3924750336, D 296425488384.
Temporales, copia de baseline y bases propias en D:. No se eliminan archivos.
Medición final y versiones quedan en agent-015a.1-verification.json.

Rama main, HEAD esperado 2594e50ad552f2c14363a4cba99b78d786b242c9. Se conservan todos
los cambios pendientes autorizados de 015.A; no se realizan add, commit, push,
cambios de credenciales, autoría, ramas/remotos o historia. La rama
backup/before-author-correction permanece intacta. ADR-016 sigue pendiente.

Paquete solicitado: D:\GitHub\btc-trading-agent-review-015a.1.zip. Informe creado
antes del ZIP; se conservan los anteriores. SHA-256 e inventario lateral separados,
CRC, comparación byte a byte y revisión de patrones conocidos de secretos. Se
excluyen entornos, bases generadas, cachés, pesos Ollama, temporales, logs completos,
ejecutables y .env reales. El hash se entrega fuera del informe para evitar una
referencia circular al archivo que lo contiene.

## Limitaciones conservadas

Todo lo anterior es integración controlada, no activación real. Las restricciones
son por contexto de integración y se aplican a sus adquisiciones propias; no se
implementa una infraestructura multiusuario/proveedor global. La frontera sigue
siendo de aplicación y no protege contra Python/SQL local privilegiado. Antes de
devolver historial se reconcilia la cartera; grandes historiales requerirán medir
su costo en la futura validación operativa. No se afirma cancelar físicamente una
inferencia o HTTP ya en curso. No se amplían las excepciones financieras de salida.
Todos los pendientes de 015.B y etapas posteriores continúan pendientes de
autorización expresa. La demostración integral y la aprobación externa siguen abiertas.

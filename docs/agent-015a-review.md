# Informe de revisión 015.A

Implementación controlada de orquestación BTCUSDT Spot Paper, pendiente de revisión
externa. ADR-016 **no aprobado**. No se declara finalizada la etapa 015 ni se activa
015.B, dashboard, TE, backtesting o Prompt 016.

## 1. Implementación y alcance

Flujo de observación, predicción fixture, propuesta grounded fixture, riesgo real
del código, broker real del código, persistencia y supervisión. Scheduler diario
UTC, monitor independiente, controles autenticados, generación persistente,
gateway privado preparado y recuperación entre procesos. Las únicas cotizaciones
de ejecución son sintéticas, sin consultas nuevas a MEXC, Ollama o modelos reales.

[Diseño completo](agent-orchestration.md). El código no contiene una fábrica de
activación real; una petición, flag o texto no puede convertirlo en operativo.

## 2. Políticas

Política operativa `agent-operational-v1` independiente en config/agent.json:
00:05 UTC diario, 60 s de monitor, ticker 30 s, adquisición 10 s, reglas 86400 s,
incremento 0.000001 BTC, máximo tres intentos de mercado y un ciclo por cartera.
Inicial/reinicio STOPPED, PAUSED observa sin órdenes, sin fallback ni ventas durante
bloqueos. Los tres flags reales permanecen false y no admiten activación.

risk-v1 conserva bytes, fórmulas y fingerprint
`e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`.
No se ajusta ningún parámetro financiero ni artefacto del modelo.

## 3. Arquitectura y modificaciones de componentes aprobados

Componentes nuevos bajo app/agent separan configuración, puertos controlados,
frontera persistente, adaptador del broker, controles, contexto, orquestación,
scheduler, monitor, recuperación y contratos de envoltura HTTP. No se añaden
microservicios, dependencias, modelos, servidores externos ni frontend.

| Archivo previamente aprobado | Necesidad y garantía conservada |
| --- | --- |
| backend/app/main.py | Inyección interna y lifespan explícitos; importación segura y health original |
| backend/app/core/security.py | Ampliar SensitiveBoundary a las rutas nuevas, autenticar antes del cuerpo y limitar controles; diagnóstico conserva su frontera |
| backend/app/api/security_docs.py | Nuevas credenciales, cuerpos, respuestas y paginación OpenAPI; sin habilitar Swagger/ReDoc autenticado |
| backend/migrations/env.py | Registrar metadata aditiva; las tres revisiones anteriores permanecen intactas |
| backend/tests/integration/test_security.py | Solo expectativa del nuevo /llm/propose: 404 pasa a 503; conserva rechazo de claves/cookies indebidas y ausencia de propuestas ficticias |

Broker original, riesgo, contratos públicos, forecasting, LLM congelado y frontend
conservan sus bytes. La ampliación es un adaptador de herencia; no altera cálculos
aprobados ni los indicadores de autorización diagnóstica. Las pruebas históricas
siguen incluidas. La nueva migración es b015a0000001.

## 4. Ciclo, scheduler y monitor

El orquestador valida ventana continua de 21 velas cerradas, snapshot calculado,
predicción/alineación/model_version, contexto inmutable y propuesta grounded.
RunRepository es propietario de una única reserva que consume el mismo broker;
no se crea un segundo AgentRun. BUY/SELL reciben una nueva cotización posterior
a la decisión. HOLD_CASH/HOLD_POSITION producen NO_ORDER sin operación financiera.
Rechazos financieros válidos no provocan pausa de dependencia.

Scheduler stdlib respeta 00:05 UTC y retoma únicamente la Última vela válida sin
catch-up masivo. Fecha ya completada no se repite. Los guards de memoria no
sustituyen los índices persistentes de reserva.

Monitor no consulta LSTM/LLM. STOPPED bloquea adquisición; PAUSED solo valora y
registra detección; RUNNING permite protección sintética elegible. Bloqueos diarios
y exposición impiden nuevas órdenes, incluso protectoras. SL/TP persistidos y
posición actual se comprueban de nuevo. No hay fills retrospectivos desde OHLC en
Live Paper ni liquidación automática al detener.

## 5. Control, concurrencia y cierre

Start/Pause/Stop internos idempotentes; Start no reinicializa cartera ni bloqueos.
Pause/Stop invalidan permisos mediante generación persistente. La transacción
financiera comprueba generación, RUNNING, firma material, identidad, frescura,
reglas y causalidad. Una respuesta anterior a STOP no se reutiliza tras START.
Un movimiento ya confirmado se conserva. Una simple valoración no invalida por
sí sola el contexto; cambiar posición/protección sí lo invalida.

No se mantiene un mutex durante LLM que impida STOP. El guard de trabajo solo se
libera cuando termina efectivamente la tarea; no se afirma que cancelar un Future
termine una inferencia. El gateway comparte una sola puerta de propuestas.
Concurrencia entre monitores y señal conserva como máximo un cierre.

Lifespan no activa trabajo al importar. Cierre invalida permisos antes de solicitar
parada y espera acotada de hilos propios. Si permanece trabajo activo se informa
explícitamente; no se simula terminación ni se matan procesos ajenos. Se prueban
inicializaciones/cierres repetidos. Un error posterior de evidencia no disfraza un
movimiento ya confirmado: se devuelve EXECUTED con evidence_finalization=FAILED;
el recibo financiero permite reconstrucción y previene repetición.

## 6. Persistencia y recuperación

Tres tablas nuevas: procedencia de base de prueba, generación/huella/cooldown y
traza de etapas. El estado de autoridad sigue en agent_state; no se duplica status.
No se abre, modifica ni migra automáticamente la base operativa de la responsable.

PersistentTestSimulation crea directorio exclusivo backend bajo .cache en D:;
reapertura por identificador exige manifest/registro, revisión exacta e integridad.
Lease de archivo asegura un único proceso propietario. Ningún hash o UUID es una
credencial. La frontera no impide modificaciones por código local privilegiado.

Startup invalida generaciones y fuerza STOPPED antes de reconciliar. Cancela
reservas interrumpidas, preserva movimientos confirmados, protección, costos y
bloqueos; inconsistencias impiden Start. No se restablece capital. La referencia
UTC se reconstruye desde recibos anteriores a medianoche y cierre anterior
persistido con BTC; no desde la cantidad actual. Una referencia ausente con
movimientos a medianoche exacta se bloquea por falta de orden verificable.

Pruebas A/B usan intérpretes Python distintos y bases propias: commit previo,
transacción sin commit/interrupción, bloqueo diario e inconsistencia. Conservan
posición y reconocen intentos pendientes. La prueba aditiva de migración conserva
cartera, posición, protección y reconciliación al pasar por head anterior y nuevo.
Downgrade destruye tablas nuevas: solo se ejercita en base descartable.

## 7. Gateway, endpoints y seguridad

Rutas implementadas: GET agent/status, market/snapshot, portfolio, decisions,
orders, equity, events; POST agent/start, agent/pause, agent/stop y llm/propose.
Sin instancia controlada interna todas informan indisponibilidad después de
validar credenciales. AUTH_ENABLED=false no registra integración ni inicia tareas.
Health conserva JSON original. No hay BUY/SELL HTTP ni configuración financiera,
rutas SQLite, prompts libres o carteras arbitrarias desde cliente.

GET exige sesión. POST de control exige cookie HttpOnly/SameSite Strict, CSRF y
Origin permitido; cuerpo JSON vacío estricto. Se aplica límite de controles con
el limitador existente. Host local, cuerpos 4096 bytes, rechazo de duplicados y
sesión revocable se conservan. Los rechazos no renuevan actividad. Gateway usa
X-API-Key independiente; no acepta cookie como sustituto y no ejecuta órdenes.
Contextos opacos pendientes comprueban reserva, identidad, fecha, modo, generación,
firma material, caducidad, concurrencia y consumo.

Históricos filtran por cartera backend y ordenan con desempate UUID; limit 1..100,
offset 0..10000, sin queries repetidas o desconocidas. Respuestas usan contratos y
decimales serializados como cadenas. Ausencia de snapshot es 404, no saldo cero.
OpenAPI declara modelos, cuerpos y requisitos explícitos. Sin CORS permisivo,
proxies externos, secretos expuestos o cambios a credenciales existentes.

## 8. Nueve escenarios controlados

| Caso | Evidencia y comportamiento |
| --- | --- |
| CP-01 | Mercado simulado no disponible/rate limit: evento sanitizado, pausa, sin orden; transporte real del cliente con MockTransport demuestra tres intentos totales |
| CP-02 | Última vela ausente/obsoleta: rechazo antes de forecasting y sin fallback |
| CP-03 | Dependencia LLM no disponible: LLM_UNAVAILABLE y pausa, sin orden |
| CP-04 | JSON inválido simulado: LLM_INVALID_JSON, sin reparación ni propuesta inventada |
| CP-05 | Clave gateway incorrecta: 401, evento de seguridad y cero llamadas LLM |
| CP-06 | Capital 50000 insuficiente para mínimo fixture 60000: riesgo/broker reales devuelven MINIMUM_ORDER_NOT_MET, saldo intacto, sin pausa de infraestructura |
| CP-07 | Vela completada repetida: SKIPPED, evento DUPLICATE_CYCLE, sin duplicar movimientos |
| CP-08 | Reinicio de dos procesos propios: STOPPED, pendientes cancelados y recibos confirmados conservados |
| CP-09 | Endpoint Stop autenticado: STOPPED persistido, propuesta/ciclo anterior invalidado y sin liquidación |

CP-06 no pretende demostrar un saldo operativo real ni forzar el código
INSUFFICIENT_BALANCE eludiendo el dimensionamiento. Prueba la imposibilidad de
financiar el mínimo sintético, con rechazo real de riesgo. Los mensajes y códigos
son del caso ejecutado, no resultados fabricados.

## 9. Evidencia y reconstrucción

Archivos nuevos agent-015a-{cycle,scheduler,controls,protection,recovery,failure-cases,
migration,verification}.json documentan resultados obtenidos. Cycle une reserva,
predicción sintética, herramientas fixture, propuesta original, riesgo, autorización
interna de simulación, recibo, orden, patrimonio, protección y estado diario.
run_id vincula predicción/evidencia con decisión; prediction_id del broker original
sigue nulo, sin cambiar silenciosamente su contrato.

Los tiempos del reloj controlado no representan latencia de LSTM/Qwen3. Los
resultados OFFICIAL de ejemplos no son rentabilidad real. No se incluye thinking,
secretos, bases completas ni logs completos. La evidencia histórica se conserva;
las pasadas preliminares se diferencian de la verificación final.

## 10. Verificaciones

<!-- VERIFICATION_START -->
| Comprobación final | Resultado | Tiempo |
| --- | --- | --- |
| pytest-full | 1452 passed, 5 warnings in 96.75s (0:01:36) | 100.527 s |
| pytest-invalid-env | 1452 passed, 5 warnings in 98.57s (0:01:38) | 102.286 s |
| pytest-invalid-prefix | 1452 passed, 5 warnings in 97.80s (0:01:37) | 101.7 s |
| pytest-paper-optimized | 148 passed, 2 warnings in 24.06s | 27.318 s |
| pytest-risk-optimized | 175 passed, 3 warnings in 0.94s | 2.832 s |
| pytest-agent-optimized | 103 passed, 4 warnings in 26.74s | 29.482 s |
| pytest-api-optimized | 126 passed, 2 warnings in 5.94s | 8.21 s |
| ruff-check | All checks passed! | 0.121 s |
| ruff-format | correcto | 0.114 s |
| ruff-script | All checks passed! | 0.129 s |
| ruff-script-format | correcto | 0.15 s |
| pip-check | correcto | 0.671 s |
| alembic-upgrade | correcto | 1.157 s |
| alembic-check | correcto | 1.072 s |
| diff-check | correcto | 0.048 s |

Fuentes de código/pruebas idénticas durante toda la pasada: comprobado mediante SHA-256. El reporte JSON conserva comandos y versiones Python 3.12.10 del entorno existente.

Las 1349 pruebas históricas permanecen incluidas. Sin fallos. Los warnings visibles son la deprecación HTTPX/Starlette y serialización Pydantic de datos deliberadamente inválidos (dos históricos de fecha/dinero y dos nuevos de fecha); -O añade el aviso de assertions fuera de pruebas. No se filtraron. git diff --check pasa con core.whitespace=cr-at-eol; Git advierte de CRLF a LF en documentos existentes, sin renormalización global.

Política operativa: `agent-operational-v1`, fingerprint `04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789`.

Cinco artefactos LSTM, fixture de paridad, 12 hashes 011.7 y 129 rutas protegidas intactos. Tres evaluadores offline de 011.7 sin fallos; su evaluación es de evidencia histórica, sin inferencias nuevas. Riesgo, broker, forecasting, LLM congelado, frontend, dependencias y migraciones anteriores sin diferencias. SQLite integrity_check=ok, foreign_key_check vacío; Alembic check sin operaciones pendientes.

Espacio final de la verificación: `{'C:/': 3930173440, 'D:/': 296495198208}` bytes libres. C continúa bajo 4 GiB, con excepción puntual expresa; no se declara cumplido el mínimo.

Las pasadas preliminares y de desarrollo se conservan en archivos separados; sus conteos reflejan las pruebas disponibles antes de las últimas regresiones y no sustituyen esta tabla final.
<!-- VERIFICATION_END -->

## 11. Archivos y Git

Rama main y HEAD esperado `2594e50ad552f2c14363a4cba99b78d786b242c9`.
origin/main corresponde a la referencia local del mismo hash; no se ejecutó fetch.
Working tree inicialmente limpio, sin rebase activo pese a la pestaña del IDE.
No se ejecutan git add, commit, push ni cambios de ramas, remotos, autoría, historia
o credenciales. backup/before-author-correction permanece intacta.

Los archivos nuevos/modificados se incluyen en el inventario lateral del ZIP.
Los cinco componentes aprobados modificados están justificados arriba; el resto
son módulos/pruebas/evidencias nuevas y actualizaciones documentales de alcance.

## 12. Almacenamiento y paquete

Inicial: C 3963432960 bytes (3.69 GiB), D 297076346880 bytes. El mínimo general
permanece 4294967296 bytes. La responsable autorizó expresamente la excepción
puntual para 015.A al responder «si» tras recibir la medición. No se aplica por
inferencia una excepción anterior. Intermedia: C 3951808512 y D 296988991488 bytes.
Mediciones antes/después de pruebas y final están en agent-015a-verification.json.
Sin instalaciones, descargas, eliminación de archivos o configuración global;
temporales, cachés y bases controladas se mantienen en D:.

Destino solicitado: `D:\GitHub\btc-trading-agent-review-015a.zip`.
Se crea este informe antes del ZIP. CRC, SHA-256, inventario, comparación byte a
byte y revisión de patrones de secretos se guardan junto al paquete. SHA-256 se
entrega en `btc-trading-agent-review-015a.zip.sha256`, separado para evitar una
referencia circular. Inventario en `.zip.inventory.json`. ZIP anteriores intactos.
No se incluyen .git, entornos, node_modules/dist/cachés, SQLite/WAL/SHM, .env reales,
secretos, ejecutables, logs completos, datos completos ni pesos Ollama.

## 13. Limitaciones y pendientes exactos

015.A es integración sintética bajo revisión, sin autorización para operación real.
Igualdad ticker/decisión se rechaza conservadoramente en el adaptador nuevo; el
broker original conserva su mecanismo de fases aprobado. Sin orden temporal
verificable a medianoche o cierre verificable para referencia, se bloquea. La
frontera de pruebas no es una defensa contra código local privilegiado. Los
bloqueos pueden mantener posiciones expuestas; límites 1%/2% no garantizan pérdidas.

015.B pendiente de autorización: consulta actual de restricciones MEXC, compatibilidad
del incremento Paper, adquisición/frescura reales, carga LSTM, inferencia real Qwen3
CPU/perfil/digest aprobados, guardias RAM, gateway integral real, referencia diaria
real, autorización Paper con datos públicos actuales, base operativa persistente,
ciclo completo, reinicio efectivo del backend y monitor/controles con dependencias
reales. No basta habilitar un flag: falta implementar y aprobar su frontera.

Otras etapas: excepciones de ventas durante bloqueo, dashboard, histórico fuera de
muestra, Buy & Hold, liquidación/valoración final, protección OHLC del día de
apertura, 20 ciclos académicos válidos y demostración integral de 018. Ninguno se
inicia ni se acredita con estos fixtures. ADR-016 permanece pendiente.

## Inventario de cambios de 015.A

Archivos previamente versionados modificados:

- `README.md`
- `backend/app/api/security_docs.py`
- `backend/app/core/security.py`
- `backend/app/main.py`
- `backend/migrations/env.py`
- `backend/tests/integration/test_security.py`
- `docs/academic-rubric.md`
- `docs/api-contracts.md`
- `docs/architecture.md`
- `docs/data-contracts.md`
- `docs/database-design.md`
- `docs/decisions.md`
- `docs/development-status.md`
- `docs/evaluation-protocol.md`
- `docs/local-development.md`
- `docs/paper-broker.md`
- `docs/requirements.md`
- `docs/risk-policy.md`
- `docs/security.md`
- `docs/traceability.md`

Archivos nuevos:

- `backend/app/agent/__init__.py`
- `backend/app/agent/api_contracts.py`
- `backend/app/agent/boundary.py`
- `backend/app/agent/broker.py`
- `backend/app/agent/config.py`
- `backend/app/agent/context.py`
- `backend/app/agent/controls.py`
- `backend/app/agent/dependencies.py`
- `backend/app/agent/errors.py`
- `backend/app/agent/monitor.py`
- `backend/app/agent/orchestrator.py`
- `backend/app/agent/recovery.py`
- `backend/app/agent/scheduler.py`
- `backend/app/api/routes/agent.py`
- `backend/app/db/agent.py`
- `backend/migrations/versions/b015a0000001_agent_control.py`
- `backend/tests/agent_fixtures.py`
- `backend/tests/agent_process_worker.py`
- `backend/tests/integration/test_agent_api_security.py`
- `backend/tests/integration/test_agent_extended.py`
- `backend/tests/integration/test_agent_lifecycle.py`
- `backend/tests/integration/test_agent_orchestration.py`
- `backend/tests/integration/test_agent_validation.py`
- `config/agent.json`
- `docs/agent-015a-review.md`
- `docs/agent-orchestration.md`
- `docs/evidence/agent-015a-api-security.json`
- `docs/evidence/agent-015a-controls.json`
- `docs/evidence/agent-015a-cycle.json`
- `docs/evidence/agent-015a-failure-cases.json`
- `docs/evidence/agent-015a-migration.json`
- `docs/evidence/agent-015a-protection.json`
- `docs/evidence/agent-015a-recovery.json`
- `docs/evidence/agent-015a-scheduler.json`
- `docs/evidence/agent-015a-verification-development.json`
- `docs/evidence/agent-015a-verification-preliminary.json`
- `docs/evidence/agent-015a-verification.json`
- `scripts/agent-015a-evidence.py`
- `scripts/agent-015a-failures.py`
- `scripts/finalize-agent-015a-report.py`
- `scripts/package-review-015a.py`
- `scripts/verify-agent-015a.py`

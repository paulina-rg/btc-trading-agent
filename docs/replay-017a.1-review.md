# Revisión 017.A.1 — Historical Replay

Estado: implementación y verificaciones finales completadas para revisión externa.
ADR-019 permanece pendiente de revisión
externa. Este trabajo corrige el motor experimental de 017.A; no realiza la
evaluación histórica, no inicia 017.B/017.C y no utiliza TE, MEXC, Ollama ni
inferencias auténticas nuevas. Todas las ejecuciones descritas son SYNTHETIC_TEST.

## Antecedente y alcance

Se conserva el ZIP 017.A de 657 archivos, SHA-256
`3599d894c64350e64af6ea62e84edc04a31fb1472d8b3333c4d707c744b6bc06`.
La revisión independiente ejecutó 394 pruebas distintas en Linux/Python 3.13.5:
71 replay, las mismas 71 bajo -O, y 323 de Paper Broker/riesgo. No ejecutó
independientemente las 1770 pruebas completas ni inspeccionó la base privada.
Las tres ejecuciones de 1770 y las 47 frontend anteriores corresponden a Windows.

La línea base de esta corrección registra los hashes crudos de los 657 archivos
del ZIP, evitando confundir conversión CRLF con modificación de contenido:
[baseline](evidence/replay-017a.1-baseline.json). Se conserva íntegro el trabajo
anterior, incluidas sus pruebas, evidencias, scripts y protocolo original.

El protocolo v1 conserva su fingerprint
`2fc57248cdad6478f8eae5f3f146341e0178a46fa6a6525432d980f078212b6e`.
La revisión explícita [v1.1](experimental-protocol-v1.1.md) y
[configuración](../config/evaluation-v1.1.json) usan
`301577e9951e43c6be00f15cbac454f739cc174448481fc4f46f56ed9dde8cd4`.
No cambian particiones, estrategias, escenarios, costos ni métricas.

## Reproducciones y corrección financiera

Las [reproducciones originales](evidence/replay-017a.1-original-reproductions.json)
se obtuvieron llamando al código previo, antes de corregirlo. Tras la entrada
OFFICIAL a referencia 60000, la posición era 0.205760 BTC, efectivo 37648.2272,
entrada 60030 y TP 64832.4. Con OHLC 300000/310000/250000/280000, el cruce TP de
apertura quedaba bloqueado por exposición; la evaluación posterior vendía
incorrectamente a referencia 64832.4, fuera de OHLC. También se reprodujo en
SENSITIVITY. No fueron operaciones reales.

Ahora se conserva un evento de apertura con fecha, posición, recibo de entrada,
nivel, precio, restricciones, fase, resultado y contexto. Un nivel bloqueado por
gap no se reintenta durante ese intervalo. Solo se considera el protector opuesto
si está dentro del rango y su alcance posterior a la apertura se acredita con
la convención OHLC; se revalidan todos los bloqueos. La prioridad conocida de
apertura se conserva; SL primero resuelve únicamente el orden desconocido.
No hay ejecución fuera del rango, señal nueva ni reentrada tras protección.
Es una convención del simulador, no una reconstrucción de ticks o liquidez.

Cada BUY, SELL, SL y TP permitido añade una observación posterior al fill y
recalcula patrimonio, PnL y bloqueo antes de valorar el cierre. Recibo, movimiento,
observación, estado financiero y checkpoint se comprometen atómicamente.
Una venta legítima no se revierte por costos que activan el bloqueo posterior.
Una compra cuyos costos proyectados infringen el límite diario se rechaza antes
de modificar el saldo. El bloqueo permanece durante el resto del día.

Los casos fronterizos mantienen los resultados originales exactos:

| Escenario | Referencia diaria | Apertura | Patrimonio posterior | Bloqueo inmediato esperado |
| --- | ---: | ---: | ---: | --- |
| OFFICIAL | 50096.7072 | 55635.43 | 49090.0495037616 | Sí |
| SENSITIVITY | 50088.391666545 | 55518.50 | 49076.472549325523625 | Sí |

La [reproducción corregida](evidence/replay-017a.1-corrected-finance.json)
conserva los valores exactos y los eventos posteriores, incluyendo cero ventas
nuevas en ambos gaps bloqueados y bloqueo inmediato en ambos casos fronterizos.

Las fases OPEN, POST_SIGNAL_FILL, PROTECTIVE_LEVEL_BEFORE_FILL,
POST_PROTECTIVE_FILL y CLOSE identifican observaciones; no inventan horas
intradiarias. El cierre nunca se utiliza para bloquear retroactivamente una salida.

## Equivalencia de garantías

Replay mantiene un ledger experimental separado; no reutiliza íntegramente
PaperBroker. Comparte las funciones puras aprobadas diagnostic_plan, movement,
reference_action y diagnostic_protection. No se modifican riesgo, trading,
wrappers operativos o Live Paper respecto de 017.A.

| Garantía | Frontera experimental y verificación |
| --- | --- |
| Identidad e integridad | Contratos estrictos; experimento/cartera/combinación/dataset/fecha y hashes vinculados al checkpoint real. |
| Estado administrativo | Se validan RUNNING, controles humanos y todos los bloqueos aplicables antes de ejecutar. |
| Referencia y bloqueo diario | Referencia del cierre anterior; bloqueo persistente; rechazo previo de BUY por costos y observación inmediata tras fills. |
| Exposición y compatibilidad | Se comprueban exposición, acción propuesta, estrategia, origen y fase efectiva; sin cortos ni apalancamiento. |
| Protección | Identidad, cantidad, entrada y niveles se validan antes de consumir la posición, también para SELL por señal. |
| Mercado y sizing | Contratos tipados y plan puro compartido; redondeo y restricciones de fixture explícitas. No se afirman reglas históricas MEXC verificadas. |
| Efectivo, cantidad y costos | Decimal con contexto aprobado; movement compartido y recomputado en commit; conciliación de saldos, costo de entrada y PnL. |
| Idempotencia | Unicidad por fase/fecha/combinación e identificadores externos; exclusión de escritores; eventos protectores consumidos. |
| Causalidad | Proof ligado al dataset y checkpoint persistido; contexto reconstruido desde sus 21 cierres previos; señal, apertura y protección verificadas. |
| Reconciliación | Iteradores sobre recibos, PnL y cierres; cada commit verifica continuidad y observación posterior vinculada al recibo. |

No se usan SimpleNamespace ni model_construct para eludir contratos. La etiqueta
HISTORICAL_INTERNAL no autoriza por sí sola: Store comprueba el predecesor
persistido, la fase permitida y las matemáticas. Esta frontera no emite
autorizaciones Live Paper. BUY_AND_HOLD tiene origen pasivo explícito y solo
puede realizar su compra inicial; no simula intentos de inferencia.

## Persistencia, recuperación y escala

El esquema experimental 2 (application_id 170101) usa journal compacto, blobs
inmutables direccionados por contenido y records append-only por stream.
Los checkpoints guardan referencias de cantidad y hash de cabeza, sin copiar
listas históricas acumuladas. Hay índices por combinación, fecha, fase e identidad
externa; triggers prohíben UPDATE/DELETE en registros de evidencia.

Store.latest recupera una cabeza y sus objetos actuales; History ofrece cursores
y consultas indexadas. La auditoría verifica cadenas de eventos y registros con
memoria acotada por streams/combinaciones. La exportación escribe por streaming
a temporales y renombra tras fsync. Store.events queda limitado a diagnósticos
pequeños; no se usa en ejecución, recuperación, inspección o exportación larga.
La conciliación mantiene identificadores/cantidades escalares, sin materializar
todos los payloads. El esquema operativo y sus migraciones no cambian.

Las bases schema 1 se rechazan claramente como incompatibles y se conservan;
no se migran, borran ni adoptan. El lease del sistema operativo excluye escritores
simultáneos; las transacciones unen movimiento y evidencia. Los intentos fallidos
y sus recuperaciones son registros separados e inmutables. Una respuesta perdida
antes de persistirse se considera desconocida, nunca una respuesta conservada.

La [medición final](evidence/replay-017a.1-scalability.json) compara 8, 48 y
486 objetivos ficticios desde 2035, cada uno con diez combinaciones y todas las
fases. Cada fixture se interrumpe después de un presupuesto de checkpoints y se
reanuda mediante otro proceso real. Incluye ejecución, inspección, recuperación,
exportación, integridad SQLite, conteos, bytes y memoria nativa Windows
(working set, peak working set y private bytes). No es una evaluación TE.
La [medición de desarrollo](evidence/replay-017a.1-scalability-development.json)
se conserva como antecedente y no sustituye la medición de las fuentes finales.

Medición final Windows/Python 3.12.10, con las mismas fuentes verificadas:

| Objetivos × carteras | Checkpoints | Registros históricos | SQLite bytes | Exportación bytes | Ejecución s | Inspección final s | Inspección recuperación s | Exportación s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 × 10 | 800 | 710 | 4816896 | 1012914 | 6.005 | 0.177 | 0.121 | 0.497 |
| 48 × 10 | 4800 | 4366 | 27865088 | 5888822 | 58.810 | 0.869 | 0.476 | 2.136 |
| 486 × 10 | 48600 | 43808 | 280047616 | 58609952 | 460.820 | 8.622 | 3.649 | 20.280 |

Los tiempos se midieron con otras suites de verificación concurrentes, sin
imponer un objetivo artificial de velocidad. El tiempo de ejecución suma ambos
procesos; la inspección de recuperación incluye
auditoría del estado parcial, antes de reanudar las fases pendientes. No representa
solo una consulta a la cabeza. El máximo payload de checkpoint pasa de 5197 a
5228 bytes; la suma de payloads largos es 167497360 bytes. SQLite informa
integrity_check=ok y cero errores de foreign_key_check en las tres fixtures.

Entre 8 y 486 objetivos, las fechas aumentan 60.75 veces, los registros 61.70,
SQLite 58.14 y los payloads 58.04. Esto acredita crecimiento aproximadamente
lineal en esta carga medida; no se extrapolan garantías ilimitadas de rendimiento.
El peak working set del segundo proceso pasa de 66093056 a 69599232 bytes
(1.053 veces), con private bytes finales de 50393088 y 51294208 respectivamente.
El primer proceso largo registra un máximo de 72257536 bytes; se informa también
para no confundir la memoria final con el máximo de toda la ejecución.
Son mediciones nativas de proceso, sin usar tracemalloc como sustituto de RSS.
Los máximos de ambos procesos por fixture son 67203072, 67624960 y 72257536
bytes, respectivamente. La segunda ejecución larga reanuda desde 24307
checkpoints ya comprometidos, completa 48600 y verifica las diez carteras.

| Recursos de la medición de escala | C libre bytes | D libre bytes | RAM disponible bytes |
| --- | ---: | ---: | ---: |
| Inicial | 4757377024 | 287714181120 | 5751009280 |
| Final | 4751048704 | 286968225792 | 5060079616 |

Las bases y exportaciones largas permanecen excluidas del paquete; se entregan
los conteos, medidas y hashes de fuentes, sin incorporar bases completas.

## Trazabilidad, cobertura y pruebas causales

La exportación sanitizada separa contextos, inferencias, herramientas, intentos,
fallos, recuperaciones, decisiones, ejecuciones financieras, observaciones,
protecciones y snapshots. Incluye contexto completo, predicción utilizada,
cartera, acción de referencia, propuesta validada, argumentos/resultados, versión
fixture, perfil previsto identificado como tal, opciones realmente usadas,
timestamp real, latencia, resultado o rechazo. No atribuye Qwen auténtico a
respuestas sintéticas ni exporta thinking privado.

Las pruebas reconstruyen las 16 decisiones LLM de la fixture corta exclusivamente
desde archivos exportados y verifican vínculos de contexto, predicción, herramientas
e inferencia. Los intentos START/PERSIST son distintos de los ciclos diarios;
una excepción recuperada no aumenta failed_cycles si el día termina correctamente.

La cobertura siempre usa todas las fechas esperadas de la fixture, diferenciando
finalizadas, predicciones válidas, evaluadas y faltantes. Un parcial permite
inspección, pero sus métricas financieras definitivas son null, incluso si ya
contiene un fill posterior al último cierre. La exportación final exige completar
el experimento. No se presenta un subconjunto como cobertura total.

Las negativas comprueban dataset, combinación y experimento ajenos, alteración
del contexto, fase/predecesor falsificados, recibos fuera de rango, origen inválido,
protección corrupta y cadenas de hashes manipuladas. Las fixtures registradas
son la única composición disponible; no se habilita entrada de datasets reales.

## Verificaciones y preservación

Las 1770 pruebas previas permanecen; se añaden 44 regresiones en
[test_replay_revision.py](../backend/tests/unit/test_replay_revision.py).
Cubren ambos escenarios, gaps permitidos y bloqueados, nivel opuesto, ambigüedad,
duplicados, bloqueo humano/diario/exposición, observaciones y costos, recuperación
en procesos con os._exit, contratos, persistencia, exportación, parciales e identidad.

La [verificación final](evidence/replay-017a.1-verification.json) conserva comandos,
resultados, tiempos, recursos y preservación. Las tres suites completas terminaron:

| Ejecución Windows/Python 3.12.10 | Resultado | Tiempo pytest |
| --- | --- | ---: |
| Normal | 1814 passed, 5 warnings | 565.18 s |
| APP_ENV inicialmente inválido | 1814 passed, 5 warnings | 565.79 s |
| APP_API_PREFIX inicialmente inválido | 1814 passed, 5 warnings | 470.48 s |

Los dos primeros procesos se ejecutaron simultáneamente; los tiempos no son
comparaciones de rendimiento del producto. Las 1814 son 1770 anteriores más 44
nuevas, sin eliminar pruebas.

| Suite bajo Python -O | Passed | Warnings |
| --- | ---: | ---: |
| Replay | 115 | 2 |
| Dashboard | 38 | 2 |
| Live Paper | 147 | 2 |
| Agent | 165 | 4 |
| API y seguridad | 188 | 2 |
| Paper Broker | 148 | 2 |
| Risk | 175 | 3 |

Los 19 controles obligatorios terminan con código 0. Ruff check y format --check,
pip check, frontend typecheck/lint/build y sus 47 pruebas pasan. Alembic upgrade
head y check se ejecutan contra una base aislada en D:; integrity_check devuelve
ok y foreign_key_check no devuelve filas. Los tres evaluadores offline 011.7
(compatibility, known y new) devuelven 0. El ejemplo corto exportado tiene 800
checkpoints y diez combinaciones completas. La auditoría final confirma que la
medición de escala y estas verificaciones tienen el mismo fingerprint de fuentes.

Las cinco advertencias completas son la deprecación Starlette/httpx y cuatro
avisos Pydantic de serialización en pruebas negativas que introducen fechas o
tipos inválidos. Bajo -O se añade el aviso de pytest sobre asserts fuera de módulos
reescritos. Las comprobaciones del motor no dependen de assert. Se conservan
[extractos de warnings](evidence/replay-017a.1-warnings.json); no se ocultan ni se
cambian dependencias para silenciarlas.

Los 129 paths protegidos, 12 hashes congelados, cinco artefactos LSTM/escaladores,
manifiesto, fixture de paridad, políticas, dependencias, migraciones, evaluadores,
43 archivos frontend y las 273 evidencias de la línea base se conservan byte por
byte. No se detectan cambios fuera del alcance permitido respecto de 017.A.
Las matemáticas extraídas en 017.A se verifican además por AST contra HEAD.
No hay nuevas extracciones ni modificaciones operativas en esta corrección.

La base data/runtime/agent.sqlite3 conserva como condición inicial el SHA-256
`f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`.
La verificación final obtuvo exactamente el mismo hash. Se mantiene el estado registrado:
STOPPED, 50000 USDT, 0 BTC, una predicción, una decisión, un ciclo COMPLETED,
un recibo NO_ORDER y cero órdenes. No se migra, copia ni escribe la base.

HEAD verificado `9b4c9152fb1e6ccf5eb9c719ad3695abb7ed7e39`.
Respaldo verificado `2baf983f32506e73fb568d701d967190dbba9085`.
No se ejecutan git add, commit, push, rebase ni modificaciones de ramas/remotos.
Los cambios autorizados anteriores continúan sin commit.
El índice sigue vacío. git diff --check termina con código 0; informa únicamente
la advertencia CRLF preexistente de backend/app/schemas/common.py, cuyo hash crudo
permanece intacto. [Registro técnico y cambios](evidence/replay-017a.1-final-technical.json).

## Limitaciones y siguiente etapa

ADR-019 permanece pendiente. La corrección y el volumen sintético no prueban
desempeño financiero ni reproducen el pipeline académico original. Antes de
017.B siguen pendientes autorización expresa, reproducción efectiva del pipeline
y correspondencia exacta con particiones originales, procedencia de artefactos,
reglas históricas de mercado y composición auténtica congelada. La explicación
documental de TR conserva segmentos y discontinuidades originales de 8/48 horas;
no autoriza rellenar fechas ni normalizar timestamps. TE sigue sin evaluarse.

No se instalan dependencias ni se cambian configuraciones globales. Temporales,
cachés y bases de prueba se mantienen en D:. Cada medición exige C >= 4294967296
bytes. Recursos al finalizar la verificación: C libre 4748079104 bytes, D libre
286605357056 y RAM disponible 5916426240. Las mediciones posteriores figuran en el
registro técnico. El inventario externo registra además los recursos después del
empaquetado.

## Entrega

El informe se crea antes del empaquetado. El destino autorizado es
`D:\GitHub\btc-trading-agent-review-017a.1.zip`, con inventario y SHA-256 separados.
Se preservan ZIP anteriores. Se verifican CRC, tamaños, hashes e igualdad de
cada archivo con las fuentes; se excluyen bases, datasets reales, secretos,
.git, entornos, dependencias instaladas, dist, cachés, logs y temporales.
El checksum definitivo se entrega fuera del ZIP para evitar una referencia circular.

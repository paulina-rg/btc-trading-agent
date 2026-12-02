# Revision 017.A — Historical Replay sintetico

Estado: infraestructura 017.A implementada y verificada localmente con datos
sinteticos; entrega para revision externa. Las 19 comprobaciones finales
solicitadas terminaron con codigo cero.
No constituye aprobacion externa de ADR-019 ni autorizacion de 017.B.

## Alcance y aprobaciones

Prompt 017.A autoriza exclusivamente infraestructura experimental sintetica.
La responsable aprobo el Protocolo Experimental v1, explico documentalmente los
segmentos originales TR y autorizo observaciones financieras en apertura y nivel
protector antes del fill, seguidas de valoracion al cierre. Los antecedentes del
[preflight](replay-017a-preflight.md) se conservan con su resolucion posterior.

No se cargo TE, calcularon sus metricas, entreno LSTM, reajustaron escaladores,
consultaron MEXC/Ollama, iniciaron servicios o nuevas etapas, modificaron prompts,
politicas o cartera, instalaron dependencias ni ejecutaron git add/commit/push.
No se atribuyen aprobacion academica, veinte ciclos, superioridad o rentabilidad.

## Configuracion, arquitectura y archivos

Configuracion: [evaluation-v1.json](../config/evaluation-v1.json).
Fingerprint canonico SHA-256:
`2fc57248cdad6478f8eae5f3f146341e0178a46fa6a6525432d980f078212b6e`.
Identidad real esperada del dataset y modelos no habilita su ejecucion. El
cargador fija toda la metodologia y rechaza claves duplicadas, valores no finitos,
campos desconocidos y cambios de parametros/identidades/combinaciones.

Nuevos modulos `backend/app/replay/`: config, data, strategies, forecasting,
broker, contracts, phases, checkpoints, engine, metrics, export, cli e inicializador.
Nueva suite: `backend/tests/unit/test_replay.py`. Nuevos scripts de verificacion
y empaquetado, protocolo, diseno e informes/evidencias con prefijo replay-017a.
Se actualizan README y los doce documentos de arquitectura/trazabilidad/contratos
indicados en el prompt, conservando sus antecedentes historicos.

Ampliaciones compartidas:

| Archivo | Motivo y alcance | Contrato conservado |
| --- | --- | --- |
| backend/app/risk/engine.py | Extraer diagnostic_plan con constructores de modelos historicos tipados | _plan usa OrderPlan/PositionProtection originales; formulas identicas |
| backend/app/risk/protection.py | Compartir comprobaciones mediante diagnostic_protection | validate_protection conserva modelo original y sus comprobaciones |
| .gitignore | Excluir data/experiments/ | No versionar bases/manifiestos de ejecucion privados |

No hay cambios a PaperBroker, LedgerReferenceBroker, LiveBroker, LLM,
mercado, forecasting original, DB operativa, migraciones, dependencias o frontend.
No se requiere nueva migracion Alembic. Se comparten reference_action, diagnostic_plan, movement y diagnostic_protection;
los wrappers previos conservan sus modelos/defaults. No se copia el backend Live
Paper completo. El enum Strategy operativo vuelve a ser identico a HEAD; la
identidad lineal se declara exclusivamente en ReplayIdentity.

## Particiones, proveedor y causalidad

TR 2017-11-15–2024-03-10, 2265 ejemplos; VA 2024-03-11–2025-07-08, 485;
TE 2025-07-09–2026-11-06, 486. Total 3236. TR contiene 2308 fechas calendario
menos 43 objetivos excluidos: 21 por transicion de 8 h y 22 por transicion de 48 h.
Segmentos reportados: 281 + 188 + 1796. No se modifican fechas o conteos.

La procedencia original, nombres y hash del archivo de particiones constan en
[el protocolo](experimental-protocol-v1.md). La revision original fue comunicada
por la responsable; no se presenta como inspeccion local nueva. La coincidencia
efectiva de pipeline/particiones sigue siendo condicion de 017.B.

OriginalClose preserva timestamps, incluidos los de 16:00 UTC. La construccion
reinicia despues de una transicion distinta de 24 h; no imputa ni atraviesa
segmentos. El proveedor diario sintetico valida OHLC, volumen, continuidad y
ventanas. Entrega DecisionView con exactamente 21 velas anteriores, 20 retornos,
SMA20 y volatilidad muestral mediante el constructor original.

La fixture propia usa 29 velas en 2035: 21 de contexto y ocho objetivos. Son
fechas de prueba, no un desplazamiento de las particiones originales. Alterar
exclusivamente futuro no cambia snapshot, prediccion controlada o decision anterior.

Fases: DAY_READY, CONTEXT_PREPARED, PREDICTION_STARTED, PREDICTION_PERSISTED,
DECISION_COMMITTED, OPEN_REVEALED, OPEN_RESOLVED, CLOSE_REVEALED,
PROTECTION_RESOLVED, DAY_FINALIZED. PhaseProof exige checkpoint comprometido
vigente, hash, combinacion y fecha; la transicion compara todo el estado anterior.
El contexto de decision nunca recibe el proveedor completo. No basta un UUID,
booleano, etiqueta o timestamp. La decision es inmutable despues de revelacion.

Fecha observada, objetivo, cutoff, decision/ejecucion efectiva, disponibilidad
del cierre y timestamps reales son distintos. generated_at permanece real UTC;
la duracion registrada de prediccion controlada usa reloj monotono. No se
atribuye esa latencia a inferencia autentica LSTM/Qwen3 ni a rentabilidad.

## Frontera financiera y estrategias

Diez identidades de sesion/cartera: cinco estrategias por dos escenarios.
Cada una empieza con 50000 USDT y conserva efectivo, posicion, referencias,
bloqueos, decisiones y checkpoints independientes. No se agregan sus capitales.

Activas: referencia LSTM estricta, agente fixture que coincide/discrepa y
LINEAR_REFERENCE identificada como lineal. NativePlanInput es accion nativa,
no una respuesta Qwen3 fabricada. Sus planes conservan diagnostic_only=true.
El recibo HISTORICAL_INTERNAL solo modifica el estado experimental en su commit;
no es una credencial operativa ni un BrokerReceipt Live Paper. Los contratos
diagnosticos anteriores mantienen operational_authorization=false y authorized=false.

OFFICIAL fee 0; SENSITIVITY fee 0.0005; ambos slippage adverso 0.0005 por lado.
Se conservan riesgo 1%, SL 4%, TP 8%, exposicion 50%, perdida diaria 2%, paso
0.000001 BTC, long-only, una posicion y ausencia de excepciones protectoras.
No hay recompras, parciales, leverage o cortos. Se mantiene Decimal de 100 digitos.

BUY_AND_HOLD compra una vez a la primera apertura, aplicando costos y floor al
incremento; conserva residual y no usa limites activos, SL/TP o modelos. CASH
mantiene 50000, sin interes, orden, decision o prediccion ficticia. Ambos tienen
curva diaria comparable y frontera separada de autorizacion operativa.

## Referencia diaria, proteccion y finalizacion

Referencia: cash anterior + BTC anterior por cierre t, unica por objetivo y
conservada en los checkpoints. No se usa apertura o cierre futuro como referencia.
El bloqueo es monotono dentro del dia. Controles: humano, integridad, limites,
proteccion permitida y senal. Una salida bloqueada permanece no ejecutable.

Gaps usan apertura y costos; proteccion ejecutada invalida la senal y evita
reentrada. OHLC: SL solo, TP solo, ambos SL primero. Cruce registra nivel,
precio, ambiguedad, bloqueo, intervalo objetivo y disponibilidad; instante exacto
intradía null. No se deduce secuencia del orden de lectura de high/low.

En el dia de entrada se exige posicion/recibo de compra en apertura, decision
previa, precio vinculado y proteccion persistida antes de revelar extremos.
Los cambios de posicion y pruebas causales incompatibles se rechazan. La fase
unica consume el intervalo una vez, con estado y cursor atomicos. Los brokers
anteriores conservan su rechazo temporal; Live Paper sigue usando solo puntos.

La convencion aprobada observa apertura y nivel protector modelado antes del
fill, resuelve proteccion y valora el cierre despues. Un cierre adverso posterior
no bloquea retroactivamente el SL. El cierre exclusivo esta disponible a la
medianoche siguiente, pero sus eventos pertenecen al intervalo financiero objetivo;
no se inventa una hora intradía ni se retrocede el reloj.

Patrimonio principal: cash + quantity por ultimo cierre. Se calcula adicionalmente
liquidacion teorica neta de costos sin venta, orden, recibo o alteracion del PnL
realizado/Win Rate. Se distingue de la liquidacion obligatoria academica anterior;
la aprobacion de esta convencion es de la responsable, no atribuida al profesor.

## Prediccion, Qwen3 y metricas

Adaptadores de entrada original y contexto de herramientas se preparan sin
activar modelos/proveedores autenticos. ZERO_RETURN es cero exacto; predicciones
LSTM/lineales de ejecucion son controladas. LinearRegression de prueba se ajusta
solo con una fixture sintetica propia; no son coeficientes academicos. Qwen3
conserva modelo/digest/perfil/guardias/prompts y no se consulta.

La evidencia de inferencia fixture incluye contexto exacto, cartera, escenario,
identidad, modelo controlado separado del modelo futuro, herramientas/resultados,
intento y timestamps reales. No equivale a nueva inferencia Qwen3 ni a recuperacion
autentica. No se selecciona entre respuestas segun rentabilidad.

Metricas: MAE/RMSE/exactitud direccional con cero separado y cobertura explicita;
patrimonio observado/liquidacion teorica, retornos, PnL total/realizado/no realizado,
drawdown diario positivo con capital inicial, Win Rate, operaciones/posiciones,
ganadoras/perdedoras/cero, comisiones y slippage informativo, exposicion media,
proporcion de cierres con BTC, rechazos, ciclos validos/fallidos/cancelados y
latencias controladas. Denominadores vacios null; no imputacion de faltantes.

Comparacion emparejada LLM/referencia por escenario y periodo: deltas financieros,
costos, exposicion, operaciones, rechazos y coincidencia/discrepancia de acciones.
Las carteras pueden diferir: no equivale a acciones bajo contexto identico.
No se afirma causalidad o significancia. La latencia adicional autentica del
LLM no ha sido medida; no debe inferirse de la duracion de una fixture.

Ejemplos manuales: curva 50000,55000,44000,52800 da retorno 0.056 y MDD 0.20;
PnLs 100,-50,0 dan Win Rate 1/3. Los ejemplos financieros aprobados a precio
60000 se verifican en ambos escenarios, sin modificar expectativas anteriores.
Ver [metricas manuales](evidence/replay-017a-manual-metrics.json).

## Persistencia, fallos, reinicio y exportacion

SQLite experimental separado, schema 1/application_id 170001, manifesto propio,
fuentes/versiones/hash del dataset fijo, unicidad de fases, triggers inmutables,
cadena de checkpoints y lease OS. No se adoptan bases ajenas ni rutas operativas.
Transacciones BEGIN IMMEDIATE/FULL; fallo previo al commit revierte todo el paso.

Fallo conserva fase y causa, detiene el experimento y exige resume-synthetic.
Sin fallback/HOLD artificial, cambio de estrategia/temperatura o nueva respuesta
para buscar otra accion. Una operacion comprometida se recupera de su recibo,
sin repeticion. Una prediccion iniciada sin resultado queda incierta y se registra
como tal en recuperacion explicita; no se afirma haber conservado una respuesta
no persistida. La regla sintetica no autoriza reintentos reales en 017.B.

La suite usa os._exit y otro proceso Python para recuperar intentos inciertos,
BUY, proteccion SL y SELL. Tambien comprueba escritor concurrente, manifest
incompatible, base ajena, checkpoints alterados, rollback e idempotencia.
Los hashes no protegen frente a un administrador que reescriba coherentemente
codigo, manifiesto y base; no se promete esa propiedad.

CLI local: validate-config, create-synthetic, run-synthetic, resume-synthetic,
inspect, reconcile, export. No hay servidor HTTP, frontend, ruta de dataset real,
flag TE, acceso a LiveDatabase o secretos en argumentos. Exportaciones completas,
ordenadas e idempotentes con Decimal textual, procedencia SYNTHETIC_TEST,
cobertura, null y hashes. No sobrescriben contenido distinto ni incluyen thinking.
Los comandos y requisitos de recuperacion estan en [replay.md](replay.md).

## Verificaciones, conservacion y limitaciones

Las dos primeras suites de desarrollo tuvieron 58 aprobadas y un fallo de
reinicio porque se cambiaron las fuentes/esquema mientras seguia la ejecucion.
No son verificaciones finales. La ejecucion estabilizada posterior aprobo 67;
el caso multiproceso aislado tambien paso. Se ampliaron despues sus parametros
para BUY/SL/SELL. Los resultados definitivos figuran al final tras terminar
la verificacion completa; no se suman suites superpuestas como pruebas distintas.

La primera verificacion completa posterior detecto 18 fallos en cada una de
las dos ejecuciones terminadas: 1751 aprobadas. Catorce provenian de ampliar
Strategy operativo y cambiar el enum/longitud SQLite; cuatro de una expectativa
incorrecta de la fixture multiproceso. Se cancelo exclusivamente el proceso
propio de verificacion pendiente para corregirlos. Evidencia intermedia:
[development-verification](evidence/replay-017a-development-verification.json).

Se restauro common.py byte por byte y se aislaron las identidades lineales en
ReplayIdentity/ReplayPlan/ReplayProtection. Las dos pequenas ampliaciones de
riesgo comparten constructores sin cambiar formulas; su AST numerico coincide
con HEAD al sustituir solo nombres de constructores. Las fixtures controladas
ahora ejercitan SL en el tercer dia y SELL en el octavo: se cambio el guion de
prueba para cubrir esas interrupciones, no una politica o prediccion autentica.
La verificacion focalizada posterior aprobo 247 casos, incluidos 175 de riesgo,
70 de replay y dos de persistencia/Alembic. La regresion adicional de aislamiento
lineal y Alembic aprobo otros dos casos superpuestos; no se suman como cobertura
independiente.

Las duraciones de prediccion, decision fixture y fases se registran con reloj
monotono. cycle_processing_ms suma procesamiento de fases y excluye commits e
intervalos detenidos; no se presenta como latencia autentica del ciclo LLM.
La comparacion incluye latencia adicional fixture y latencia autentica LLM null.

Congelados: verificar cinco LSTM/escaladores, fixture de paridad, tres politicas,
config Live Paper, 129 rutas protegidas, 12 hashes y tres evaluadores 011.7;
frontend, dependencias, migraciones y evidencias historicas conservados byte
por byte. Las unicas ampliaciones compartidas son los constructores internos de resultados
de riesgo documentados; sus formulas y wrappers anteriores se conservan.

Cartera inicial/final debe conservar SHA-256
`f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`:
STOPPED, cash 50000, BTC 0, una prediccion/decision/ciclo COMPLETED/NO_ORDER y
cero ordenes. La consulta inicial fue mode=ro/query_only; las comprobaciones
posteriores son hashes. Sin migracion, copia al ZIP o apertura mediante LiveDatabase.

Recursos medidos en [preflight](evidence/replay-017a-preflight.json) y en la
verificacion final. Minimo permanente C: 4294967296 bytes. Temporales, bases,
resultados y caches nuevas permanecen en D:, sin instalaciones.

Antes de 017.B: autorizacion nueva, revision externa, originales/pipeline y
particiones exactas, identidad CSV, procedencia/pipeline lineal, reglas historicas
de mercado y composicion autentica LSTM/Qwen3 bajo guardias congeladas. Minimos
cero, maximos ausentes y precision son convenciones de fixtures, no metadatos
historicos MEXC. No se afirma que TE nunca fue consultado; la futura evaluacion
es retrospectiva y Qwen3 puede conocer hechos por preentrenamiento. Apertura
exacta, secuencia OHLC y slippage mantienen las limitaciones del protocolo.

Git: main sobre 9b4c9152fb1e6ccf5eb9c719ad3695abb7ed7e39, sin staging/commit/push,
respaldo 2baf983f32506e73fb568d701d967190dbba9085 intacto. ADR-019 pendiente de
revision externa. No se declara completada la evaluacion historica.

## Artefacto de revision

Ruta solicitada: `D:\GitHub\btc-trading-agent-review-017a.zip`.
Inventario lateral: `btc-trading-agent-review-017a.inventory.json`.
Checksum lateral: `btc-trading-agent-review-017a.sha256`.
El checksum se genera despues del informe para evitar autorreferencia circular.
El paquete debe pasar CRC, igualdad de bytes, tamanos, inventario y escaneo de
secretos conocidos; excluye bases, dataset, caches, .git, .venv, node_modules,
dist, secretos y logs completos. ZIP anteriores se conservan.

## Resultados finales verificados

[Evidencia completa](evidence/replay-017a-verification.json). Python 3.12.10
y Node v24.22.1; dependencias existentes, sin instalaciones.

| Comprobacion | Resultado |
| --- | --- |
| alembic-check | Codigo 0; correcto |
| alembic-upgrade | Codigo 0; correcto |
| format | Codigo 0; correcto |
| frontend-build | Codigo 0; correcto |
| frontend-lint | Codigo 0; correcto |
| frontend-tests | ℹ pass 47 |
| frontend-typecheck | Codigo 0; correcto |
| full | 1770 passed, 5 warnings in 728.29s (0:12:08) |
| invalid-env | 1770 passed, 5 warnings in 729.70s (0:12:09) |
| invalid-prefix | 1770 passed, 5 warnings in 435.19s (0:07:15) |
| optimized-agent | 165 passed, 4 warnings in 180.70s (0:03:00) |
| optimized-api | 188 passed, 2 warnings in 137.41s (0:02:17) |
| optimized-dashboard | 38 passed, 2 warnings in 11.01s |
| optimized-live | 147 passed, 2 warnings in 294.33s (0:04:54) |
| optimized-paper | 148 passed, 2 warnings in 93.83s (0:01:33) |
| optimized-replay | 71 passed, 2 warnings in 137.83s (0:02:17) |
| optimized-risk | 175 passed, 3 warnings in 3.32s |
| pip | Codigo 0; correcto |
| ruff | Codigo 0; correcto |

Las tres suites completas tienen 1770 pruebas cada una: 1699 conservadas mas
71 nuevas. Los subconjuntos -O se superponen; no se suman como cobertura distinta.
Frontend: 47 pruebas nativas, typecheck, lint y build correctos; 43 archivos
frontend identicos byte por byte a la entrega aprobada. Ruff check/format,
pip check y Alembic upgrade/check correctos. Base aislada: integrity_check=ok,
foreign_key_check vacio. Sin nueva migracion y sin tocar la base operativa.

Los tres evaluadores offline 011.7 devolvieron 0. Cinco artefactos, fixture,
12 hashes, tres fingerprints, configuracion Live Paper y 129 rutas protegidas
se conservaron. La comparacion AST de los dos helpers financieros es identica
a HEAD sustituyendo solo nombres de constructores.

Los avisos se conservan en [warnings](evidence/replay-017a-warnings.json):
deprecacion Starlette/HTTPX, serializacion Pydantic en pruebas intencionales
de datos invalidos y advertencia Pytest bajo -O. No se instalaron paquetes ni
se silenciaron advertencias. git diff --check devuelve 0; conserva el aviso
CRLF de common.py, cuyo hash original permanece intacto.

El primer comparador de conservacion del verificador confundia normalizacion
Git/CRLF con cambios de contenido. Se corrigio exclusivamente ese comparador
y se reevaluaron bytes aprobados, frontend y rutas protegidas, conservando
los mismos 19 resultados y comprobando identidad de fuentes/versiones. No se
descarto ninguna prueba fallida ni se omitieron comprobaciones.
[Registro anterior a la correccion de EOL](evidence/replay-017a-preservation-before-eol-reassessment.json).

Experimento de evidencia: 6a824660-0917-4c6f-9e76-6c1f7abf3669, COMPLETED_SYNTHETIC, diez
combinaciones y 800 checkpoints. Exportaciones en docs/evidence/replay-017a-*
con procedencia explicita, hashes y Decimal textual. No son resultados TE.
La [CLI en procesos independientes](evidence/replay-017a-cli.json) tambien
completo creacion, ejecucion, inspeccion, resume, reconciliacion y dos
exportaciones idempotentes; todos devolvieron 0 y conservaron 800 checkpoints.

Recursos finales antes de empaquetar: C libre 4699705344 bytes, D libre 288271433728 bytes,
RAM disponible 5548077056 bytes. C permanece sobre 4294967296. El inventario lateral
del ZIP registra tambien los recursos despues de empaquetar. Se conservan
las mediciones historicas del preflight y de las verificaciones intermedias.

Cartera: hash inicial/final identico al esperado, STOPPED, cash 50000, BTC 0,
un ciclo COMPLETED/NO_ORDER y cero ordenes. HEAD y respaldo coinciden con los
valores del prompt; no hay staging, commit, push, cambio de rama o remoto.
[Comprobaciones tecnicas finales](evidence/replay-017a-final-technical.json).

017.A queda implementada y comprobada para revision; ADR-019 sigue pendiente
de revision externa. 017.B/017.C y 018/019 no se iniciaron.

Inventario de cambios: [source-changes](evidence/replay-017a-source-changes.json).

# 018.A — Validación integral controlada

Estado: **ejecutada e implementada, pendiente de auditoría independiente**.
No se declara aprobada. Fecha: 2 diciembre 2026 (UTC−6).
018.B, 018.C, 018.D y 019 no iniciadas ni autorizadas por esta entrega.

## Autorización y cierre de 017

Prompt 018.A comunica la aprobación técnica externa de ChatGPT de 017.C y el
cierre técnico de la etapa principal 017. La revisión independiente comunicó
1504 miembros, 742/742 fuentes históricas, 280/280 protegidos, 12/12 derivados,
corrección mínima F01, conservación de `paired` y `.env.example`, evidencia de
1889 backend, 191 replay y diez regresiones F01, comparación estructural y ausencia
de bloqueantes nuevos. Son verificaciones independientes comunicadas por la
responsable; no se presentan como ejecuciones nuevas de Codex en 018.A.
ADR-021 queda técnicamente aprobada en ese alcance; no concede nota académica.

Codex verificó nuevamente los dos hashes autorizados, CRC, tamaños y SHA-256 de
los 1504 miembros, unicidad sin distinguir mayúsculas, rutas y enlaces. Los
miembros actuales de la raíz coinciden por bytes con el repositorio al inicio.
Los 742 miembros bajo `audit/historical-source/` son fuentes históricas distintas
de la raíz actual; no se cargaron para ejecutar otra evaluación.

| Identidad inicial | Valor |
| --- | --- |
| Rama | `main` |
| HEAD | `30ca85342797df35cf69ab0e1118de0025f4856b` |
| Índice SHA-256 | `5aee7a88a7fab5ec5629b66667f447565ce803fdac4db38f6253750925627b81` |
| Backup protegido | `2baf983f32506e73fb568d701d967190dbba9085` |
| ZIP 017.C | `D:\AI-Dev\audits\017c-20261202\btc-trading-agent-review-017c.zip` |
| SHA-256 ZIP | `95c482fdf6efbe6be445c706d7deb6a25815a3ee007d20fd78738f925117c038` |
| Inventario 017.C | `D:\AI-Dev\audits\017c-20261202\btc-trading-agent-review-017c.inventory.json` |
| SHA-256 inventario | `710979e5eeec1f9ae58ce813bfdd308214b1b72ce6777ae6a15778aca423e0f9` |

Working tree inicialmente con cambios de 017 y archivos no registrados. Se
conservan; no se exige limpieza ni se revierte, prepara o confirma nada. El
[registro inicial](evidence/validation-018a/baseline.json) enumera estado,
versiones básicas, procesos visibles, disco, inventario y 564 hashes de artefactos,
datos y evidencias previas. Se tomaron lecturas iniciales preliminares antes del
registro; el primer script y la matriz son infraestructura nueva identificada.
`Get-CimInstance` no pudo enumerar procesos por permisos; `Get-Process` registra
solo los procesos visibles al contexto de ejecución. No se supone visibilidad total.
La RAM física real se midió en environment-final.json al cierre; falta una
medición inicial de RAM. Los lectores de 6 GiB de las fixtures son sintéticos,
no mediciones del equipo. C: inicial 6449115136 bytes libres; D: 284120264704.

## Arquitectura de pruebas y aislamiento

La [matriz previa](evidence/validation-018a/coverage-plan.md) identifica requisito,
pruebas, cobertura efectiva, nivel, procedencia, evidencia anterior, brecha,
comprobación propuesta y resultado esperado antes de agregar pruebas.

Se reutilizan `tests/live_fixtures.py`, `agent_fixtures.py`, fixtures de broker,
relojes, MockTransport, workers de recuperación y CDP de 016.1. No hay otro motor
financiero. Riesgo, contabilidad, idempotencia, reconciliación y SQLite son reales.
No hay modificaciones en `backend/app/`, frontend, migraciones o configuraciones.

Cuatro escenarios nuevos conectan API autenticada → START/preparación → mercado
controlado → **LSTM original CPU** → contexto → tres herramientas → respuesta
Ollama controlada → riesgo → broker → persistencia → dashboard. HOLD, BUY, SL y
TP exportan estados, proyección, predicción y todas las tablas pobladas. SELL de
dos días y rechazo utilizan las dependencias sintéticas existentes, declaradas
expresamente; no se atribuye a esos dos escenarios una predicción LSTM auténtica.
La interfaz real se verifica separadamente con el servidor controlado de 016 y
con una composición LiveRuntime aislada para STOP durante mercado/inferencia/finanzas.

Las bases nuevas se ubican exclusivamente bajo `.cache/validation-018a/` y las
fronteras controladas existentes bajo `.cache/agent-015a/`, en D:. Ninguna base
operativa/histórica se abre con SQLite en esta etapa; la preservación lee bytes.
No se llama `create_live_app` contra la cartera privada. La suite existente usa
su seam de aislamiento al probar esa factory, como ya estaba aprobado.
No se añadieron rutas productivas, selección HTTP de bases ni bypass financiero.
Las barreras de archivo del servidor nuevo son exclusivamente del harness en D:.

Toda evidencia nueva se clasifica **CONTROLLED/SYNTHETIC_TEST**. Los contratos
internos sin modificar de LiveRuntime conservan etiquetas `LIVE_PAPER_015B`,
`REAL_MARKET` o `OLLAMA_LOCAL_GROUNDED`; **no prueban autenticidad** cuando están
dentro de estos envelopes. Se retienen además las marcas `SIMULATED_HTTP`, rutas
de transporte y descripción de la fixture. Las capturas 016 muestran el banner
CONTROLLED_015A; tampoco son ciclos auténticos.

MEXC y Ollama usan transportes controlados, sin conexiones auténticas. Los
servidores de navegador solo escuchan en loopback; no se amplió Host, Origin,
proxy ni seguridad. Chrome no respondió a CDP en dos ejecuciones dentro del
sandbox; las pruebas pasaron en el host con aprobación de ejecución, conservando
fallos y sin desactivar el sandbox de Chrome. Temporales/perfiles propios en D:.
Los reportes de navegador comprueban cierre de procesos propios; no se detuvieron
procesos ajenos. No se inició Ollama ni se descargaron dependencias o modelos.

## Matriz de resultados CP-01 a CP-09

Resultado técnico controlado; no aprobación académica ni prueba de disponibilidad
de servicios reales. [Nodeids y resultado final](evidence/validation-018a/summary.json)
permiten revisar las pruebas efectivamente ejecutadas. La matriz previa conserva
la procedencia de los componentes sustituidos en cada nivel.

| Caso | Cobertura nueva/reutilizada y resultado | Nivel y límite |
| --- | --- | --- |
| CP-01 | Satisfactorio controlado: cliente timeout/conectividad/503, tres intentos totales, HTTP 429/418; admisión concurrente, persistencia de cooldown/review_required, bloqueo previo a nuevas llamadas y reapertura | Cliente real con MockTransport; `test_agent_lifecycle`, `test_agent_failure_revision`, `test_live_acquisition_controls`; no rate limit real |
| CP-02 | Satisfactorio controlado: ticker antiguo/futuro, reglas antiguas, vela abierta, fechas/UTC/ventanas inválidas y reloj ambiguo; referencia ausente espera solo antes de 00:05; inválidos/rate limit y ausencia posterior fallan | `test_live_authorization`, `test_market_service`, reloj y `test_live_signal_position`; no alterar reloj del sistema |
| CP-03 | Satisfactorio controlado: servicio indisponible, conexión y timeout; falla segura, sin propuesta válida ni ejecución; guard retenido mientras sigue trabajo admitido | Cliente LLM, preparación Live y validación del agente; no detener Ollama real |
| CP-04 | Satisfactorio controlado: JSON malformado/duplicado, schema, acción/fecha/símbolo/reason fuera de opciones, herramientas desconocidas/argumentos inválidos, invención, presupuesto de rondas y plazo | `test_llm`, `test_llm_grounded`, validación integrada; sin reparación/fallback ni ejecución directa |
| CP-05 | Satisfactorio controlado: clave administrativa/gateway ausente/incorrecta; autenticación anterior a efectos, body/contexto; sanitización y separación de autoridad | ASGI real y gateway con transportes controlados; nuevas pruebas rechazan START no autenticado |
| CP-06 | Satisfactorio controlado: efectivo mínimo insuficiente y cero, costos OFFICIAL/SENSITIVITY, Decimal/lattice y conservación; rechazo integral MINIMUM_ORDER_NOT_MET | Riesgo/broker reales; nuevo rechazo con mínimo sintético 60000, sin alterar risk-v1; cartera permanece 50000 USDT/0 BTC |
| CP-07 | Satisfactorio controlado: ciclos repetidos, solicitudes/recibos/eventos idénticos, dos schedulers y protectores concurrentes, reapertura, una sola ejecución/contabilización | `test_paper_broker`, `test_paper_revision`, orquestación/historial; no promesa de orden global de solicitudes aún no admitidas |
| CP-08 | Satisfactorio controlado: procesos separados y `os._exit` con transacción no confirmada; reservas recuperadas; STOPPED/generación nueva, cartera y ledger preservados, bloqueo diario/cooldown/exclusión entre procesos | Workers aprobados, pruebas LiveDatabase/monitor/recovery; inconsistencia deliberada bloquea recuperación y no reinicializa capital |
| CP-09 | Satisfactorio controlado: botón real STOP durante preparación y, en composición aislada, mercado/inferencia/transición previa a transacción; generación invalida ejecución pendiente; posteriores llamadas antiguas rechazadas | CDP, API/controles y broker reales; una llamada de mercado admitida puede terminar; no se afirma cancelación remota; STOP no liquida posición |

STOP se interpreta en su límite transaccional efectivo, no como cancelación de
paquetes HTTP ni como prioridad universal sobre controles posteriores. Si una
operación ya se confirmó antes de STOP, se conserva; no se revierte contabilidad.
La prueba financiera sitúa la barrera antes del dispatch transaccional y los
tests existentes comprueban el CAS dentro de la transacción.

## Seguridad y navegador

Sesiones opacas revocables en memoria, rotación, logout, expiración/inactividad,
cookie HttpOnly/SameSite Strict, CSRF ligado a sesión, Host/Origin exactos,
headers ambiguos, body/tamaño, API key independiente, validación final de sesión,
logs/respuestas sanitizados y proxy Vite acotado se reejecutaron. No hay secretos
VITE ni credenciales en almacenamiento persistente. La inspección y el empaquetador
comprueban valores secretos conocidos y marcadores; no se afirma detección universal.

La [inspección estática](evidence/validation-018a/static-inspection.json) enumera
rutas y hashes. MexcClient solo admite `/api/v3/time`, `/api/v3/klines`,
`/api/v3/exchangeInfo`, `/api/v3/ticker/price` mediante GET, con allowlist,
TLS verificado, sin redirects ni trust_env. No se observó cliente firmado ni ruta
para órdenes reales; contratos negativos rechazan endpoints/herramientas arbitrarios.
Las tres herramientas solo consultan contexto; no reciben archivos, comandos,
secretos, cantidades, políticas o facultad de ejecutar. No se intentó una orden real.

[Navegador principal](evidence/validation-018a/validation-018a-browser.json):
20 comprobaciones, 11 capturas; dos pestañas autenticadas reales, cookie protegida,
red lenta/offline/recuperación, respuesta START tardía, STOP perdido e incierto,
STOP manual confirmado, cancelación de lectura durante logout, respuesta vieja
sin restaurar finanzas, revocación observada desde la otra pestaña al consultar,
controles equivalentes con un solo POST, navegación preservando incertidumbre,
cuatro tamaños sin desbordamiento y almacenamiento persistente vacío.
Network contabilizó dos START y tres STOP en ese escenario, sin PAUSE ni
solicitudes externas de la página. Las lecturas no añadieron POST administrativos;
las pruebas de agente verifican además que polling no llama mercado/LSTM/LLM.

Los scripts `validation-018a-stop-browser.mjs` y `validation-018a-stop-server.py`
complementan CP-09 con tres fases. Exportan outcome, tablas, cartera, solicitudes
y generación tras liberar cada barrera, sin endpoints nuevos. No se identifica
logout/abortar fetch/cerrar pestaña con STOP del backend.

Cobertura de concurrencia: backend START en preparación frente a otro START,
PAUSE/STOP; controles antes de commit; schedulers/protectores y recibos simultáneos;
frontend deduplica controles compartidos y descarta estados obsoletos. Las dos
pestañas del navegador prueban sesión compartida y revocación, no un nuevo
protocolo de ordenamiento global entre pestañas. Esa garantía no forma parte del
contrato aprobado. No quedan pruebas que necesiten interacción humana para el
alcance automatizado ejecutado; una demostración presencial corresponde a 018.C.

## Finanzas, contabilidad y reconstrucción

Policy risk-v1 intacta: capital virtual 50000 USDT, BTCUSDT Spot long-only, sin
apalancamiento/cortos, riesgo 1%, SL 4%, TP 8%, exposición máxima 50%, pérdida
diaria 2%, slippage adverso 0.05%, comisión OFFICIAL 0%, SENSITIVITY 0.05%.
Pruebas existentes ejecutadas comprueban ambos escenarios, costos y redondeos;
las exportaciones nuevas siguientes son OFFICIAL.

| Escenario sintético | Ejecuciones | Posiciones cerradas | Efectivo final USDT | BTC final |
| --- | ---: | ---: | ---: | ---: |
| HOLD | 0 | 0 | 50000 | 0 |
| BUY | 1 | 0 | 37648.2272 | 0.20576 |
| SELL en día siguiente | 2 | 1 | 49987.6544 | 0 |
| Rechazo por mínimo | 0 | 0 | 50000 | 0 |
| Stop loss | 2 | 1 | 49370.68304 | 0 |
| Take profit | 2 | 1 | 51015.94 | 0 |

No son resultados de rentabilidad auténtica. La compra ejecuta 0.20576 BTC a
60030, stop previo 57628.8 y target previo 64832.4. Su patrimonio observado es
49993.8272 a ticker 60000. El riesgo estimado previo 499.999762944 no excede
500; cantidad redondeada antes de abrir. SL ejecuta al ticker 57000 con precio
adverso 56971.5; TP al ticker 65000 con precio adverso 64967.5. No se obliga
a ejecutar exactamente al nivel protector ni se garantiza pérdida máxima.

`scenario-*.json` conserva predicciones/contextos/herramientas/propuestas,
evaluación/plan, recibos, órdenes cuando existen, ejecuciones o NO_ORDER,
posiciones, snapshots y eventos. HOLD tiene recibo sin lado/cantidad/orden;
no se cuenta como ejecución. SL/TP son recibos protectores, no ciclos LLM nuevos.
La venta voluntaria y el rechazo conservan sus planes/resultados y procedencia
sintética específica. En rechazo, plan o autorización puede ser legítimamente
ausente; no se inventan registros financieros para completarlos.

El [resumen contable](evidence/validation-018a/summary.json) recalcula con Decimal
100 dígitos, independientemente de `reconcile`: capital menos débitos más créditos
iguala cash; entradas menos salidas igualan BTC; cada snapshot cumple
cash + BTC × precio = equity; no hay saldos negativos. Comprueba SL/TP previos y
protección idéntica al plan autorizado de apertura. El broker también reconcilia.
La recuperación conserva posición/protecciones y NO_ORDER; no reinicializa capital
ni vuelve a ejecutar un ciclo confirmado. Restricciones y reservas se comprueban
con workers y bases temporales persistentes, incluyendo salida abrupta.

PAUSED/STOPPED y bloqueos diarios/exposición mantienen los permisos aprobados,
también para salidas. No se agregó una excepción protectora; mantener una posición
bloqueada puede conservar exposición y no garantiza el límite nominal de pérdida.

Comparación Paper/Replay: comparten política y funciones puras de planificación
y movimientos, pero no todo el broker. Live Paper observa ticker recibido con
frescura/tiempos medidos; replay decide con datos causales y apertura/OHLC bajo
convenciones versionadas, SL primero cuando ambos extremos son compatibles sin
orden intradiario conocido. Live no reconstruye una trayectoria intradiaria a
partir de OHLC ni ejecuta retrospectivamente al nivel. Valoración es distinta de
liquidación hipotética; esta última no es una venta. Replay dispone de históricos
completos; Live puede esperar referencia o bloquear por disponibilidad. Sus
procedencias y temporalidades no se vuelven equivalentes por compartir aritmética.

## Resultados, fallos y reutilización

Windows, Python 3.12.10 existente. Versiones exactas en static-inspection.json;
Torch CPU, perfil Qwen3/grounded-v1 y cinco originales conservados. Ningún fit,
entrenamiento, inferencia Qwen auténtica o evaluación TE nueva.

| Bloque | Resultado y evidencia |
| --- | --- |
| Nuevas integrales LSTM/API/dashboard | 4 passed; check-new-integration.json; 23.53 s pytest |
| Regresión final de las seis pruebas nuevas | 6 passed, 24.06 s pytest; check-new-final.json, sin sobrescribir exportaciones anteriores |
| SELL/rechazo reconstruibles | Inicial 1 passed/1 failed por aserción nueva de metadata; rechazo corregido 1 passed; seis escenarios exportados |
| Regresión focalizada existente | 1275 passed, 5 failed, 613 deselected; 335.54 s pytest; check-focused.json y focused.xml |
| Cinco subprocesos desde backend | 5 passed; 16.23 s pytest; check-subprocess-recheck.json y subprocess-recheck.xml |
| Total existente distinto resuelto | 1280 casos satisfactorios finales; cinco repetidos no se suman otra vez |
| Frontend | 47 passed; typecheck/lint/build exit 0 |
| Navegador principal | Host exit 0, 20 checks/11 capturas; dos intentos sandbox con CDP_TIMEOUT preservados |
| CP-09 fases adicionales | Registros check-stop-*.json y stop-*-browser.json; cadenas separadas |
| Pip | No broken requirements found; exit 0 |
| Ruff/formato final, enlaces, diff | Registros finales satisfactorios y final-controls.json; fallos de estilo nuevos previos preservados; sin normalizar fuentes congeladas |

Cada check registra comando, cwd, UTC, duración de proceso, stdout/stderr y exit.
Los tiempos anteriores de pytest se distinguen de la duración del proceso.
Se reutilizan 1889 backend, 191 replay y diez F01 aprobadas de 017.C, disponibles
en `evidence/replay-017c/check-*.json`. No se repite la suite completa: no cambió
código funcional, y la regresión focalizada cubre los componentes integrados;
las 613 pruebas no seleccionadas conservan evidencia previa. No se repite replay
auténtico ni auditoría de las 486 fechas. Las nuevas pruebas son seis casos
distintos y no ciclos académicos.

Fallos preservados y clasificación:

1. **Infraestructura, baja:** cinco subprocess importaron desde raíz sin `app`/
   `tests` en su cwd esperado. Causa comprobada ModuleNotFoundError. Repetición
   exclusiva desde backend satisfactoria; ningún cambio productivo.
2. **Prueba nueva, baja:** el rechazo actualiza legítimamente valoración y fecha.
   La aserción exigía igualdad de metadata no requerida por conservación contable.
   Se conserva el fallo y se comprueban cash/BTC/entry/equity, sin relajar riesgo.
3. **Entorno, baja:** CDP conectaba pero no respondía dentro del sandbox. Fuera
   del sandbox pasa, sin desactivar seguridad ni modificar software.
4. **Harness navegador, baja:** una barrera esperaba un botón PAUSE disponible
   como señal de RUNNING, aunque el contrato permite PAUSE durante preparación.
   El ciclo podía comenzar antes del START y cancelarse legítimamente. Se conserva
   outcome inicial; la infraestructura ahora espera RUNNING/ready del servidor.
5. **Infraestructura, baja:** salida Unicode de build/tests no imprimible en la
   consola cp1252 del registrador. Los JSON se habían guardado con exit 0; se
   corrigió solo impresión del harness, no se repitieron tests por ese error.
6. **Estático, baja:** Ruff inicial de scripts nuevos requirió formato/imports y
   comprehensions. Registros iniciales conservados; verificación final separada.

No se reprodujo un defecto funcional/financiero/de seguridad nuevo del producto
en el alcance ejecutado. Esto no certifica ausencia universal de defectos. Los
avisos heredados de Starlette/httpx y Pydantic por mutaciones negativas se
conservan; no se actualizan paquetes para silenciarlos.

## Ciclos académicos: propuesta de criterios, no aprobación

El [registro de inspección](evidence/validation-018a/academic-cycle-inspection.json)
identifica el run `b3b5b980-7c9c-4500-a472-27d8cf422dc5`, vela 2026-11-30,
objetivo 2026-12-01, completado el 1 diciembre. Las evidencias originales y
recuperación entre procesos tienen hashes preservados; predicción original,
contexto/herramientas/propuesta grounded, riesgo NOT_APPLICABLE para HOLD_CASH,
recibo NO_ORDER, cartera 50000/0, reconciliación y STOPPED permiten considerarlo
**un candidato técnico válido**. No se abrió la cartera ni se repitió inferencia;
la inspección documental no sustituye una auditoría privada de SQLite ni aprobación
del profesor. Un intento previo sin ciclo no se suma como segundo ciclo.

Propuesta para revisión: fecha diaria elegible/única por cartera/estrategia,
ventana pública cerrada válida y frescura UTC; predicción auténtica original;
propuesta local válida y tres herramientas verificadas/correlacionadas; riesgo
aplicado o NOT_APPLICABLE legítimo; ejecución virtual autorizada o NO_ORDER
legítimo; cierre COMPLETED y persistencia íntegra con enlaces/recibo/cartera;
hashes/exportación y reconciliación. Fallidos, cancelados, omitidos, duplicados y
consultas repetidas de la misma fecha no se cuentan. Un rechazo requerirá revisión
de completitud y legitimidad; no se acepta automáticamente como ciclo válido.

Estado: requisito de veinte pendiente; **cero ciclos auténticos nuevos en 018.A**.
Si se acepta el candidato, faltan 19 fechas elegibles distintas. Con frecuencia
diaria y sin fallos, completar 19 fechas consecutivas adicionales exige 18 días
entre primera y última fecha nueva, además de la espera hasta la primera ventana
autorizada; no se promete una fecha final ni completar el requisito en una sesión.
No cambiar scheduler (00:05 UTC), monitor, reloj, frecuencia o estrategia para
acelerarlo. En 018.B se podrá validar operativamente solo con autorización; una
campaña de ciclos y demostración se planificará en 018.C, conservando fallos y
restricciones temporales. 018.D consolidará; no se ejecutan aquí.

## Matriz provisional de rúbrica

Texto literal y niveles del profesor en [academic-rubric.md](academic-rubric.md)
conservados. No se asignan puntos obtenidos ni calificación definitiva.

| ID / máximo | Evidencia técnica y procedencia | Limitación / pendiente |
| --- | --- | --- |
| ACAD-01 / 20 | Seguridad/API/UI integradas; 47 frontend; navegador real, controles y broker aislado; evidencia integral controlada 018.A | Operación auténtica 018.B, demostración 018.C; no auditoría pública de despliegue |
| ACAD-02 / 25 | Política congelada, SL/TP/tamaño previos, contabilidad/costos y protecciones controladas; resultados históricos auténticos 017.B.3 | No +20%; robustez y consistencia prospectiva no demostradas; sin puntaje |
| ACAD-03 / 20 | Cinco originales/paridad CPU y pipeline; evaluación histórica auténtica aprobada técnicamente en 017 | LSTM supera lineal en MAE/RMSE y retorno después de costos, no Zero Return en MAE; límites de TE/preentrenamiento preservados |
| ACAD-04 / 15 | Contexto/herramientas/guardrails grounded originales, respuestas inválidas/presupuesto, reconstrucción exportada; evidencia operativa previa de un HOLD | Ollama de esta etapa es controlado; comprobación auténtica y demostración siguen pendientes |
| ACAD-05 / 20 | Entradas/long/salidas/rechazo y protección, STOP sin liquidación; reglas comunes Paper/Replay y diferencias justificadas | Veinte ciclos no satisfechos; evidencia operativa/demostración posterior; no promesa de pérdida máxima |

Se conservan expresamente los resultados 017.B.3: no se alcanzó +20%; LSTM
superó regresión lineal en MAE, RMSE y rendimiento después de costos; no superó
Zero Return en MAE; aporte Qwen positivo solo en oficial y negativo frente a LSTM
en sensibilidad; robustez, causalidad y significancia estadística no demostradas.
Resultados históricos auténticos no se convierten en ciclos Live Paper nuevos.

## Preservación, reproducción y entrega

[Conservación posterior](evidence/validation-018a/preservation-after.json) contrasta
los 564 archivos iniciales de artefactos/datos/evidencia, HEAD, índice y backup.
[Controles finales](evidence/validation-018a/final-controls.json) comparan fuentes
aprobadas y enlaces locales/diff. El cambio funcional previo F01 y todos los
cambios de 017 presentes inicialmente se conservan; no son cambios nuevos 018.A.
La comparación de paquete usa 017.C, no solamente HEAD.

Reproducción: Python existente `.venv\Scripts\python.exe`; pruebas de subprocesos
desde `backend`; basetemp/TEMP/TMP en D:. Los comandos exactos están en check-*.json.
Los scripts de evidencia rehúsan sobrescribir registros; para repetir se requiere
otro directorio de evidencia y temporales exclusivo. `validation-018a.py baseline`
exige la identidad original anterior a actualizaciones documentales; no se debe
ejecutar como si el árbol final fuera la línea base inicial. CDP requiere Chrome
instalado y puertos 8000/5173/9224 libres; rechaza ocupar servicios existentes.

Destino externo: `D:\AI-Dev\audits\018a-20261202`, ZIP e inventario
`btc-trading-agent-review-018a.zip` y
`btc-trading-agent-review-018a.inventory.json`. El inventario externo registra
tamaños, SHA-256 por miembro y del ZIP, CRC, unicidad, rutas/enlaces y escaneo de
contenido prohibido. Su propio hash se comunica fuera del ZIP para evitar
autorreferencia. La respuesta final contiene ambos tamaños y hashes efectivamente
generados. [Diferencias frente a 017.C](evidence/validation-018a/package-differences.json).

Incluye fuentes actuales, documentos, pruebas, configuraciones permitidas, cinco
artefactos LSTM originales más manifiestos, `.env.example` y evidencias nuevas.
Excluye `.git`, entornos, cachés, node_modules/dist, secretos, bases operativas o
históricas completas, datasets privados, logs completos y modelos Ollama. Los
SQLite temporales tampoco se incluyen: se entregan tablas sintéticas exportadas
y código para reconstruirlas.

No duplica los 742 miembros históricos: para auditar esa fuente se necesita el
ZIP/inventario 017.C externo con los hashes completos anteriores. Para reproducir
la auditoría histórica original, también se requiere el ZIP de resultados
017.B.2 y fuentes externas referenciadas en [017.C](replay-017c-review.md), con
sus hashes originales; no son necesarios para estas pruebas controladas 018.A.
Ollama auténtico y sus pesos no son necesarios para repetir 018.A.

Cambios nuevos: seis pruebas en `test_validation_018a.py`; scripts de baseline,
inspección, resumen, navegador y servidor STOP/empaquetado; esta revisión, matriz
y evidencia nueva; entradas documentales de estado/trazabilidad/aprobación.
El inventario y diferencias enumeran los nombres exactos añadidos/modificados.

Condiciones para recomendar 018.B: auditoría independiente de este paquete y
autorización expresa posterior, recursos y disco adecuados, aislamiento del
gateway, modelos originales/CPU y servicios operativos verificados; revisión de
los límites de procedencia y plan de ciclos. No iniciar automáticamente una
campaña ni avanzar por la existencia de pruebas satisfactorias. No hubo órdenes
reales, MEXC auténtico, Ollama/Qwen auténticos nuevos, entrenamiento/TE, cambio
financiero, instalación, Git de escritura, limpieza personal o cambio global.

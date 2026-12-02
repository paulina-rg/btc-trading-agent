# Decisiones

## Consolidación final 018.C/D y 019 — pendiente de auditoría externa

La responsable comunica aprobación independiente de 018.A y 018.B en el prompt
final y autoriza consolidar 018.C/D y 019. Documentación, guion y entrega final
preparados sin cambios funcionales, nuevas pruebas, inferencias, servicios ni
Git de escritura. La demostración de diez minutos ante el profesor y publicación
por la responsable permanecen pendientes; CI configurado, pendiente ejecución
remota. No se asigna nota ni aprobación propia. Resolución académica: históricos
auténticos más demostración Live Paper para veinte ciclos, sin nuevos veinte
prospectivos. F01 cerrado y 017.C-R01 resuelto; límites preservados.
[Índice único](final-delivery.md), [matriz final](final-compliance.md) y
[nota nueva de preservación 018.B](final-consolidation-note.md).
Las entradas siguientes conservan antecedentes históricos y sus estados de etapa.

## Resolución académica comunicada — 2 diciembre 2026

La responsable confirma que el profesor autorizó acreditar el requisito de
veinte ciclos válidos mediante evaluación histórica auténtica complementada con
demostración operativa Live Paper. Se registra esta confirmación comunicada,
sin atribuir cita textual ni documento de aprobación inexistente. No se requieren
veinte ciclos prospectivos adicionales; las evidencias mantienen su procedencia.
No concede nota definitiva ni aprobación independiente de 018.B. Se reutilizan
las verificaciones concluidas, sin nuevas pruebas o mejoras opcionales.
018.C/D se consolidarán posteriormente bajo autorización; no se inicia 019.
[Aplicación y límites](validation-018b-review.md#contador-académico-y-entrega).

## 018.B — aprobación externa de 018.A y ciclo Live Paper acotado

La responsable comunica aprobación independiente de 018.A en Prompt 018.B;
no se repiten las suites aprobadas. Autoriza m?ximo un ciclo diario nuevo y sus
controles, backup SQLite consistente privado y un paquete incremental. Se reutiliza
el harness 015.B.1, adaptando verificación 018.A, fecha elegible exacta, eliminación
de recuperación repetida y tres vistas reales posteriores a STOP. Error inicial
de selección del ciclo antiguo y preflight sin conectividad quedan preservados;
no se cuentan como ciclos nuevos ni justifican cambios funcionales.
018.B ejecutada, pendiente de auditoría independiente; modelos/política intactos,
sin aprobación académica o avance a 018.C. [Informe](validation-018b-review.md).

## 018.A — aprobación externa de ADR-021 y validación controlada

Prompt 018.A comunica aprobación técnica independiente de 017.C y cierre técnico
de 017. ADR-021 queda aprobada en su alcance de corrección mínima F01,
preservación y auditoría histórica; las verificaciones de ChatGPT comunicadas no
se atribuyen a nuevas ejecuciones Codex. El texto previo se conserva como historia.

Decisión de validación autorizada: reutilizar fixtures, fronteras aisladas,
transportes y relojes existentes; infraestructura nueva solo de pruebas/evidencia,
sin cambios funcionales, parámetros, dependencias, TE o Git de escritura.
018.A ejecutada, pendiente de auditoría independiente; criterios de ciclo válido
son propuesta documental y no aceptación académica. 018.B/C/D y 019 requieren
autorización posterior. [Informe y límites](validation-018a-review.md).

## ADR-021 — Consolidación 017.C y separación del código histórico

**Estado: implementada en 017.C; pendiente de auditoría independiente y autorización
posterior de la responsable.** Contexto: F01 fija erróneamente procedencia sintética
en comparaciones auténticas; `metrics.py` está protegido por la identidad histórica.
Decisión autorizada: devolver `left["provenance"]`, manteniendo validaciones y
aritmética. Conservar copia íntegra del código 017.B.2 y manifiesto original,
auditable con sus 280 hashes y dependencias originales; no cambiar los validadores.
Los derivados de ChatGPT se incorporan por bytes en `docs/evidence/replay-017b.3/`.

Justificación: corregir la etiqueta sin reescribir resultados, autorizaciones o
la implementación ejecutada. Consecuencias: código nuevo incompatible con la
identidad antigua de forma deliberada; auditoría histórica desde copia aislada,
sin Start/Resume/inferencias. ZIP final incluye `audit/historical-source/` completo.
017.C-R01 autoriza exclusivamente el PDF interno de hash `146f0992…b95ba3f5`;
PDF externo `a2c871f8…804b7fc` intacto. No es una excepción general de integridad.
[Informe, hashes completos y verificación](replay-017c-review.md). 018 pendiente.


## Actualización 017.B.1.1 de la preparación ADR-020

La responsable autoriza corregir dos hallazgos, sin activar TE: pausa cooperativa
por solicitud ligada al manifiesto, confirmada por el único escritor tras un
checkpoint seguro; y admisión de nueva carga con tres muestras frescas de RAM
cuando desaparece el residente verificado, más revalidación inmediata y deadline.
La recuperación manual exige prueba completa del transporte de que no se envió
ningún chat; se conservan errores e intentos. No hay reintentos automáticos ni
reenvío tras respuesta inválida o envío incierto. La preparación académica previa
fue considerada adecuada externamente; no se extiende esa conclusión a una
aprobación de TE o de todas las convenciones. Nueva identidad sin sobrescribir
la anterior y sin volver a ajustar los coeficientes Windows.
[Alcance, pruebas y limitaciones](replay-017b.1.1-review.md).

## ADR-020 — preparación auténtica y autorización exacta (017.B.1)

**Estado: implementación de preparación autorizada; revisión externa y ejecución
auténtica pendientes.** Contexto: reutilizar ADR-019 sin evaluar TE durante el
desarrollo. Decisión de infraestructura: conservar protocolos v1/v1.1, schema 2
con tablas aditivas aisladas, predictor congelado y grounded original; persistir
regresión ajustada solo con TR e identidad completa para activación manual
posterior. El runner mantiene UUID, recibos válidos y separación de carteras.

Propuestas pendientes: observaciones del CSV original ante 31 diferencias de
volumen con el extendido; reglas Paper desde evidencia 015b; verificación de
residencia antes de cada chat sin reducir umbrales; cero reintentos automáticos y
resolución terminal documentada de incertidumbre. Ninguna queda aprobada por
estar implementada o figurar en configuración. Justificación: conservar
causalidad, recursos y recuperación sin intervención de Codex en una futura
evaluación. Consecuencias: autorización externa ligada a la identidad exacta y
preflight conocido separado antes de TE; no hay ejecución ni resultados TE en
017.B.1. [Detalles](replay-017b.1-review.md).

## 017.A.2 — aprobación externa y consolidación

La responsable aprueba ADR-019 y 017.A.1 exclusivamente para infraestructura
Historical Replay sintética mediante Prompt 017.A.2. Quedan aprobadas las
correcciones financieras, persistencia compacta, recuperación, trazabilidad y
cobertura parcial. ZIP aprobado: 694 archivos, SHA-256
`2964a29dc435b9350cd950200f0a251c7e752d4454d75f7f162dcaae1ddff9c8`.
Las entradas de revisión anteriores son antecedentes; 017.B sigue pendiente de
autorización. [Consolidación y límites](replay-017a.2-review.md).

## 017.A.1 - correcciones para revision externa

ADR-019 permanece pendiente de aprobacion externa. Prompt 017.A.1 autoriza aclaraciones v1.1 de gaps bloqueados y observaciones posteriores a fills, con rechazo previo de BUY por costos. Se conserva v1 y su fingerprint; revision separada, esquema experimental 2 y fixtures exclusivamente sinteticas. No se aprueban resultados academicos ni se inicia 017.B. [Convenciones](experimental-protocol-v1.1.md).

## ADR-019 - Protocolo y frontera Historical Replay (017.A)

**Estado: aprobada externamente por la responsable en Prompt 017.A.2, exclusivamente para infraestructura Historical Replay sintética y correcciones 017.A.1.** No autoriza 017.B ni TE.

Contexto: comparar estrategias posteriormente requiere causalidad, identidad,
contabilidad reproducible y recuperacion, sin usar TE durante la implementacion.
Decision implementada para revision: protocolo fijado por hash, composicion
exclusivamente sintetica, proveedor por fases con checkpoint verificable,
carteras por estrategia/escenario, ledger experimental y lease independientes.
Se comparten reglas de referencia, sizing y contabilidad congelados; se preservan
las fronteras operativas. TR conserva segmentos originales y excluye ventanas
que atraviesan transiciones de 8/48 horas. La responsable autorizo observar
apertura/nivel protector antes del fill y cierre posterior, sin bloqueo retroactivo.

Justificacion: evitar futuro, ordenes duplicadas, mezcla de capitales y
conversion de diagnosticos o benchmarks pasivos en permisos Live Paper.
Consecuencias: esquema experimental propio, sin migraciones operativas;
ReplayIdentity.LINEAR_REFERENCE aislada; enum operativo y esquema anteriores intactos. La configuracion no activa TE. Nuevas
composiciones autenticas, reglas historicas de mercado y reproduccion del pipeline
original requieren autorizacion y verificacion antes de 017.B. Sin nuevas
inferencias Qwen3, ajustes de parametros, resultados historicos o aprobacion
academica. [Protocolo](experimental-protocol-v1.md) - [Diseno](replay.md) -
[Informe y evidencia](replay-017a-review.md).

## ADR-018 — Dashboard autenticado y proyección persistida pasiva (016)

**Estado: aprobada externamente por la responsable en Prompt 016.2.**
Alcance: dashboard financiero autenticado exclusivamente Live Paper virtual, incluidas
las correcciones de causalidad/uncertidumbre de 016.1. ZIP aprobado de 606 entradas, SHA-256
`8d191d68139654321cbff455ff3591961449cf596a84d34639f347ed68269085`.
Revisión independiente comunicada: 60 pruebas distintas, sin repetir íntegros full/build/
CDP ni inspeccionar base privada. Sin cambios de código/pruebas/políticas en 016.2.
La garantía de generaciones cubre trabajo admitido; no acredita ordenamiento distribuido
global de solicitudes aún no admitidas. 016 completada con el único commit local autorizado;
017 siguiente etapa sin autorización, 018/019 pendientes. ADR-017 y anteriores conservados.
[Consolidación, resultados y límites](dashboard-016.2-review.md).

Antecedente 016/016.1 (se conserva su contexto histórico):
Actualización 016.1 para revisión: el diseño visual de 016 fue considerado satisfactorio
por revisión independiente comunicada. La corrección administrativa distingue última
observación e incertidumbre posterior; una generación mayor no la elimina por sí sola.
STOP global y local usan una autoridad por sesión, disponible ante fallo financiero o
control incierto, salvo STOP pendiente. Lecturas causales y STOP confirmado permiten
reconciliar conforme a garantías existentes, sin modificar backend. Las lecturas no
prueban que una preparación remota ya terminó. [Informe 016.1](dashboard-016.1-review.md).
En la entrega 016.1 ADR-018 permanecía pendiente; esa condición quedó superada por la aprobación expresa de 016.2.

Contexto: Prompt 016 autoriza una interfaz financiera definitiva sobre Live Paper
aprobado, conservando la cartera y todas las políticas/artefactos congelados.
Decisión aprobada: React modular con sesión compartida, navegación interna,
SVG nativo, decodificación de API desde unknown, polling cancelable 5 s/2 s y
controles correlacionados por sesión, solicitud, intención y generación. El backend agrega GET
/dashboard, /dashboard/decisions/{id} y /dashboard/history/{resource}, de lectura consistente y sin renovar
actividad de sesión. Las rutas anteriores y su semántica se conservan.

Justificación: recuperar evidencia tras reiniciar, evitar asociación por simple
recencia entre predicción/decisión y permitir expiración de una sesión inactiva
pese al polling. Una FK ausente solo admite referencia exacta del contexto
persistido del mismo run/cartera y comparación completa; se expone su procedencia.
Consecuencias: lecturas breves sin dependencias externas o mutación, históricos
paginados cronológicamente, datos faltantes explícitos, sin autorización financiera
en React. Las pruebas/capturas controladas no son operación real ni evaluación.
No instala paquetes, modifica política/modelos, repite el ciclo real, inicia 017,
aprueba evaluación o declara completado el proyecto. [Diseño](dashboard.md),
[informe y límites](dashboard-016-review.md). Antecedentes siguientes conservados.


## Consolidación 015.B.3 — ADR-017 aprobada externamente

ADR-017 aprobada externamente por autorización expresa de Prompt 015.B.3 tras revisión satisfactoria de 015.B.2. Incluye las cinco correcciones acumuladas y la integración operativa exclusivamente Paper con datos públicos e inferencias auténticas. No modifica ADR-014/015/016, sus alcances, políticas, perfiles o indicadores diagnósticos históricos. No autoriza dinero real, evaluación TE, dashboard o nuevos ciclos en esta consolidación.

[Informe de consolidación](agent-015b.3-review.md). Las secciones siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


## Continuación 015.B.2

ADR-017 sigue pendiente de revisión externa. Prompt 015.B.2 conserva intacta agent-clock-v1 y sustituye comparación de duraciones con extremos distintos por captura emparejada con procedencia. Autoriza preparación administrativa ordinaria a través de START, con generación y cancelación; no autoriza otro ciclo real ni nuevos permisos financieros. La aceptación funcional del ciclo de 015.B.1 se conserva sin aprobar toda 015.

[Informe y evidencia](agent-015b.2-review.md). Las secciones siguientes conservan los antecedentes.


## Continuación 015.B.1

La responsable autoriza explícitamente ±1 segundo, resolución pública de 1 ms
y tres muestras iniciales en una política complementaria a las congeladas.
Sustituye el criterio temporal de 015.B. Se añade correlación por solicitud y
preparación UTC compartida con espera hasta 00:05. **ADR-017 sigue pendiente de
revisión externa; no se aprueba automáticamente.**

[Informe y evidencia vigente](agent-015b.1-review.md).


## ADR-017 — frontera Live Paper con evidencia verificada (015.B)

**Estado: aprobada externamente por la responsable en Prompt 015.B.3, solo Live Paper.**
Contexto: autorización expresa de Prompt 015.B para datos públicos MEXC,
ensemble original y Qwen3 congelado, exclusivamente con dinero virtual.
Decisión: composición interna separada, configuración versionada independiente,
base fija con identidad y lease, admisión serializada por solicitud lógica,
evidencia observada persistida y autorización transaccional propia. Se comparten
las matemáticas, contabilidad y mecanismos de control aprobados; las vías
controladas y campos diagnósticos conservan sus defaults.

Justificación: evitar que una etiqueta, hash, body HTTP o propuesta del LLM
adquiera autoridad financiera. La comprobación temporal exige coherencia con el
intervalo de adquisición y resolución milisegundo de la hora pública; si no puede
establecerse, bloquea sin inventar tolerancia adicional. Consecuencias: rechazo
conservador de reglas/filtros no verificables, exigencia de recursos y dependencias
reales antes de iniciar, ausencia de fallback y STOPPED tras recuperación. Las
pruebas offline y comprobaciones reales se acreditan separadamente. No modifica
políticas, modelo, estrategia, archivos LLM congelados o migraciones históricas.
[Diseño](agent-live-paper.md) — [Resultados y limitaciones](agent-015b-review.md).

Durante 015.B se documentó la compatibilidad del filtro PERCENT_PRICE_BY_SIDE
con el slippage congelado y se añadieron regresiones; no es un cambio de estrategia
ni de parámetros. El preflight real posterior quedó bloqueado por coherencia
temporal. No se autorizó una tolerancia adicional ni se modificó el reloj.
La implementación queda validada offline, con activación pendiente y ADR-017
sin aprobación externa automática.

## ADR-016 — Orquestación y recuperación controladas (015.A)

Estado: **aprobada por la responsable tras revisión independiente satisfactoria de
015.A.1, exclusivamente para integración autónoma controlada (Prompt 015.A.2)**.
No autoriza 015.B, dependencias reales, Paper con precios actuales, inferencia
operativa Qwen3, base operativa, evaluación histórica u operaciones reales.

Decisión aprobada en ese alcance: separar política operativa de risk-v1; coordinar
los servicios mediante puertos internos sintéticos, una reserva persistente por
vela/cartera y generaciones de control comprobadas dentro del commit del broker.
Añadir una frontera persistente de prueba con procedencia verificable y lease de
proceso, sin adoptar rutas arbitrarias. Scheduler/monitor usan biblioteca estándar;
API conserva sesión/CSRF/Origin y gateway independiente sin autoridad financiera.

Se añaden tres tablas y la migración b015a0000001; las anteriores permanecen
intactas. Broker, riesgo, forecasting, prompts, generador grounded y frontend no
se modifican. Las rutas nuevas exigen ampliar SensitiveBoundary, create_app y OpenAPI;
una prueba histórica cambia únicamente 404 por 503 para el nuevo gateway registrado.

La reconstrucción diaria exige recibos y cierre previo persistido; si falta orden
verificable a medianoche se bloquea. Se conserva la prohibición de ventas durante
bloqueos, incluso protectoras. La frontera de aplicación no resiste código local
privilegiado. Ningún UUID/hash/flag aprueba ejecución real.

Se consolidan las correcciones 015.A.1: handler común ciclo/monitor para 418/429,
cooldowns persistentes compuestos por máximo UTC, comparación de generación y
pausa automática atómicas, intentos antiguos cancelados sin dañar generaciones
nuevas e historial FinancialExecution desde BrokerReceipt. Incluye señales y
protecciones sin duplicar PaperOrder ni inventar ciclos. Rechazo financiero
ordinario no causa pausa; una restricción aplicable del proveedor se conserva.

La aprobación incluye scheduler diario, monitor, cancelación lógica, recuperación
entre procesos propios, riesgo/broker, API autenticada, gateway controlado y
reconstrucción de evidencia sintética. Los indicadores diagnósticos anteriores y
los tres flags de activación real false permanecen intactos.

Revisión externa comunicada: Python 3.13.5, 165 pruebas de integración y 165 con -O,
323 de riesgo/broker, 488 distintas aprobadas. Regresión general externa iniciada
pero incompleta: no se considera aprobada. Las tres suites de 1514 anteriores son
de Codex Windows. [Consolidación y verificaciones nuevas](agent-015a.2-review.md).

Una comprobación previa a adquirir datos no garantiza exclusión global de llamadas
simultáneas. 015.B deberá implementar y verificar cliente, restricciones y frontera
de concurrencia compartidos para adquisiciones reales del ciclo y monitor.
015.A consolidada; 015.B siguiente etapa sin autorización. No se completa toda 015.

[Diseño y limitaciones](agent-orchestration.md) — [Informe](agent-015a-review.md).


## ADR-015 — Paper Broker v1 controlado (014/014.1, consolidado en 014.2)

**Estado: aprobado por la responsable tras revisión independiente satisfactoria de
014.1, exclusivamente para simulación financiera controlada en carteras y bases aisladas.**
Contexto: ejecución financiera simulada requiere más garantías que un plan
risk diagnóstico. Decisión: frontera interna de bases SQLite temporales nuevas;
revalidación bajo BEGIN IMMEDIATE; Decimal exacto; recibo canónico idempotente,
posición/protección persistente y estado diario recuperable. Las señales conservan
paper_orders y finalize_in_session; las protecciones no fabrican AgentRun o LLM.
Justificación: atomicidad, trazabilidad y exclusión persistente sin servicios nuevos.
Consecuencias aprobadas: seis tablas broker_accounts/daily/receipts/positions/clocks/
signal_phases; cadena e958db89272a → b01400000001 → b01410000001, sin cambiar bytes.
Se consolidan referencia estricta desde posición persistida, discrepancia legítima
del LLM, fases causales para igualdad de timestamps, NO_ORDER sin movimiento,
protecciones puntuales live y OHLC solo replay con cursor antirretrospectivo,
política/escenario fijos, bloqueo diario, recuperación aislada y reconciliación
sin doble contabilización. Código/pruebas de 014.1 y evidencia histórica intactos.

La revisión externa comunicó 365 archivos/CRC/SHA correctos, 323 pruebas combinadas
(148 broker + 175 riesgo) en 18.26 s y 323 con -O en 17.85 s; regresión general
externa incompleta. Las tres suites completas de 1349 anteriores son de Codex
Windows y no se atribuyen a esa revisión. Nuevas verificaciones en 014.2 separadas.

No es autorización operativa ni protección frente a Python/SQL privilegiado.
diagnostic_only=true, operational_authorization=false y authorized=false en
detecciones se conservan. No se ejecuta sobre mercado real, aunque sea Paper.
Recuperación tras reiniciar proceso (015), causalidad para protección en el mismo
día de apertura t+1 (017), frescura/reglas MEXC, referencia diaria, PAUSED,
excepciones de salida bloqueada y prioridad definitiva siguen pendientes.
Sin ciclo, scheduler, monitor, endpoints o dashboard. 014 consolidado; 015 pendiente
de autorización. Excepción de espacio expresamente extendida a 014.2 y su commit
local, sin cambiar ADR-006. [Diseño](paper-broker.md) y [consolidación](paper-014.2-review.md).


## ADR-014 — Política risk-v1 y motor determinista (Prompt 013)

**Estado: aprobado para arquitectura matemática, planificación y diagnóstico
(Prompt 013.2), tras revisión externa satisfactoria de 013.1 comunicada por la
responsable. Parámetros aprobados expresamente en Prompt 013.** La rúbrica exige tamaño, SL/TP
previos, costos y límites justificados. Se implementa motor puro e independiente,
configuración inmutable versionada, Decimal local, dos escenarios, estados diarios
explícitos y separación entre propuesta, detección protectora, elegibilidad y plan.
[Valores, fórmulas, contratos y justificación](risk-engine.md).

El presupuesto incorpora compra, venta al stop, comisión y slippage. Se redondea
solo cantidad hacia abajo y se revalida exposición tras costos. Metadatos MEXC
no prueban incremento: se bloquea sin inventarlo. No se elige señal ni se cambia
la referencia LSTM+SMA20. Aprobación matemática y diagnóstica no autoriza operar
ni aprueba el diseño de integración operativa. Esta decisión sustituye únicamente
los parámetros financieros correspondientes de ADR-004/005; reintentos y otras
convenciones pendientes no se aprueban por asociación.

La revisión confirma las cuatro correcciones 013.1 y los 15 campos financieros
exactos de cada escenario. Se aprueban además separación de relojes, valoración
previa a pérdida diaria y separación detección/evidencia/elegibilidad/autorización.
Se conservan diagnostic_only=true, operational_authorization=false y authorized=false
para detecciones. APPROVED diagnóstico no basta para ejecutar ni modificar cartera.
Limitación puntual comunicada: adquisición un segundo anterior al plan puede
seguir elegible en diagnóstico; debe resolverse con apertura efectiva y procedencia
de observaciones antes de protección operativa, sin modificar funcionalidad aquí.
[Informe, procedencia y límites completos](risk-013.2-review.md).

Consecuencias: no hay broker, endpoints, scheduler, migraciones o cambios de cartera.
STOPPED/PAUSED/bloqueo diario impiden órdenes incluso protectoras, con intención
visible. Excepciones y prioridad definitiva pendientes; bloquear salidas puede
mantener exposición. Pendientes frescura del ticker, precio ejecutable de gaps,
persistencia/recuperación de planes y bloqueos, monitor, reconciliación y revalidación
transaccional (014/015), valoración final y rentabilidad (017). No se inicia 014.
Los ADR anteriores conservan su contexto histórico y aprobaciones delimitadas.

## ADR-013 — autenticación local y gateway privado (Prompt 012)

**Estado: aprobado en el alcance local actual (Prompt 012.2).** Contexto: un administrador,
un proceso, HTTP loopback y separación del LLM respecto de controles administrativos.
Decisión: dos secretos aleatorios independientes del entorno; cookie HttpOnly con
sesiones opacas revocables en memoria; CSRF sincronizado y Origin exacto; API key
del gateway antes de leer cuerpos; límites de memoria/solicitudes/intentos y Host
local; proxy Vite restringido a salud/auth. Sin CORS, JWT ni dependencias nuevas.
Bitácora sanitizada independiente, sin ORM/migración o sesiones financieras falsas.
Justificación: frontera pequeña y comprobable con dependencias existentes.
Consecuencias: reinicio invalida sesiones/límites, HTTP no equivale a TLS; Secure y
publicación externa requieren revisión. Diagnóstico HTTP real desactivado, sin
adaptar supervisión congelada; activación real pendiente de Prompt 015. La inyección
interna sirve a pruebas controladas, no autoriza ejecutores reales arbitrarios.
No aprueba parámetros financieros pendientes de ADR-004/005 ni calificación.
[Seguridad](security.md), [consolidación y evidencia](security-012.2-review.md).

Consolidación autorizada tras revisión externa satisfactoria de 012.1: sesiones
opacas en memoria con digest del token; 1800 s de inactividad y 28800 s absolutos,
rotación/revocación, cookie HttpOnly/SameSite Strict, CSRF, Origin/Host, rate limiting,
errores sanitizados y gateway X-API-Key independiente de permisos administrativos.
OpenAPI explícito, proxy Vite restringido, login/logout React y revalidación al
recuperar foco, sin secretos en frontend/bundle. Ejecución local, un administrador
y proceso; reinicio invalida sesiones. HTTP loopback no está preparado para
exposición pública ni protege frente a todo proceso malicioso con privilegios
locales. Inferencia HTTP real y autorización financiera siguen deshabilitadas/
pendientes; esta aprobación no autoriza operación del LLM ni parámetros financieros.
9/9 pruebas manuales comunicadas por la responsable, con revisión externa de
capturas y confirmaciones. Concurrencia interactiva avanzada/red lenta/Network
pendientes de 018; favicon de 016. Sin nota académica obtenida.

## ADR-012 — Ollama local y propuestas internas (Prompt 011)

### Consolidación 011.8 — aprobado en alcance arquitectónico y diagnóstico

**Aprobado por autorización externa expresa de la responsable.** Seleccionado
`qwen3:4b-instruct-2507-q4_K_M`, digest
`0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`,
solo con arquitectura 011.7-grounded-{prompt,schema,reasons,assessment}-v1.
Familia qwen3, Q4_K_M, Apache-2.0, Ollama 0.40.19, CPU local, contexto 2048,
predicción 512, temperatura/GPU 0, una propuesta/modelo, 180 s, entrada 4.75 GiB,
suelo 1.5 GiB y C: 4 GiB. No se aprueba generación libre v4/v5 ni uso operativo.

La aprobación actual se registra aquí, sin cambiar perfil experimental, hashes,
external_approval=false, operational_use_authorized=false, selection_date=null
o evidencias históricas. La configuración operativa futura requiere autorización
expresa, riesgo y ciclo seguro. La referencia visible/espacio finito pueden sesgar;
15/15 coincidencias no demuestran valor incremental o generalización universal.

Se autoriza protección exacta de bytes LLM mediante rutas limitadas en
.gitattributes y certificación desde índice antes de un único commit local.
La nueva rúbrica principal se incorpora literalmente, sin calificación asignada;
requisitos financieros/SL/TP/costos y escenarios siguen pendientes, sin números
aprobados. [Informe 011.8](llm-011.8-review.md) y [rúbrica](academic-rubric.md).
Los estados pendientes de los apartados siguientes son antecedentes conservados.

### Prompt 011.7 - justificación construida y seleccionada

Compatibilidad, diez conocidos y cuatro E-H satisfactorios bajo opciones finitas.
Todas las selecciones reales coinciden con referencia; no se acredita uso real de
alternativas discrepantes ni calidad financiera. Cumple para proponerse a revisión
externa restringida; operational_use_authorized=false, external_approval=false.

Autorizada una arquitectura nueva de opciones fundamentadas, no otro intento de
texto financiero libre. Python construye dos justificaciones verificables, una por
acción compatible; Qwen3 selecciona acción y texto. Referencia descriptiva, sin
prioridad, cuota, acción preseleccionada, fallback, reparación o ejecución.
Schema conserva cuatro campos, reason enum y máximo 450; asociación se comprueba
independientemente, sin suponer soporte condicional de Ollama. Texto de backend,
no redacción independiente ni evidencia de pensamiento privado de Qwen3.
Versiones grounded-v1 separadas; modelos, límites y perfiles históricos conservados.
Opciones para conocidos/E-H revisadas y fijadas antes de inferencia. Espacio finito
y orden alfabético pueden sesgar; selección válida no garantiza calidad financiera.
ADR-012 y cualquier aprobación externa siguen pendientes. [Informe](llm-011.7-review.md).

### Prompt 011.6 - aceptación revisada; sin aprobación del ADR

Decisión expresa posterior a observar compatibilidad: dos o tres oraciónes,
redundancia menor, nombres internos y preferencia 200-350 son estilo; semántica,
coherencia, incertidumbre, no invenciones y completitud siguen siendo obligatorias.
Se conserva rechazo original 011.5, con nueva revisión de sus mismos bytes y
rúbrica 011.6-qualitative-v2 fijada antes de conocidos/E-H. Ruta versionada exige
hashes, criterios completos, contexto, memoria, identidad y casos exactos;
compatibilidad no autoriza directamente E-H. Sin cambios de v5 ni de recursos.
Diez conocidos técnicos válidos; cuatro fallos obligatorios impiden E-H y proponer
el candidato. ADR-012 y selección definitiva pendientes de revisión externa.
[Informe](llm-011.6-review.md).

### Actualización 011.5 - experimento v5 separado, sin aprobación

La responsable autoriza desambiguar solo la fase final: posición actual,
exposición deseada y acción de referencia derivadas de herramientas reales.
ZERO_BTC con BTC implica SELL si se sigue la referencia, nunca inactividad universal.
La propuesta LLM sigue siendo libre dentro de dos acciónes compatibles, sin orden,
cantidad, ejecución o autorización de riesgo. Umbral/fórmulas sin cambios.
Prompt 011-prompt-v5 y schema 011.5-contextual-schema-v1 separados; reason<=450
solo en v5, con validación independiente. Contrato público 1000 y v4 preservados.
Rúbrica ampliada fijada antes de inferencia: conservados nueve criterios y
precisadas semántica, probabilidades/seguridad no inventadas, concisión y oraciones.
Compatibilidad falla calidad por cuatro oraciones y repetición; conocidos/E-H no
proceden. No se modifica v5 tras observar, ni se crea v6. Selección y ADR-012
pendientes de revisión externa. [Informe 011.5](llm-011.5-review.md).

### Actualización 011.4 - contexto reducido; revisión externa pendiente

Compatibilidad real completada; diez conocidos válidos técnicamente, dos fallos
cualitativos (B/C: CASH interpretado como inactividad estando LONG). E-H no procede.
Sin aborto por RAM; calidad incompleta impide seleccionar el candidato.

Autorizado solo para el perfil diagnóstico nuevo Qwen3-2048: num_ctx=2048,
entrada 4.75 GiB, tres medidas y revalidación antes de carga. Los originales
4096, sus límites y el comportamiento 3B se conservan; suelo 1.5 GiB intacto.
Misma identidad instalada, v4, herramientas, schema, casos y rúbrica; ningún
cambio de pesos, descargas o dependencias. Comparación experimental cambia
contexto y modelo respecto al 3B, no aisla el efecto del modelo.
Puertas separadas de técnica, calidad, memoria y suficiencia de contexto;
las revisiónes se vinculan al SHA de la evidencia original sin reescribirla.
[Informe 011.4](llm-011.4-review.md). Ninguna aprobación del ADR o selección
operativa implícita; permanecen pendientes de revisión externa.

### Actualización 011.3 - adaptación autorizada; pendiente de revisión externa

Descarga e identidad verificadas. Un intento de compatibilidad bloqueado por RAM
antes de arrancar el servidor; sin inferencia ni evaluación cualitativa del modelo.
No hay candidato seleccionado ni autorización operativa.

La responsable autoriza 5.25 GiB de RAM física disponible como margen preventivo
previo a descarga/carga (5,637,144,576 bytes; 5,505,024 KiB), sustituyendo 6 GiB
exclusivamente para el diagnóstico actual. No es un requisito oficial de Ollama.
Se conserva aborto bajo 1.5 GiB, C: 4 GiB, margen D:, CPU y un modelo/propuesta.
No se autoriza otra reducción. Las etapas posteriores requieren resultado técnico,
cualitativo y de memoria satisfactorio; ninguna revisión externa se aprueba sola.
[Informe 011.3](llm-011.3-review.md). ADR-012 y selección definitiva pendientes.

### Actualización 011.2 — preparación offline; evaluación bloqueada

Responsable autoriza exclusivamente Qwen3 4B Instruct-2507 Q4_K_M, manteniendo v4,
esquema, herramientas, hechos, rúbrica, contextos y límites. Perfil separado, sin
sustituir 3B ni aprobar operación. Tag vinculado a familia, digest fijado explícito,
Q4_K_M, completion/tools y Ollama 0.40.19. Perfil incompleto falla cerrado.
Precondición >=6 GiB RAM física en varias muestras; aborto si <1.5 GiB durante diagnóstico.
Mediciones insuficientes: sin descarga ni inferencia, por lo que identidad instalada,
compatibilidad, calidad y latencias del candidato quedan pendientes. No hay modelo
seleccionado ni aprobación automática del ADR. [Evidencia y alcance](llm-011.2-review.md).

### Actualización 011.1 — pendiente de revisión externa

Infraestructura 011 satisfactoria para continuar según auditoría externa comunicada.
V4 conserva fase A y usa fase final independiente basada solo en resultados obtenidos:
hechos Decimal/porcentaje estable, schema copiado con fecha/símbolo exactos y dos acciones
por estado de cartera, sin elegir según referencia. Validación contextual sin reparación,
contrato público intacto. Diez casos (seis desarrollo/regresión y cuatro nuevos fijados)
y evaluación técnica/cualitativa separadas. Candidato exclusivamente diagnóstico y
operational_use_authorized=false; ninguna aprobación operativa implícita. No nuevas
versiones de prompt ni modelos sin revisión. [Informe](llm-011.1-review.md).
Los párrafos siguientes conservan el estado y las decisiones de la entrega 011.

Resultado registrado v4: técnico 6/6 y 4/4, cualitativo interno 3/6 y 0/4, margen RAM
muy reducido. El 3B no se selecciona ni se propone aprobación con estos resultados.
Sin nuevos prompts/modelos; fallos y posibles siguientes correcciones requieren
revisión externa. Esta actualización no aprueba ADR-012 ni parámetros financieros.

**Estado: implementado, sujeto a revisión externa; sin aprobación automática.**
Contexto: incorporar propuestas de un LLM en el equipo CPU existente sin ampliar
su autoridad ni publicar un gateway desprotegido. Decisión: CLI oficial estable en D:,
servidor loopback con cloud deshabilitada; HTTPX síncrono existente, identidad fija
tag/digest/versión, contexto preparado inmutable y exactamente tres herramientas
de lectura. Dos fases: tool calling nativo obligatorio a las tres fuentes y JSON
Schema de LLMProposal, validación estricta sin reparaciones ni fallback.

Justificación: separar datos no confiables, propuestas y futura autorización de riesgo;
evitar destinos externos, secretos y efectos financieros. Consecuencias: módulo interno
sin endpoints, dependencias nuevas, acceso a SQLite/MEXC desde LLM o arranque por imports.
Presupuesto 180 s, lectura 120 s, conexión 5 s, contexto 4096, salida 512 tokens,
temperatura 0, CPU, keep_alive 5m, tres rondas/seis llamadas como límites iniciales.
Una consulta por fuente inmutable; repetir se considera bucle. El watchdog devuelve
fallo al plazo y conserva exclusión mientras termina cualquier petición pendiente;
no garantiza cancelar cómputo del servidor. Configuración y selección provisional
requieren revisión externa; ADR-004/005 siguen pendientes. Evaluación de seis casos
predefinidos sin TE, sin rentabilidad y sin exigir imitar la señal de referencia.
[Implementación](llm-integration.md) y [evidencia de entrega](llm-011-review.md).

Evaluación registrada: v1/v2 fallaron 6/6 por argumentos; v3 obtuvo 5/6 válidas,
con fallos de fecha y coherencia. No hay selección provisional ni definitiva del 3B.
No se descarga 7B por memoria disponible insuficiente tras liberar el modelo inicial.
Se conserva el diseño del servicio; mejorar fiabilidad/selección requiere revisión externa.

## ADR-011 — Ensemble LSTM congelado (Prompt 010)

**Estado vigente: aprobado y consolidado en Prompt 010.2.** Revisión externa de
010/010.1 satisfactoria confirmada por la responsable. Se mantiene 010.1 como
actualización del mismo ADR. ZIP 010.1: 111 archivos, CRC y hash correctos, 102
idénticos, seis modificados y tres nuevos respecto a 010, ninguno eliminado.
Originales/fixture, arquitectura, cargador, inferencia, servicio, dependencias y
evidencias intactos. Revisión independiente: 501 pruebas previas (14.16 s) y 12
nuevas compatibles (7.05 s), total 513, más nueve comprobaciones directas SQLite.
No ejecutó las 577 completas por diferencia de Scikit-learn; las tres ejecuciones
de 577 corresponden a Windows oficial. Diagnósticos 010.1 normal/optimizado
satisfactorios. Se consolida un único commit local autorizado, sin push ni Prompt 011.
Ollama local es la siguiente etapa, pendiente de autorización. ADR-004/005 conservan
sus parámetros financieros pendientes. [Informe](forecasting-010-review.md#consolidación-0102).

### Fortalecimiento 010.1

**Estado: actualización aprobada en Prompt 010.2.** La responsable comunicó aprobación
externa de arquitectura, originales, carga y transformaciones; no se cambian esas
partes; la integración completa se aprobó posteriormente en 010.2. Contexto: roundtrip de
una tercera inferencia no demostraba correspondencia con el pronóstico certificado;
contar velas no demostraba fidelidad integral. Decisión: referencia explícita a la
Prediction certificada de MarketSnapshot, comparación de metadatos/semillas/ensemble
con 1e-8 absoluto y relativo cero, y posterior igualdad completa del contrato recuperado.
UUID/reloj/latencia pueden variar entre inferencias, pero deben conservarse en SQLite.
Comparación integral por identidad y contratos de 21 velas, sin convertir Decimal a float.
Justificación: separar paridad histórica, correspondencia y almacenamiento fiel.
Consecuencias: cualquier discrepancia deja verified=false y salida no cero; informes
con errores numéricos, metadatos, roundtrip y velas; evidencias nuevas sin reescribir
las históricas. Diagnóstico offline, servicio y modelo intactos. Sin cambios financieros
ni Prompt 011. [Resultados y límites](forecasting-010-review.md#fortalecimiento-0101).

### Antecedente 010

**Estado: diseño aprobado en Prompt 010.2 tras revisión externa, sin cambios de implementación.**
Contexto: integración autorizada de los originales recuperados del Avance 5 con hashes
y fixture de una ventana, conservando el modelo congelado. Decisión: PyTorch CPU,
Scikit-learn 1.6.1 y wheels Windows/CPython 3.12; verificar los cinco archivos antes de
deserializar los mismos bytes; weights_only=True y Joblib de procedencia conocida,
sin fallback inseguro. Carga explícita completa por instancia, inference_mode CPU,
inversión individual antes de media y persistencia posterior en transacción breve.

Justificación: reproducir las transformaciones originales, detectar alteraciones antes
de pickle y evitar inferencia dentro de bloqueos SQLite. Consecuencias: rutas internas
fijas, dependencia exacta del entorno científico y fallo cerrado ante incompatibilidades,
semillas ausentes o resultados no finitos. Tolerancia absoluta 1e-8, relativa cero,
preestablecida en Prompt 010 y verificada sin ampliarla. Procedencia confiable no equivale
a seguridad absoluta de pickle. Solo se conoce Scikit-learn 1.6.1 como versión histórica;
PyTorch/NumPy/Joblib originales no confirmados. No completa ciclo operativo ni aprueba
ADR-004/005, TE o evaluación académica. Sin Prompt 011.
[Diseño, fuentes, evidencia y límites](forecasting-integration.md).

## ADR-010 — Integración pública de mercado (Prompt 009)

**Estado: aprobado y consolidado en Prompt 009.2.** Revisión externa satisfactoria
de 009/009.1 confirmada por la responsable: 87 archivos con CRC correcto; 77 idénticos,
nueve modificados y uno añadido frente al ZIP 009; ninguno eliminado. 501 pruebas
independientes aprobadas (20.88 s). Las versiones y ejecuciones externas se distinguen
del entorno Windows oficial en [el informe](market-009-review.md#consolidación-0092).
Contexto: adquisición
BTCUSDT Spot diaria UTC autorizada por Prompt 009, preservando contratos y persistencia
aprobados. Decisión: HTTPX síncrono con cuatro métodos GET explícitos en dominio oficial
HTTPS, TLS activo, sin redirects/proxies del entorno/credenciales. Normalización Decimal,
corte del servidor anterior a klines, validación de continuidad y última vela esperada,
21 cierres para indicadores puros y transacción corta atómica del lote validado.

Justificación: impedir destinos arbitrarios, anticipación temporal, ventanas antiguas
silenciosas y bloqueos SQLite durante E/S remota. Valores técnicos iniciales 10 s,
tres intentos totales y esperas 1/2 s consolidados para el cliente técnico; no son
la política operativa definitiva del agente. Se reintentan solo fallos transitorios
de transporte/5xx. 429 respeta Retry-After mediante bloqueo del cliente; inválido o
ausente bloquea sin plazo; 418 bloquea sin reintento. La futura pausa/retención de
restricciones entre clientes corresponde al orquestador.

Consecuencias: módulo desacoplado de FastAPI, diagnósticos voluntarios y transportes
simulados en pruebas; URL exacta y ventanas recientes, sin consultas de rango histórico.
Extensión mínima `MarketRepository.candles_through`, sin ORM/migraciones nuevos.
La comprobación real observó ocho campos y cierre exclusivo, cuatro HTTP 200 y
persistencia idempotente en base temporal. La compatibilidad de cierre inclusivo
solo tiene evidencia sintética. Reglas observadas son metadatos; incrementos y
aplicabilidad al simulador siguen pendientes. No cambia comisión académica 0%,
modelo congelado, ADR-004/005 ni parámetros financieros. No se inicia Prompt 010.
[Detalles, fuentes, limitaciones y evidencia](market-integration.md).

### Fortalecimiento 009.1 del ADR-010

**Estado: actualización aprobada del mismo ADR-010 en Prompt 009.2.** La revisión
externa posterior confirmó satisfactoriamente las correcciones y 32 regresiones nuevas,
con 501 pruebas totales y evidencias históricas intactas. Antecedente: la responsable comunicó
aceptación externa de la arquitectura del cliente y 469 pruebas independientes (12.05 s),
con insuficiencia del diagnóstico: reinsertar lo recuperado no compara con el lote
original y los indicadores no detectan todos los cambios de OHLC/volúmenes.
Decisión: Acquisition conserva closed_candles completo además de candles (21 predictivas).
El diagnóstico compara identidades y todos los campos antes y después de reinsertar
el lote original, exige cero inserciones, reconstruye el snapshot y conserva PRAGMA y
ausencia de registros operativos. Igualdad Decimal sin float, sin reparación silenciosa
ni asserts operativos. Fallos conocidos mantienen verified=false, metadatos HTTP y
salida no cero; excepciones inesperadas no se ocultan.

Justificación: detectar alteración/pérdida de cualquier campo, incluso en la primera
de 22 velas cerradas, fuera de la ventana predictiva. Consecuencias: solo tipos internos,
coordinación y diagnóstico; contratos públicos, selección, indicadores y dependencias
intactos. Evidencia histórica preservada sin garantías retroactivas. No hubo nuevas
consultas externas; pruebas exclusivamente sintéticas. Esta aprobación de infraestructura
no aprueba límites financieros, precisión/incrementos definitivos, reconciliación,
política operativa de reintentos/pausa/stop o paridad LSTM. Advertencia HTTPX y alineación
@types/node siguen pendientes. No se inicia Prompt 010.

## ADR-009 — Persistencia SQLite (Prompt 008)

**Estado: aprobado para la infraestructura de persistencia (Prompt 008.2).**
Implementación autorizada en Prompt 008; fortalecimiento 008.1 aprobado mediante revisión
externa satisfactoria confirmada por la responsable. Se consolidan diez entidades ORM,
migración inicial e958db89272a y 335 pruebas verificadas, sin cambios al código aprobado.
Decisión: SQLAlchemy 2 síncrono y Alembic, diez entidades separadas de Pydantic,
Decimal canónico TEXT, UUID textual y timestamps UTC de precisión fija. DatabaseSettings
lee SQLITE_PATH sin .env, con ruta relativa a la raíz del repositorio. Conexiones con
foreign_keys=ON, synchronous=FULL y bloqueo acotado configurable (5000 ms por defecto).
Se conserva journal DELETE en bases nuevas; WAL evaluado, sin adopción en esta etapa.

Justificación: preservar exactitud, trazabilidad y exclusión persistente sin servicios
distribuidos. BEGIN IMMEDIATE explícito resuelve las limitaciones legacy de sqlite3 en
Python 3.12 y serializa comprobaciones contextuales. Dos índices únicos parciales cubren
IN_PROGRESS/COMPLETED por vela conocida y un único activo por cartera, incluso sin fecha.
Repositorios con Session inyectada, sin commits ocultos; finalización con transacción y
savepoint, recuperación explícita de pendientes sin reejecución automática.

Consecuencias: transacciones breves, también lecturas serializadas, sin llamadas externas.
SQL directo puede eludir invariantes cruzadas que se validan en repositorios.
Igualdad exacta entre cantidad autorizada/ejecutada como mínimo técnico sin llenados
parciales; precisión y redondeo deberán validarse en el futuro simulador. No hay cálculos
financieros, control operativo pause/stop ni inicialización de capital/estado. ADR-004/005
siguen pendientes. [Esquema, garantías y límites](database-design.md).

### Fortalecimiento 008.1 del ADR-009

**Estado: actualización aprobada para la infraestructura en Prompt 008.2.**
Antecedente de 008.1: la responsable comunicó
aceptación externa de la arquitectura 008 y 263 pruebas independientes, con cinco
regresiones adicionales que motivan esta corrección. Sin cambios SQL, migraciones,
contratos públicos ni dependencias. La revisión externa posterior de 008.1 confirmó
las correcciones y 335 pruebas; la aprobación se registra exclusivamente para esta etapa.

EXECUTED requiere cartera actualizada y dirección de posición coherente; sin ejecución
se conservan efectivo, cantidad y precio de entrada, permitiendo valoración independiente.
Snapshot final se contrasta con la cartera efectiva, diferenciando instantes de valoración.
COMPLETED solo admite EXECUTED/NO_ORDER/REJECTED; FAILED y CANCELLED admiten decisión
del mismo resultado o ausencia. finish_attempt acepta un objeto de decisión opcional,
persistido con el ciclo bajo el savepoint común; decision_id sin objeto se rechaza.
Eventos comparan contexto directo y ancestros sin completar referencias ausentes.

Justificación: impedir confirmación parcial y pérdida silenciosa de evidencia manteniendo
relaciones inversas. Consecuencias: los llamantes anteriores que ejecutaban sin cartera
deben aportarla; la comprobación es estructural, no reconciliación matemática. Riesgo,
simulador, sanitización externa, pausa/stop y evaluación permanecen pendientes.

### Consolidación 008.2 del ADR-009

La revisión independiente comunicada verificó 71 archivos con CRC correcto: siete
modificados respecto al ZIP 008 y los otros 64 idénticos. Las cinco inconsistencias
detectadas quedaron corregidas. Las ejecuciones de 335 pruebas, cero fallos, usaron
Python 3.13.5, SQLAlchemy 2.0.50, Alembic 1.18.4 y Pydantic 2.13.5: evidencia externa,
distinta del entorno oficial Windows/Python 3.12.10. No justifica cambiar requirements.

Se aprueban dinero exacto TEXT, SQLAlchemy síncrono, BEGIN IMMEDIATE, índices únicos
parciales, idempotencia, atomicidad, decisiones fallidas, correlación de eventos y
recuperación de evidencia. Esto no completa RF-13/14/16 o CP-07/08: son garantías de
infraestructura, no demostraciones del agente. SQL directo puede eludir invariantes
cruzadas. Integración MEXC es la siguiente etapa y requiere nueva autorización.

Cada ADR distingue contexto, decisión, justificación, consecuencias y estado. Fuentes: instrucciones de la responsable, Prompt 003 y autorizaciones posteriores identificadas en cada decisión; no se atribuyen aprobaciones adicionales.

## ADR-001 — Arquitectura y alcance
**Estado: establecida.** Contexto: práctica final de Deep Learning para Finanzas. Decisión: monorepositorio React/TypeScript/Vite y backend modular Python 3.12/FastAPI, SQLite, PyTorch y Ollama local separado. Justificación: integración simple y auditable. Consecuencias: React solo accede al backend; no infraestructura distribuida ni DQN/DDQN obligatorio; ejecución exclusivamente Paper.

## ADR-002 — Contrato congelado
**Estado: establecida.** Contexto: avances académicos 7–11. Decisión: conservar ensemble, transformaciones y estrategia de referencia descritos en [contrato](model-contract.md). Justificación: continuidad académica y prevención de leakage. Consecuencias: no reentrenar ni ajustar sobre TE; originales y evidencia del Avance 5 pendientes de verificación.

## ADR-003 — Seguridad y responsabilidad
**Estado: establecida.** Contexto: propuestas de un LLM sobre datos externos. Decisión: inferencia local, gateway con API key privada y riesgo determinista separado. Justificación: proteger secretos y control humano. Consecuencias: LLM sin autoridad de ejecución ni modificación de configuración; controles autenticados.

## ADR-004 — Parámetros y autenticación
**Estado: propuesta.** Contexto: aún no existe implementación. Decisión propuesta: exposición 50%, pérdida diaria 2%, antigüedad 24 h desde cierre, deslizamiento 0.05% por ejecución, hasta tres reintentos, estado inicial detenido; cookie HttpOnly de administrador con CSRF cuando corresponda y clave independiente del gateway. Justificación: punto inicial para revisión. Consecuencias: requieren aprobación; no constituyen configuración operativa.

## ADR-005 — Ejecución y evaluación
**Estado: propuesta / pendiente de verificación.** Contexto: comparar estrategias sin anticipación temporal. Propuesta: replay decide al cierre de t, ejecuta en apertura de t+1 y valora al cierre de t+1. Justificación: evitar precios retrospectivos. Consecuencias: convención Live Paper, periodo independiente y reglas del par pendientes de aprobación/verificación; no elegir fechas por rentabilidad.

## ADR-006 — Umbral de almacenamiento actualizado

**Actualización vigente — Prompt 005.1 (2026-11-28): establecida por autorización expresa y permanente de la responsable.** Contexto: Prompt 005 permitió 4 GiB para inicializar el frontend; tras su revisión externa satisfactoria, la responsable generalizó ese mínimo. Decisión: fijar **4 GiB libres en C:** como umbral operativo general, sustituyendo los 5 GiB anteriores. Justificación: adaptar el margen al almacenamiento disponible con autorización explícita. Consecuencias: conservar mediciones históricas, medir antes y después de instalaciones o descargas importantes y detener nuevas instalaciones si el espacio es inferior a 4 GiB o no puede medirse fiablemente. Mantener las demás precauciones de almacenamiento. No autoriza nuevas etapas ni instalaciones en Prompt 005.1.

Antecedente histórico, conservado sin convertirlo en el umbral vigente:

**Estado: establecida por autorización expresa de la responsable en la sección 16.** Contexto: limitaciones de almacenamiento; auditoría anterior reportó 5.56 GiB libres en C:. Decisión: reducir el mínimo operativo de C: de 10 GiB a **5 GiB**. Esta autorización prevalece sobre cualquier referencia anterior a 10 GiB. Considerar Prompt 002 completado satisfactoriamente bajo el umbral actualizado. Justificación: adaptar el margen al equipo disponible. Consecuencias: mantener dependencias, modelos, cachés, temporales y archivos pesados en D: siempre que sea técnicamente posible; verificar espacio antes y después de instalaciones y descargas importantes; priorizar inferencia CPU y evitar CUDA innecesario. No eliminar archivos personales ni modificar configuraciones globales sin autorización. Algunas herramientas y procesos del sistema pueden seguir necesitando C:. Esta decisión no autoriza instalaciones durante Prompt 003, que sigue siendo exclusivamente documental. El espacio histórico no sustituye una medición nueva antes de futuras instalaciones.

## ADR-007 — Tecnologías complementarias
**Estado: propuesta.** Contexto: herramientas de soporte aún no instaladas. Propuesta: Recharts, Uvicorn, Pydantic, Pydantic Settings, HTTPX, Joblib, SQLAlchemy, Alembic, APScheduler, Pytest, Ruff, ESLint y GitHub Actions; Decimal para dinero. Justificación: validación, persistencia y pruebas. Consecuencias: validar compatibilidad posteriormente, sin fijar versiones ahora.

Actualización de alcance en Prompt 005.1: ESLint ya fue autorizado, instalado y verificado como parte de la plantilla base de Prompt 005. Las demás tecnologías de esta propuesta conservan su estado pendiente; la aprobación del frontend no las aprueba automáticamente.

## ADR-008 — Contratos tipados (Prompt 007)

**Estado: diseño aprobado para la etapa de contratos (Prompt 007.2).** Contexto: establecer límites
entre mercado, inferencia, propuestas no confiables y registros backend. Decisión de diseño:
Pydantic v2, campos adicionales prohibidos, Decimal exacto sin float de entrada, fechas UTC,
UUID suministrados por backend y enumeraciones explícitas. Justificación: evitar pérdida de
precisión y confundir propuesta, autorización y ejecución. Consecuencias: reason máximo
1000 caracteres, estados y códigos propuestos en [datos](data-contracts.md); rutas y
paginación propuestas en [API](api-contracts.md). No implementa transiciones ni aprueba
parámetros financieros. El requisito de 50,000 USDT y comisión 0% se conserva para los
servicios futuros; no se crean defaults de cartera ni cálculos financieros en esquemas.

### Actualización del ADR-008 — Fortalecimiento 007.1

**Actualización aprobada mediante revisión técnica externa en Prompt 007.2.** La revisión
externa comunicada confirmó arquitectura modular y 141 pruebas de la entrega anterior;
no constituye aprobación de parámetros financieros. Se exige coherencia de rechazo de
riesgo, contexto en ciclos completados y estado RUNNING; se rechazan timestamps numéricos
antes de coerción. Se admite reconstrucción Python de date, conservando la frontera JSON
estricta de LLMProposal. Se exige patrimonio según disponibilidad y UUID de snapshot.
Se distinguen instantes efectivos del reloj real de registro/procesamiento en replay.
Justificación: impedir registros contradictorios y comparaciones entre relojes distintos.
Consecuencias: fixtures actualizados, nuevos casos de regresión y futura detección de claves
JSON duplicadas en gateway. Sin transiciones, cálculos financieros, persistencia o índices.


### Consolidación 007.2

Prompt 007 y Prompt 007.1 aprobados mediante revisión técnica externa, confirmada por la responsable en Prompt 007.2.
Se consolidan los 13 modelos, enumeraciones y diseño inicial del catálogo API.
La verificación independiente confirmó 57 archivos, integridad del ZIP, JSON Schema
y 188 pruebas en modo normal y con cada variable APP_ENV/APP_API_PREFIX inválida.
Se realizó con versiones distintas del entorno Windows oficial; no se confunden ambos
entornos ni se cambian dependencias. SQLite es la siguiente etapa, sin autorización
de implementación en este prompt. ADR-004/005 conservan sus parámetros pendientes.

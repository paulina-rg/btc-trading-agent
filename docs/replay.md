# Historical Replay — infraestructura 017.A

## 017.C — consolidación auténtica, sin nueva ejecución

La aprobación técnica de 017.B.1/B.2/B.3 fue comunicada por la responsable.
El experimento aprobado conserva identidad, 48600 checkpoints y 4860 días-portafolio;
el anterior `10a01669-c3c8-55af-8f1d-737ec227abf0` permanece cerrado por incertidumbre,
con sus evidencias separadas. F01 solo corrige `paired` para conservar procedencia.
Código histórico y código corregido quedan separados; validación de hashes estricta.
[Informe y procedimiento de auditoría](replay-017c-review.md).
Derivados independientes preservados en `evidence/replay-017b.3/`; no reemplazan
las exportaciones originales. No se ejecutan Start, Resume, Ollama o TE en 017.C.
017.C pendiente de auditoría independiente; 018 pendiente.
Apartados siguientes: antecedentes de preparación e infraestructura.


## Preparación 017.B.1

Composición auténtica preparada por autorización expresa, con datos originales
verificados, tabla exacta de particiones y regresión exclusivamente TR. TE sigue
bloqueado por autorización externa de identidad exacta. No se alteran protocolos
históricos. [Revisión y convenciones pendientes](replay-017b.1-review.md) y
[guía PowerShell](replay-execution-guide.md). Los apartados 017.A siguientes son
antecedentes; su composición sintética sigue disponible sin proveedores reales.

## 017.A.2 — aprobación externa del alcance sintético

ADR-019 y las correcciones 017.A.1 están aprobadas externamente: gaps bloqueados,
observación inmediata después del fill, rechazo previo de BUY por costos,
checkpoints compactos, recuperación, exportación de inferencias y cobertura parcial.
Se conserva la convención OHLC del simulador y el esquema experimental 2, sin
confundirlos con reconstrucción intradiaria o evaluación financiera real.
Escala oficial Windows inspeccionada: 486 fechas, diez carteras, 48600 checkpoints,
SQLite 280047616 bytes y pico de memoria 72257536 bytes; no fue repetida
independientemente. [Consolidación](replay-017a.2-review.md).
Los apartados de revisión anteriores son antecedentes. 017.B sigue pendiente.

## 017.A.1 - correcciones para revision externa

Esquema experimental 2 y convenciones corregidas en [protocolo v1.1](experimental-protocol-v1.1.md). Checkpoints compactos, objetos por hash, streams inmutables, exportacion por streaming y coberturas parciales explicitas. Gaps bloqueados consumen ese nivel durante el intervalo; cada fill tiene observacion posterior atomica y BUY conserva su rechazo previo por costos. CLI create-synthetic acepta solo fixtures registradas: short, medium, long, gaps y postfill-official/postfill-sensitivity. Bases 017.A anteriores se conservan y rechazan como incompatibles, sin migracion automatica. Los apartados de esquema 1 siguientes son antecedentes. [Revision](replay-017a.1-review.md).

Solo composición `SYNTHETIC_TEST`: fixture propia de 29 velas UTC en 2035,
21 de contexto y ocho fechas objetivo. No se abre el dataset original, MEXC,
Ollama ni la base operativa. No se ofrece HTTP o integración al frontend.
[Protocolo aprobado](experimental-protocol-v1.md) y
[configuración fijada](../config/evaluation-v1.json).

## Componentes

`backend/app/replay/` separa configuración/fingerprints, datos y ventanas,
predicciones/estrategias controladas, adaptador de herramientas, frontera
financiera, fases, motor, checkpoints/recuperación, métricas, exportación y CLI.
Las responsabilidades de manifiesto y recuperación están en `checkpoints.py`;
el reloj efectivo forma parte del estado diario en `engine.py`.

`HistoricalData` entrega al constructor de decisión únicamente una copia de las
21 velas cerradas. `DecisionView` no tiene referencia al proveedor completo.
El proveedor revela apertura o vela completa solo contra `PhaseProof`, que
consulta el checkpoint comprometido vigente en SQLite, con combinación, fecha
y hash exactos. No sirven etiquetas o timestamps coincidentes.

Las estrategias usan `trading.signals.reference_action`. La frontera nativa
adapta una acción al calculo diagnostico compartido de riesgo para compartir sizing/protección sin
fabricar LLMProposal. Usa `trading.accounting.movement`, contexto Decimal de
100 dígitos y las comprobaciones compartidas de proteccion. Se adaptaron solo
los constructores de resultados de riesgo a modelos historicos independientes;
las formulas, defaults y contratos operativos se conservan. No convierte planes
diagnosticos en tokens operativos. Sus recibos internos
son exclusivos de HISTORICAL_REPLAY y no son LiveAuthorization/BrokerReceipt.

Los controles de integridad, saldo, exposición, pérdida diaria y posición
son propios del experimento; la contabilidad se reconstruye desde movimientos.
La salida protectora verifica propiedad del intervalo, posición y recibo de
entrada. El contexto persistido se compara antes de cada transición financiera.
La referencia diaria usa el cierre anterior; los límites se observan en apertura,
nivel protector modelado y cierre, en el orden autorizado. No se utiliza el
cierre futuro para decidir elegibilidad anterior ni se inventa hora de cruce.

ReplayIdentity, ReplayPlan y ReplayProtection incorporan LINEAR_REFERENCE
solo en la frontera historica. Strategy operativo y sus restricciones SQLite
quedan intactos. CASH sigue siendo un benchmark separado sin ordenes. Los
wrappers _plan/validate_protection usan sus modelos originales; sus helpers
compartidos permiten resultados historicos tipados, sin cambiar matematicas.
PaperBroker y LiveBroker conservan el rechazo temporal del dia de entrada.

## Persistencia y recuperación

Cada UUID de experimento crea exclusivamente
`data/experiments/<uuid>/{manifest.json,replay.sqlite3,writer.lock}`.
La CLI acepta UUID, no rutas SQLite ni datasets. Se rechazan enlaces,
manifiestos incompatibles, bases ajenas, fingerprints/modelos/código/versiones
distintos e identidades cambiadas. Los directorios de ejecución están fuera
de Git. No se adopta ni migra una base operativa.

Esquema experimental independiente, application_id 170001, versión 1:
`identity`, `journal`, `failures`. SQLite FULL, transacciones BEGIN IMMEDIATE,
checkpoint con estado financiero completo, hash del anterior y unicidad
combinación/objetivo/fase. Triggers impiden actualizar o borrar checkpoints.
Las validaciones de apertura/recuperación recorren la cadena y comprueban
integridad SQLite, fuentes/versiones e identidades. El lease OS impide dos
escritores del motor, también entre procesos; se libera al morir el proceso.
No se modifica la cadena de migraciones operativas.

Recuperar reconstruye cartera y recibos, conserva bloqueos y fases comprometidas,
y continúa desde la siguiente transición. Una operación comprometida cuya
respuesta se perdió no se repite. Un intento de predicción sin resultado
persistido exige resume explícito y registra incertidumbre sintética. No se
afirma conservar respuestas perdidas. No hay borrado automático ni rollback
de días desfavorables. Los hashes detectan alteraciones accidentales; no son
una defensa criptográfica contra un administrador capaz de reescribir toda
la base, los manifiestos y el código local.

## CLI local

Desde `backend`, con Python 3.12.10 existente:

```powershell
..\.venv\Scripts\python.exe -m app.replay.cli validate-config
..\.venv\Scripts\python.exe -m app.replay.cli create-synthetic
# Sustituir UUID por el experiment_id devuelto.
..\.venv\Scripts\python.exe -m app.replay.cli run-synthetic UUID
..\.venv\Scripts\python.exe -m app.replay.cli inspect UUID
..\.venv\Scripts\python.exe -m app.replay.cli resume-synthetic UUID
..\.venv\Scripts\python.exe -m app.replay.cli reconcile UUID
..\.venv\Scripts\python.exe -m app.replay.cli export UUID
```

Un experimento parcial exige resume-synthetic. Si ya está completo, ejecutar
de nuevo recupera los checkpoints y no añade operaciones. La API Python permite
un presupuesto de checkpoints para detenerse en una fase confirmada, sin saltos,
retroceso o modificación de parámetros. No habilita datos/proveedores reales.

Exportación completa e idempotente: manifest, predictions, decisions, financial
executions, daily equity, risk observations, protections, events, metrics,
comparison e inventory. JSON/JSONL deterministas, Decimal como strings,
proveniencia sintética, cobertura e indefinidos null. No sobrescribe archivos
diferentes. Una fase parcial se inspecciona/reconcilia, pero no se exporta como
resultado completo. Las latencias son duraciones reales de fixtures; no son
latencias LSTM/Qwen3 auténticas. No se exporta thinking privado.

## Condiciones previas de 017.B

Nueva autorización expresa y revisión externa de ADR-019. Recuperar/verificar
los archivos originales citados en el protocolo; reproducir segmentación,
alineación y particiones exactas; confirmar el pipeline de regresión lineal
antes de cualquier ajuste TR real. Verificar identidad del CSV extendido.
Resolver reglas históricas aplicables: mínimos 0, máximos ausentes y precisión
son convenciones exclusivamente sintéticas, no exchangeInfo histórico.

Se necesitan composición auténtica de predicción e inferencia Qwen3 bajo
guardias originales, validación grounded original y política aprobada para
intentos inciertos reales. No se puede activar esto mediante parámetros de
la CLI actual. Esta infraestructura y sus fixtures no acreditan evaluación TE,
ganancias, veinte ciclos académicos ni finalización del proyecto.

# 018.B — Validación operativa auténtica y acotada

Estado: **ejecutada, pendiente de auditoría independiente**. 2 diciembre 2026
(UTC−6). No se declara aprobada ni se avanza a 018.C.

Prompt 018.B comunica aprobación independiente de 018.A sin bloqueantes ni etapa
correctiva. Los 835 miembros, seis pruebas nuevas, 1280 existentes satisfactorias,
47 frontend, nueve escenarios y reconstrucción de siete ejecuciones/22 snapshots
son resultados comunicados de esa revisión, no pruebas repetidas aquí.

## Preflight y preservación

HEAD `30ca85342797df35cf69ab0e1118de0025f4856b`; índice SHA-256
`5aee7a88a7fab5ec5629b66667f447565ce803fdac4db38f6253750925627b81`, ambos
conservados. Hashes externos de ZIP/inventario 018.A correctos y cero diferencias
en los 835 miembros actuales, incluidas fuentes, configuraciones y artefactos.
Cambios preexistentes registrados y preservados; sin Git de escritura.

[Baseline](evidence/validation-018b/baseline.json) y
[preflight](evidence/validation-018b/preflight.json): tres muestras de RAM
7040888832, 7057022976 y 7033311232 bytes, superiores a 4.75 GiB; C:
6438273024 y D: 283830456320 bytes libres. CIM denegado; RAM medida mediante
GlobalMemoryStatusEx aprobado y disco con Python. Puertos 8000/5173/11434 libres,
sin proceso Ollama previo visible ni registro de propiedad existente.

Cinco originales LSTM y políticas congeladas verificados; PAPER_ONLY,
autenticación de controles y clave independiente del gateway. Tag Ollama usa un
manifiesto envolvente: su hash de archivo no equivale al digest del modelo.
Se verificó la capa del manifiesto original y después la identidad efectiva
mediante el cliente congelado, sin modificar su comprobación.

SQLite inicial `f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`,
integridad OK/FK vacías; única cartera y sesión esperadas, STOPPED, 50000 USDT/0 BTC,
ledger reconciliado. Respaldo consistente mediante `sqlite3.Connection.backup`
desde origen `mode=ro` en `.cache/validation-018b/agent-before.sqlite3`;
privado, fuera de Git/ZIP. No reinicialización, adopción ni SQL de escritura manual.

## Ciclo auténtico

ID `090dcefc-26e1-4697-a448-a7f4d96bba02`, vela **2026-12-01**, objetivo
**2026-12-02**. 18:27:24.128968–18:28:09.287034 UTC; duración de orquestación
45.594 s. COMPLETED / HOLD_CASH / NO_ORDER.

MEXC público GET/TLS, última vela cerrada, sin recuperar fechas omitidas:
cierre 59699.69, SMA20 62266.3135. LSTM original `lstm-v1`, CPU, 6 ms,
pronóstico `0.00022074413330604634` (+0.022074413330604634%).
Predicción `8b0e2989-fe9e-462f-9016-e4219bceb35b`;
contexto `016e0f7a-5639-4ee3-b46e-e44098f1c65b`;
decisión `5db967dd-6272-4dfb-9d47-18ea807531a4`.

Qwen `qwen3:4b-instruct-2507-q4_K_M`, digest
`0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`,
perfil qwen3-4b-2048-grounded-v1, contexto 2048, salida 512, temperatura 0,
CPU/VRAM 0, concurrencia 1, presupuesto 180 s intactos. Dos chats del mecanismo
normal, 43.062 s totales; una ronda de tres llamadas reales observadas:
get_market_snapshot, get_portfolio_state y get_reference_signal, argumentos `{}`.
Respuesta JSON, opciones grounded, selección y validación preservadas, sin thinking.
Qwen seleccionó HOLD_CASH, coincidente con la referencia; el texto procede del
backend congelado, no de redacción libre. ProposalGate/LLMService por invocación
interna; **no se afirma una solicitud HTTP al gateway**.

Riesgo NOT_APPLICABLE, cantidad/autorización de compra ausentes; recibo NO_ORDER,
cero órdenes/ejecuciones/protecciones o movimientos financieros nuevos. Cartera
`a111f559-46b3-4f8f-9e52-44f30a3a44e4`, sesión
`16f8f862-b41a-4a99-a051-0460641d24f7`: antes/después cash y equity 50000 USDT,
BTC 0, PnL 0. Cambió legítimamente updated_at; no los campos financieros.

[Registro auténtico](evidence/validation-018b/real-check-20261202T182710.json),
[resumen y anomalías](evidence/validation-018b/summary.json) y
[exportación final de solo lectura](evidence/validation-018b/final-readonly.json)
conservan contextos, herramientas, respuesta, eventos, recibos y snapshots.
Reconciliación del broker OK; comprobación independiente Decimal precisión 100:
capital 50000 sin débitos/créditos = cash, BTC 0 y los cuatro snapshots cumplen
cash = equity = 50000. Unicidad: dos fechas distintas, dos ciclos COMPLETED,
dos predicciones/decisiones/recibos, cero órdenes y posiciones. Registros previos
inmutables conservados; tablas operativas mutables avanzaron por el flujo legítimo.

## Incidencias acotadas y cierre

Primer preflight: conectividad denegada en sandbox, tres intentos originales del
cliente, sin inferencias. Se conservó el fallo y se continuó en host autorizado.
Primera ejecución host: el harness heredado leyó el ciclo previo como terminal
y envió STOP antes de crear ciclo o inferencia nuevos. Su campo cycle en
`real-check-20261202T182608.json` **no es un ciclo nuevo**. Corrección exclusiva
del harness: filtrar exactamente la fecha elegible. Se comprobó una sola
predicción/ciclo existente antes de continuar. No se repitió inferencia fallida.
Las aserciones auxiliares de manifiesto/updated_at y su corrección se explican
en summary.json. No se encontró defecto funcional que requiera corregir backend.

STOP HTTP autenticado confirmado, generación 30, antes de observar la UI.
Tres vistas reales: resumen, decisión y finanzas, con el mismo backend operativo
STOPPED, Vite/Chrome existentes y sesiones protegidas; tres capturas y
[registro breve](evidence/validation-018b/validation-018b-browser.json).
Solo lecturas, sin repetir veinte pruebas controladas. Se cerraron backend,
Vite/Chrome y Ollama propios con mecanismos de propiedad aprobados. STOP adicional
de limpieza y APPLICATION_SHUTDOWN persistidos; final STOPPED, generación 32.
Puertos 8000/5173/11434/9224 disponibles; ningón ciclo adicional.

RAM mínima de inferencia 3990564864 bytes (51 muestras), sobre suelo 1.5 GiB;
revalidación antes de carga y tres muestras de entrada se conservaron.
Al salir del harness RAM 4784455680; medición final asentada 7452684288 bytes.
C: final 6437834752 (>4 GiB), D: 283808907264. Integridad/FK finales correctas;
SQLite final `e64a1d55c7bd06afa25394f8e81c021efb99a973e97b451110080cb43397ffc9`.

## Contador académico y entrega

Ciclo previo `b3b5b980-7c9c-4500-a472-27d8cf422dc5`, vela 2026-11-30,
COMPLETED/HOLD_CASH/NO_ORDER, conservado sin repetir. Ambos ciclos reúnen evidencia
técnica auténtica: **dos ciclos Live Paper únicos**. La responsable comunica el
2 de diciembre de 2026 que el profesor autorizó acreditar el requisito de veinte
ciclos válidos mediante la evaluación histórica auténtica, complementada con la
demostración operativa Live Paper. Se registra como autorización metodológica
comunicada por la responsable, sin cita textual ni documento del profesor.
El requisito queda acreditado bajo esa modalidad comunicada; no se necesitan
veinte ciclos prospectivos adicionales. La evaluación histórica auténtica de
017.B.3/017.C y estos dos ciclos operativos mantienen sus procedencias separadas:
no se reclasifica replay como Live Paper ni se cuentan fixtures, intentos
preparatorios o inferencias aisladas. No se asigna nota definitiva.
Esta resolución posterior sustituye el pendiente académico consignado en las
evidencias previas, que se conservan sin reescribir. No se ejecutan comprobaciones
adicionales: las indispensables de 018.B ya concluyeron. 018.C y 018.D se
consolidarán posteriormente en una intervención autorizada; no se inician ni
se avanza a 019. Restricciones financieras, metodológicas y de seguridad intactas.
Se mantienen límites 017.B.3: +20% no alcanzado y robustez del aporte Qwen no
demostrada. HOLD no acredita rentabilidad o protección con posición real virtual.

Sin suites repetidas, instalaciones, entrenamiento, TE ni cambios funcionales.
Solo registros documentales indispensables, este informe, evidencias y adaptaciones acotadas
de harness/CDP/empaquetador. Originales y evidencias históricas preservados.

Paquete incremental `D:/AI-Dev/audits/018b-20261202/btc-trading-agent-review-018b.zip`
e inventario homónimo `.inventory.json`, con CRC/rutas/tamaños/SHA-256 verificados
en una pasada. Requiere ZIP aprobado 018.A en `D:/AI-Dev/audits/018a-20261202/`:
ZIP SHA-256 `3d55c72e1dc3a58c7de682ee60eb965f5b4f8022b4010d4e6bc53de96779bef7`;
inventario SHA-256 `51232ac4f2c4a042aa1bf746faaee0ca4e9c96ee5b63a6ba94d70b86f736b3d8`.
Inventario 018.B registra tamaños/hash del ZIP y miembros; los hashes finales de
ambos entregables se proporcionan en la respuesta sin autorreferencia circular.
Excluidos secretos, SQLite privada completa, backup, cachés, dependencias y Ollama.

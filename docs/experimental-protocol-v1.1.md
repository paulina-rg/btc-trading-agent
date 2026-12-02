# Protocolo Experimental v1.1 — aclaraciones autorizadas de 017.A.1

Revisión explícita del protocolo v1, autorizada por la responsable en Prompt
017.A.1. La implementación y ADR-019 continúan pendientes de revisión externa.
No se atribuye aprobación académica al profesor ni se activa 017.B/017.C.

El original [evaluation-v1.json](../config/evaluation-v1.json) y su documento
[v1](experimental-protocol-v1.md) se conservan íntegros. Fingerprint original:
`2fc57248cdad6478f8eae5f3f146341e0178a46fa6a6525432d980f078212b6e`.
La revisión normativa [evaluation-v1.1.json](../config/evaluation-v1.1.json)
tiene fingerprint:
`301577e9951e43c6be00f15cbac454f739cc174448481fc4f46f56ed9dde8cd4`.
Sus cambios se limitan a las convenciones siguientes y al esquema experimental.
Fechas, particiones, estrategias, escenarios, costos y definiciones de métricas
aprobadas no cambian. La composición sigue siendo SYNTHETIC_TEST exclusivamente.

## Gaps bloqueados

La apertura es el primer punto temporal conocido. Se persiste el cruce con
fecha objetivo, posición, recibo de entrada, nivel, apertura, motivo, restricciones,
fase y resultado. Si queda bloqueado, ese nivel se consume para esa posición
durante el intervalo: no se reintenta como si fuera un cruce intradiario nuevo.

Solo puede evaluarse el nivel opuesto cuando está dentro del rango OHLC y su
alcance después de la apertura es acreditable bajo esta convención. Cada salida
revalida control humano, identidad, protección, límites diarios, exposición,
saldo, cantidad y costos. Los bloqueos administrativos y diarios permanecen.
SL primero se aplica cuando ambos niveles tienen orden desconocido; no borra
la prioridad temporal conocida de apertura. No se ejecuta con una referencia
fuera del intervalo. No hay señal nueva ni reentrada después de protección.

Esto es una convención conservadora del simulador; no reconstruye ticks,
liquidez o trayectoria intradiaria real. Detectar una condición no demuestra
que el nivel configurado se negociara dentro de la vela.

## Observaciones financieras

Orden efectivo: OPEN; observación y validación previa; fill permitido;
POST_SIGNAL_FILL o POST_PROTECTIVE_FILL; PROTECTIVE_LEVEL_BEFORE_FILL cuando
corresponda; CLOSE posterior a las protecciones. Los nombres identifican eventos,
no horas intradiarias inventadas. La disponibilidad OHLC continúa siendo el cierre
exclusivo UTC del intervalo; las observaciones pertenecen al día objetivo.

Después de cada BUY, SELL, SL o TP se recalculan efectivo, cantidad, patrimonio,
PnL y bloqueo con el precio de referencia de esa fase. SELL y protección
legítimamente autorizados no se revierten cuando sus costos causan un bloqueo
posterior. Se conserva el rechazo previo de BUY si el patrimonio proyectado
después de sus costos infringe el límite diario. No se ejecuta primero para
rechazarlo después. El bloqueo permanece en las fases siguientes del día.

El commit incluye recibo, observación, estado, PnL, bloqueo y checkpoint.
Una etiqueta de autorización o fase no sustituye la verificación del checkpoint
real y sus identidades. El benchmark pasivo conserva su frontera independiente;
no adquiere permisos del motor activo ni autorizaciones Live Paper.

## Persistencia y evidencia

Esquema experimental 2, application_id 170101. Checkpoints compactos con referencias
a objetos inmutables y streams de registros individuales. No se reescribe una
lista histórica acumulada dentro de cada fase. SQL, hash de registro y checkpoint
vinculan combinación, fecha, ordinal y evidencia. Índices permiten recuperar
las diez cabezas sin materializar todos los payloads. Auditoría y exportación
recorren cursores. Las bases schema 1 se rechazan con un mensaje de incompatibilidad;
se conservan sin migración, borrado o adopción automática.

Contextos, inferencias fixture, herramientas y argumentos, intentos, fallos,
recuperaciones, decisiones, movimientos, observaciones y snapshots se exportan
por separado, con vínculos verificables. Una inferencia fixture se identifica
como tal y nunca como respuesta auténtica Qwen3. No hay thinking privado o secretos.

Cobertura usa todas las fechas esperadas de la fixture autorizada. Se distinguen
predicciones válidas, días finalizados, faltantes e intentos recuperados.
Un parcial no produce métricas financieras definitivas a partir de fills
posteriores al último cierre. Fallos de intento recuperados no se cuentan como
ciclos diarios definitivamente fallidos.

## Fixtures autorizadas

Las fixtures short (8), medium (48) y long (486) comienzan con 21 cierres de
contexto y usan fechas ficticias desde enero de 2035, independientes de TE.
gaps, postfill-official y postfill-sensitivity contienen ocho objetivos para
reproducir los hallazgos financieros con precios sintéticos predeterminados.
Cada una ejecuta las diez combinaciones. No son datasets académicos sustitutos,
no desplazan particiones y no habilitan carga de archivos o proveedores reales.

La medición de 486 días sirve para verificar volumen, memoria, recuperación y
exportación; sus cifras financieras no constituyen evaluación histórica.
Se mantienen todas las limitaciones metodológicas y precondiciones de 017.B
del protocolo original: procedencia y reproducción de pipeline/particiones,
reglas históricas de mercado, composición auténtica congelada y autorización nueva.

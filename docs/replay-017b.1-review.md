# Revisión 017.B.1 — composición auténtica preparada

Alcance autorizado: preparación y pruebas controladas. La evaluación TE, el
preflight Qwen auténtico posterior y 017.B.2/017.C siguen pendientes. No se
generó autorización de ejecución ni se inició una evaluación de varias horas.
La infraestructura se entrega para revisión externa, sin aprobación financiera
o académica implícita. [Guía manual](replay-execution-guide.md).

## Línea base y procedencia

HEAD inicial `30ca85342797df35cf69ab0e1118de0025f4856b`, main sincronizada y árbol
limpio. No se modificó historia, índice, credenciales, ramas ni remotos. La pestaña
git-rebase-todo del IDE no se trató como una instrucción Git. El respaldo conserva
`2baf983f32506e73fb568d701d967190dbba9085`.

La responsable proporcionó las dos rutas originales en
`D:\AI-Dev\datasets\btc-trading-agent`. Se leyeron tres miembros concretos del
ZIP y el CSV extendido, sin extracción, búsqueda personal, ejecución del notebook
o consulta MEXC. No se consultaron sus resultados exploratorios para seleccionar
parámetros. Los cuatro hashes coinciden con los comunicados externamente:

| Original | SHA-256 |
| --- | --- |
| BTCUSDT_daily_processed.csv | ed5134fcf640fe24ac90993b82acdf96cd704f14d658b63383825e27d1c9fa7d |
| ejemplos_y_particiones.csv | 105b219b2532f2a5b5dcbd12973fb6fe07ef370ca531e606b3ec842cfcb9bb79 |
| Avance_1_Capitulo_7_BTCUSDT_MEXC.ipynb | 1203764036d6939405f54ec979c5ab7eae7b5a9adfcba1e262169a0047e54c22 |
| BTCUSDT_daily_processed_extended.csv | 1525d16639e91cc5fae79e9ba3f0d38268679e3faa7bd0088f4844690323751d |

CSV original: 3299 filas; extendido: 3311. En el tramo común coinciden exactamente
precios OHLC, fechas, open_time, close_time y segmentos. **No hay igualdad total
de volúmenes:** cinco diferencias en volume, máximo absoluto 4E-12, y 26 en
quote_volume, máximo 2E-7. No se sustituyen ni redondean observaciones para ocultar
esa discrepancia. El replay preparado usa el CSV original en todo su intervalo;
el extendido se conserva como evidencia de procedencia/correspondencia, sin
ampliar TE. La aceptación de esta elección y discrepancia queda explícita en la
autorización posterior requerida. No se afirma haber probado la causa de las
diferencias de representación.

## Pipeline y regresión

Lectura directa de celdas originales 18, 25, 28 y 30: orden por open_time,
segmentos ante cualquier intervalo distinto de 24 horas, pct_change simple,
rendimientos inválidos en discontinuidades, SMA20 por segmento y volatilidad
muestral ddof=1. Se comprobaron sus columnas contra la reconstrucción numérica,
con tolerancias de representación declaradas en `academic.py`. Las entradas
predictivas se construyen de los cierres; nunca de next_return ni indicadores
futuros.

Se reproduce **cada campo de cada fila** de la tabla original de particiones,
no solamente los conteos: TR 2265, VA 485, TE_RESERVED 486. Las particiones
usan los cortes originales floor(n × 0.70) y floor(n × 0.85). Los segmentos TR
contienen 281, 188 y 1796 ejemplos. Se conservan las discontinuidades originales
de ocho y 48 horas; la fecha a medianoche de los metadatos no sustituye el
timestamp observado. Los únicos arrays X/y de entrenamiento materializados son
los de TR. No se crean arrays de predicciones ni métricas VA/TE.

Regresión: `LinearRegression().fit(X_tr, y_tr)`, 20 rendimientos float64 en orden
cronológico, sin escalado adicional, exclusivamente 2265 ejemplos TR. Se
persisten coeficientes, intercepto, versiones NumPy/Scikit-learn/SciPy, hash de
los arrays TR e identidad del modelo en la preparación local. Su fingerprint
abarca todos esos campos. ZERO_RETURN permanece igual a cero.

El intervalo futuro conserva 486 objetivos, 2025-07-09 a 2026-11-06, precedidos
por 21 velas de contexto. La validación estructural encontró **507 cierres
originales exclusivos**, exactamente open_time + 24 h. Por tanto, aquí no se
aplicó corrección inclusiva. El adaptador también comprueba explícitamente el
caso inclusivo de un milisegundo antes de sumarlo; rechaza cualquier otro
intervalo. No normaliza timestamps para esconder huecos. No se evalúan las doce
filas adicionales del extendido.

## Composición y fronteras

ForecastService conserva los tres originales LSTM 101/202/303, ambos escaladores,
transformaciones, CPU, agregación y fixture de paridad de 010. La preparación
verifica hashes y versiones sin ejecutar ventanas TE. El servicio se inicializa
explícitamente únicamente en una ejecución posterior autorizada.

`decision_context` recibe solo DecisionView, Prediction y el estado de una
cartera experimental. Construye Portfolio validado en HISTORICAL_REPLAY, cutoff
histórico efectivo y Prediction con generated_at real. DecisionContext conserva
copias serializadas inmutables. El servicio Qwen recibe únicamente ese contexto;
no recibe el dataset, apertura futura, extremos o retorno objetivo. Las tres
herramientas, grounded_reasons, prompts, opciones y validadores originales no
cambian. HistoricalContextAdapter sintético no interviene en la composición
auténtica. Las pruebas HTTP nuevas están identificadas como SIMULATED_HTTP;
no son evidencia de una inferencia auténtica Qwen.

Se reutilizan fases, schema 2, History, objetos por hash, broker y commit de
017.A.1. Los hooks permiten otra procedencia y datos verificados sin duplicar
el motor financiero. Las fórmulas compartidas de riesgo/trading permanecen
intactas. LiveLLM solo incorpora una fábrica de guardias con el comportamiento
anterior por defecto y reinicia el registro de residentes por propuesta para
evitar acumulación; la residencia nueva se implementa en un módulo replay aparte.
No se accede a la cartera operativa para inferir o ejecutar.

## Convenciones pendientes de aprobación

`config/evaluation-authentic-v1.json` tiene fingerprint independiente. Los
valores canónicos de esta composición producen
`32f46a02231925135c705761b1a4b6e07e8bdd19aae59ce5aa4f58027bc153cd`.
Los protocolos evaluation-v1/v1.1 y las políticas congeladas conservan sus bytes.
La identidad revisable abarca código backend, configuraciones, versiones,
launcher, evidencia de mercado, dataset, artefactos y regresión TR. La ejecución
exige una autorización externa con esa identidad, UUID y fingerprint exactos;
no basta un interruptor genérico. La preparación deriva un UUID determinista y
Start rechaza duplicados. El preflight manual Qwen conocido se autoriza aparte y
no pertenece a TE. No se creó ninguno de esos documentos de autorización.

Convención Paper propuesta desde agent-015b-market-rules-final.json: mínimo
0.000001 BTC, incremento 0.000001 BTC, mínimo 1 USDT, máximo 4000000 USDT, sin
máximo de cantidad, precisión de metadata 8/2. El incremento no es un stepSize
verificado del exchange. `synthetic=True` y source identifican una convención
del simulador; acquired_at es el instante efectivo al que se aplica esa
convención, **no una observación histórica del exchange**. Estos metadatos no
redondean retrospectivamente dinero o cantidades del ledger Decimal.

Residencia propuesta: antes del preflight y de cada chat se consulta el residente
con tag/digest exactos, contexto 2048, VRAM cero y expiración que cubra 180 s más
margen. Solamente esa evidencia permite usar el suelo vigilado de 1.5 GiB. Nueva
carga conserva tres muestras >=4.75 GiB y revalidación inmediata; si el residente
desaparece se exige otra vez el umbral de carga. No se asume residencia entre
chats. Se conservan temperatura 0, salida 512, keep_alive y límites originales,
CPU y concurrencia uno. Esta convención necesita aprobación antes de ejecutarse.

Política propuesta: cero reintentos automáticos, incluso ante JSON inválido.
Reserva, respuesta válida y errores son registros separados e inmutables. Cada
respuesta queda vinculada a experimento/dataset/estrategia/escenario/fecha,
contexto, cartera, modelos y configuración. Se recupera un recibo válido sin
repetir inferencia, incluso si falló el commit financiero posterior. Un intento
sin resultado queda bloqueado para revisión; una resolución terminal documentada
no habilita reenvío. Trabajo detenido antes de reservar inferencia puede continuar
mediante Resume explícito. Por prudencia, una reserva sin recibo válido también
queda bloqueada aunque no pueda acreditarse que llegó al modelo; no se promete
recuperar respuestas perdidas o reintentar reservas por inferencia del operador.
No hay HOLD fabricado, fallback LSTM ni selección por rendimiento. No se exporta
thinking privado. Una política de reintentos distinta requeriría revisión nueva.

## Verificación y recursos

La evidencia final de pruebas, preservación, SQLite, evaluadores y mediciones
queda en [replay-017b.1-verification.json](evidence/replay-017b.1-verification.json).
Las comprobaciones nuevas de procedencia y preparación se entregan separadas de
las pruebas controladas. No se repite la carga sintética larga de 486 fechas.
Frontend y dependencias se comparan por bytes; si coinciden, no se repiten build
ni sus 47 pruebas previas. No se atribuyen esas pruebas previas a esta ejecución.

Medición inicial de investigación: C 4796796928 bytes libres,
D 286598959104 bytes libres y RAM disponible 5469175808 bytes. Se conservan las
mediciones históricas anteriores; el mínimo general vigente es 4294967296 bytes
en C. Temporales, logs y preparación están en D. No se instalaron paquetes,
descargaron modelos, cambiaron políticas globales o terminaron procesos ajenos.

La cartera operativa se comprueba solo por SHA-256 inicial/final:
`f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`.
La identidad preserva el estado previamente documentado STOPPED, 50000 USDT,
0 BTC y cero órdenes; no se abrió en escritura ni se migró, copió al ZIP o inició
Live Paper. No se presenta esa igualdad como nueva inspección financiera.

## Entrega y límites

El ZIP de revisión excluye datasets, bases privadas/experimentales, preparación
local completa, autorizaciones, secretos, entornos, cachés, node_modules, pesos
Ollama y logs completos. Su SHA-256, CRC por entrada e inventario se entregan
junto al archivo, sin crear un commit. La guía permite operar posteriormente
sin supervisión de Codex, conservando la exclusión de escritores y checkpoints.

No hay predicciones, rentabilidades o propuestas Qwen TE producidas en 017.B.1.
La inferencia auténtica conocida posterior y la evaluación completa siguen
pendientes; las pruebas controladas no las certifican. La revisión debe aceptar
expresamente las convenciones nuevas antes de activar la ejecución. No se
acreditan veinte ciclos académicos, superioridad del LLM, rentabilidad o reglas
históricas MEXC. Se conservan los límites de causalidad/preentrenamiento y OHLC
del protocolo v1/v1.1.

## Resultados finales de certificación local

- Backend completo una sola vez: **1845 passed, 5 warnings**, 599.10 s.
- Replay, grounded y forecasting bajo Python -O: **272 passed, 3 warnings**,
  221.84 s. Son pruebas ya incluidas en el conjunto, no casos distintos adicionales.
- Después de los ajustes finales de trazabilidad, residencia y commits:
  **146 replay passed bajo -O**, 104.87 s, dos warnings; y las **31 nuevas passed
  normales**, 19.12 s, un warning. No se repitió el backend completo.
- Ruff check, format --check y pip check correctos; verificación final de formato
  incluye 207 archivos Python de backend y scripts nuevos. git diff --check pasa
  con avisos CRLF/LF de tres archivos replay modificados, sin renormalizar los
  129 protegidos.
- 129 protegidos, doce hashes 011.7, cinco artefactos LSTM, fixture de paridad,
  seis configuraciones históricas y frontend íntegros. Los tres evaluadores
  offline 011.7 devolvieron cero, sin inferencias nuevas.
- SQLite aislado: integrity_check=ok y foreign_key_check vacío, tanto en la suite
  completa como en las pruebas finales. Se corrigió una búsqueda del verificador
  por el nombre de carpeta truncado de pytest; no era un fallo de SQLite ni se
  repitieron suites para corregir la búsqueda.

Las advertencias son la deprecación HTTPX/Starlette, serializaciones inválidas
intencionales en pruebas negativas Pydantic y el aviso pytest propio de -O. No
se instaló httpx2 ni se cambiaron dependencias para ocultarlas. Durante la
integración se corrigió el rechazo de la nueva procedencia por el evaluador
sintético; también se corrigió una fecha de prueba de expiración que aún era
futura. La cobertura final pasa. La evidencia mantiene separados estos trabajos
de desarrollo, la suite completa y las regresiones posteriores.

El `.ps1` tiene sintaxis válida, pero su ejecución está bloqueada por la política
existente del equipo. Se entregó y probó `.cmd` como entrada desde PowerShell al
mismo runner Python, sin cambiar políticas. Su Preflight devolvió
PREPARED_NOT_AUTHORIZED; Start y ModelPreflight sin autorización devolvieron
TE_AUTHORIZATION_ABSENT_OR_INCOMPATIBLE y código 1. El preflight auténtico conocido
no quedó reservado ni se creó el directorio del experimento TE.

Preparación local revisable, con [evidencia sanitizada](evidence/replay-017b.1-preparation.json):

- UUID: `f6edf46d-4596-5a33-a0a0-69aa2e690f00`.
- Identidad de revisión:
  `70aa7977d8048ca9b311ea78be6960064183117ee8bdb84630d510fea7bb7308`.
- Fingerprint del manifiesto:
  `d57ec07398911c2e34c04f8bc3ed4ff11c35e3a896e56911621b3eb497c74c4c`.
- Fingerprint de regresión TR:
  `c740543bb49f6dce5d452b5607e68518d4c0b97f2f9f4879bbacc985dc95aca8`.

Medición posterior al preflight y comprobaciones finales: C 4436930560 bytes,
D 286246203392 bytes y RAM disponible 5468123136 bytes. C sigue por encima del
mínimo autorizado. No se atribuye su variación a una causa no medida ni se borran
archivos para compensarla. La cartera conserva exactamente el hash esperado.

La revisión externa debe aceptar explícitamente ADR-020 y las convenciones
descritas antes de generar cualquier autorización posterior. Esta entrega deja
TE, el preflight Qwen auténtico y 017.B.2/017.C pendientes.

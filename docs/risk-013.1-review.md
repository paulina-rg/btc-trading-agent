# Revisión Prompt 013.1 — integridad temporal y financiera

## Alcance y procedencia

Corregidos los cuatro hallazgos sin cambiar parámetros, fórmulas financieras,
config/risk.json o su fingerprint validado
`e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`.
ADR-014 sigue **pendiente de revisión externa**. No se inicia 014 ni se implementan
broker, persistencia operativa, scheduler, endpoints, dashboard o ciclo. Sin
órdenes, cartera modificada, nuevas solicitudes MEXC, Ollama, backtest, TE o
instalación de dependencias.

La responsable comunicó revisión independiente de ZIP 013: 309 archivos/CRC/SHA
correctos; frente a 012.1, 277 idénticos, 12 modificados, 20 nuevos, ninguno
eliminado, incluida consolidación 012.2. Riesgo independiente 136 aprobadas en
0.55 s y 136 con -O en 0.59 s; regresión compatible 1086 en 17.13 s, excluidas
76 forecasting por diferencias Scikit-learn. Son resultados comunicados, distintos
de los pases completos de 1162 del entorno oficial Windows de 013.

Inicio local: main, HEAD `061933ad865d1113abdc4da47736da77d7bc3c09`. Los 309 archivos
coincidían byte por byte con ZIP 013, SHA-256
`0f9824ccf5ceee36210a416a72746e207821efcc33b3ec4799eef33f177023f9`.
Cambios sin commit de 013 conservados. No se ejecutó git add/commit/push, cambio
de historia, ramas, remotos, autoría o credenciales. Backup protegido conservado.

## Reproducción y correcciones

`scripts/risk-0131-reproduce.py` reproduce los cuatro defectos con código/fixtures
del ZIP 013 fijado por hash, importados desde el archivo en un proceso separado,
sin extraerlo o modificar fuentes. Solo planificación sintética, sin simulador,
órdenes o datos nuevos. [Evidencia original reproducida](evidence/risk-013.1-reproduction.json).
`scripts/risk-0131-evidence.py` conserva los cuatro ejemplos corregidos y sus
entradas en [evidencia nueva](evidence/risk-013.1-findings.json).

| Hallazgo reproducido en 013 | Causa | Comportamiento corregido |
| --- | --- | --- |
| Replay rechaza generated_at real posterior a decisión histórica | Comparación entre relojes distintos | ReplayTiming separa corte efectivo de procesamiento real opcional |
| Cash 38000 + BTC 0.2 a valoración antigua 54000 crea bloqueo y pérdida 1200, pese a quote actual 60000 | observe_day se ejecutaba antes de validar valoración/quote | VALUATION_CONTEXT_MISMATCH; estado previo conservado, sin derivar nueva pérdida/bloqueo |
| SL con quote de 10 minutos, criterio sintético 60 s, aparece eligible=true aunque se rechaza | Elegibilidad no comprobaba evidencia financiera | Cruce se conserva; evidence_valid=false, eligible=false, authorized=false |
| MEXC_TICKER con 60 s y texto arbitrario produce APPROVED | Texto tratado como prueba de política aprobada | OPERATIONAL_FRESHNESS_UNAPPROVED, sin plan; ningún ámbito diagnóstico aprueba MEXC |

## Dos dominios temporales

Prediction público permanece byte por byte intacto; generated_at conserva su
instante real. Live Paper mantiene `close_time <= generated_at <= decision_at`.
Replay requiere `close_time <= data_cutoff <= decision_at <= effective_at`, con
vela última cerrada, snapshot/propuesta/predicción correspondientes y objetivo al
día siguiente. No compara generación real con decisión simulada. Si existe
processed_at real, exige generated_at <= processed_at; si falta, no se declara
verificada esa cronología real. Adquisición/valoración de replay usan reloj efectivo.
No se inventan fechas históricas de generación o registro. La verificación es
local al contexto: procedencia integral de ventanas y prevención de leakage de
todo el pipeline pendientes de 017, sin ejecutar backtesting.

## Observación financiera y día UTC

Nuevo `observe_finances(FinancialObservationContext, policy)` no requiere vela,
predicción o propuesta. Reconstruye contratos, valida identidad/política/referencia
diaria y cartera exacta; con BTC exige quote no futuro, vigente y con procedencia
diagnóstica coherente, precio de valoración coincidente y mismo timestamp de
cartera/adquisición. Solo entonces deriva pérdidas y bloqueo con observe_day.
La observación usa el instante de valoración efectivo, sin sustituirlo por tiempo
de procesamiento. No se actualiza cartera ni la referencia inicial diaria.

Ante una observación inválida devuelve estado previo validado y
daily_state_updated=false. Un bloqueo auténtico previo no se pierde aunque haya
quote ausente, futuro, obsoleto, incoherente o error de evidencia. Estado de otra
identidad, inválido o futuro no se presenta como auténtico. Cambio de día requiere
nueva referencia; evidencia anterior puede conservarse sin autorizar el día nuevo.

Cash no requiere ticker para ser valorado: se observa al reloj efectivo con
patrimonio igual a efectivo y contexto coherente. BUY necesita quote válido;
HOLD_CASH válido puede ser NOT_APPLICABLE sin ticker. Riesgo financiero se observa
independientemente de si la acción LLM es favorable o su fecha diaria es válida.
No reinicia referencias, no restablece bloqueos tras reinicio y no implementa
persistencia SQLite. Pérdida exactamente del 2% bloquea; recuperación conserva
bloqueo y referencia originales. Umbral, exposición y restricciones no cambian.

## Detección, evidencia, elegibilidad y autorización

`condition_detected` conserva SL/TP observado o potencial, incluso con precio
puntual obsoleto/futuro. `evidence_valid` indica compatibilidad de plan y evidencia
financiera/temporal/procedencia. `eligible` exige evidencia válida y ausencia de
bloqueos de estado/diario. `authorized` siempre es false. Una detección sin
FinancialObservationContext conserva diagnóstico pero nunca es elegible.
La función independiente no recibe ni necesita Prediction o LLMProposal.

STOPPED, PAUSED y bloqueo diario conservan detección/evidencia, pero impiden
elegibilidad y autorizaciones. El estado diario validado impide que un argumento
daily_locked=false oculte un bloqueo previo. No se cambia la acción original,
no hay fallback por LLM inválido o generación automática de una venta.
OHLC conserva vela terminada, propiedad/protección de intervalo completo,
prioridad SL en ambigüedad y distinción de apertura/gap. No inventa ejecución al
stop o precio de gaps. Las salidas durante bloqueo/PAUSED siguen pendientes de
autorización expresa: bloquearlas puede mantener una posición expuesta.

## Procedencia y frescura

Contexto y quote distinguen REAL_MARKET, SYNTHETIC_DIAGNOSTIC e
HISTORICAL_DIAGNOSTIC. Criterio diagnóstico debe corresponder a ámbito, origen y
modo: quote SYNTHETIC no acredita mercado real; REPLAY requiere modo replay y
ámbito histórico. Reglas sintéticas no se etiquetan como reglas del histórico.
Todo MEXC_TICKER se rechaza para planificación financiera mientras no haya política
operativa aprobada, aun con intervalo y texto arbitrario o flags diagnósticos.
No se introduce un nuevo valor operativo: 60 s de fixtures no es la frecuencia
de supervisión futura aprobada ni una política de ticker.

Planes válidos sintéticos/históricos llevan diagnostic_only=true y ámbito;
RiskAssessment declara operational_authorization=false. APPROVED diagnóstico no
autoriza operaciones. Metadatos son declaraciones internas, no una acreditación
criptográfica: futura frontera del backend deberá verificar fuentes y configuración
desde sus adaptadores, sin confiar en HTTP/LLM/UI. Adquisición reciente no prueba
instante del último intercambio. Reglas históricas/sintéticas no certifican
restricciones MEXC vigentes ni autorización de producción.

## Conservación de ejemplos y pruebas

Las 136 pruebas de riesgo anteriores se conservan. Se identificó explícitamente
el ámbito sintético en su fixture común; la prueba de equivalencia de replay ahora
usa generación real posterior y ReplayTiming, preservando su propósito financiero.
No se eliminaron pruebas ni se ocultaron expectativas defectuosas. Nuevas regresiones
en `test_risk_revision.py` cubren los cuatro hallazgos, relojes separados, referencias,
observaciones inválidas con/sin bloqueo, umbral exacto, recuperación, independencia
de propuesta, SL/TP inválidos y estados, procedencia y límites del contexto externo.

| Ejemplo original | OFFICIAL | SENSITIVITY |
| --- | --- | --- |
| Cantidad BTC | 0.205760 | 0.200897 |
| Débito USDT | 12351.77280000000000 | 12065.87683345500000 |
| Comisión compra USDT | 0E-14 | 6.02992345500000 |
| Pérdida estimada al stop USDT | 499.99976294400000000000 | 499.99835852534160000000 |
| Beneficio estimado al TP USDT | 981.47186668800000000000 | 945.73645084086570000000 |

Todos los 15 campos financieros del plan y los importes/niveles de protección se
comparan con evidencia 013, conservando incluso sus cadenas decimales. Cambian
identificadores de plan/contexto porque se incorporan nuevos metadatos, sin cambiar
economía o cantidades. [Comparación exacta](evidence/risk-013.1-sizing.json).
Ningún ejemplo es operación ejecutada ni resultado de rentabilidad.

## Archivos y reproducción

Modificados respecto al ZIP 013: `backend/app/risk/{types,engine,protection}.py`,
`backend/tests/unit/test_risk.py`, `docs/{risk-engine,risk-policy,evaluation-protocol,
development-status,traceability}.md`. Nuevos: `backend/app/risk/observation.py`,
`backend/tests/unit/test_risk_revision.py`, `scripts/{risk-0131-reproduce,
risk-0131-evidence,verify-risk-0131,package-review-0131}.py`, este informe y cinco
evidencias `risk-013.1-{reproduction,findings,sizing,protections,verification}.json`.
No se modifican scripts/evidencias/review de 013 ni los demás cambios previos.

```powershell
.\.venv\Scripts\python.exe scripts/risk-0131-reproduce.py
.\.venv\Scripts\python.exe scripts/risk-0131-evidence.py
.\.venv\Scripts\python.exe scripts/verify-risk-0131.py
.\.venv\Scripts\python.exe scripts/package-review-0131.py
```

Entorno Windows/Python 3.12.10 existente, sin instalar paquetes. Scripts de
reproducción en procesos separados: el primero carga fuentes antiguas solo para
diagnóstico, el segundo las actuales. Registros completos en `.cache/risk-0131/`,
fuera de Git/ZIP. Configuración y archivos protegidos se contrastan contra la
captura inicial y el ZIP 013, además de hashes/HEAD históricos.

## Verificaciones finales y entrega

Resultados oficiales y versiones se registran en
[risk-013.1-verification.json](evidence/risk-013.1-verification.json). La suite
actual conserva las 1162 anteriores y añade 39 regresiones: 1201 totales, 175
de riesgo. Resultados del entorno oficial existente, sin atribuirles resultados
de revisión externa:

| Modo / comprobación | Resultado |
| --- | --- |
| Pytest completo | 1201 aprobadas, 0 fallos, 52.97 s |
| APP_ENV inicialmente inválido | 1201 aprobadas, 0 fallos, 57.73 s |
| APP_API_PREFIX inicialmente inválido | 1201 aprobadas, 0 fallos, 53.28 s |
| Riesgo completo bajo Python -O | 175 aprobadas, 0 fallos, 0.95 s |
| Ruff check / format --check backend | Correctos |
| Ruff check / format --check cuatro scripts nuevos | Correctos |
| pip check | Sin dependencias rotas |
| Cinco artefactos LSTM y paridad congelada | Correctos; error ensemble 7.761021447900973e-11 <= 1e-8 |
| Alembic check en base temporal | Sin operaciones nuevas |
| SQLite integrity_check / foreign_key_check | ok / sin violaciones |
| Registros operativos en base diagnóstica | 0 |
| 129 rutas protegidas / 12 hashes 011.7 | Todos correctos |
| Evaluadores offline compatibility / known / new | Los tres correctos |
| git diff --check con cr-at-eol | Correcto, con avisos CRLF/LF conservados |

Los tiempos son de pytest; el JSON también registra duración del proceso.
Se reprodujeron los cuatro defectos del ZIP 013 y las regresiones corregidas
pasaron. La comparación final con 013 identifica exactamente nueve archivos
modificados y 300 intactos: incluye política, fuentes protegidas, dependencias,
evidencia anterior y restantes cambios sin commit de 013. No se eliminó ninguno.
Las comprobaciones LSTM son únicamente la paridad offline exigida por el prompt,
sin pronósticos operativos nuevos, entrenamiento o evaluación financiera.

Se conservan advertencias conocidas de HTTPX/TestClient y Pydantic en fixtures
deliberadamente mutadas; -O también advierte sobre asserts ajenos a pruebas.
No se filtran advertencias, instalan paquetes o renormalizan archivos globalmente.
No se modifican config/risk.json, contratos financieros públicos, ORM/migraciones,
market/forecasting, checkpoints/escaladores/manifiesto/paridad, servicio LLM,
prompts, perfiles, generadores/rúbricas, 129 rutas, 12 archivos 011.7, autenticación,
frontend, dependencias o evidencia anterior. No se inventan hashes para resolver
inconsistencias.

Espacio inicial capturado: C 5220614144 bytes, D 298024218624 bytes. Mínimo 4 GiB
en C; temporales/cachés de comprobación en D. No se detienen procesos ajenos.

Durante el pase final: C inicial 5218177024 y final 5215956992 bytes; D inicial
298024046592 y final 297915150336 bytes. C cumplió el mínimo al ejecutar y cerrar
esas comprobaciones. Al retomar el cierre de entrega se midieron C 3878395904
bytes (aproximadamente 3.61 GiB) y D 297512546304 bytes. **Desviación de entrega:
C quedó por debajo de 4 GiB después de las pruebas; no se afirma cumplimiento
actual del mínimo.** No se atribuye una causa sin evidencia. No se hicieron
instalaciones/descargas ni limpieza de archivos personales o configuración global.
Solo se completan documentación y ZIP en D; mediciones adicionales de cierre en
el JSON de verificación. Recuperar margen en C requiere actuación autorizada
fuera de este cambio; no se elimina contenido ajeno automáticamente.

ZIP final solicitado `D:\GitHub\btc-trading-agent-review-013.1.zip`, sin sobrescribir
entregas previas. Inventario versionable con exclusión de secretos, entornos,
cachés, builds, bases/WAL/SHM, .env reales, logs, pesos Ollama y temporales.
Se verifica CRC, igualdad de cada archivo contra fuente y SHA-256. Escaneo de
inventario/patrones de secretos no equivale a auditoría exhaustiva.
Hash exacto en `.cache/013.1-package-result.json`, respuesta final y archivo externo
`D:\GitHub\btc-trading-agent-review-013.1.zip.sha256`; se evita incluir el hash
del ZIP dentro de sí mismo. Informe incluido y fuente se conservan idénticos.

Pendientes operativos y metodológicos: frescura real del ticker, excepciones de
salidas protectoras/voluntarias durante bloqueo/PAUSED y prioridad definitiva,
precio de gaps, persistencia/recuperación de planes y bloqueos, revalidación
transaccional, monitor, reconciliación, PaperBroker, cierre/valoración final del
replay, procedencia histórica integral y evaluación de rentabilidad. La corrección
no aprueba la etapa, no concede puntos de rúbrica y no autoriza operar.

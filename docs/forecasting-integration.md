# Integración del ensemble congelado — Prompt 010

## Aprobación y consolidación 010.2

Integración 010/010.1 aprobada externamente; ADR-011 aprobado, manteniendo 010.1
como actualización del mismo ADR. Cinco originales y fixture verificados e intactos;
arquitectura LSTM congelada, CPU exclusiva, hashes antes de deserializar,
weights_only=True, escaladores originales sin reajuste y media tras inversión individual.
Entorno oficial: Python 3.12.10, torch 2.10.0+cpu, NumPy 2.3.5, Scikit-learn 1.6.1,
Joblib 1.5.3, SciPy 1.18.1 y threadpoolctl 3.8.0. Otras transitivas se conservan fijadas.
577 pruebas Windows en tres modos; revisión independiente: 513 pruebas compatibles y
nueve comprobaciones directas, sin ejecutar las 577 por diferencia de Scikit-learn.
[Consolidación, resultados certificados y límites](forecasting-010-review.md#consolidación-0102).
Los antecedentes siguientes conservan los estados y evidencias históricos. Ollama es
la siguiente etapa, aún no iniciada; sin cambios al modelo ni aprobación financiera.

## Fortalecimiento 010.1 — 29 de noviembre de 2026, UTC−6

La revisión externa comunicada confirmó los cinco originales, fixture, arquitectura,
carga y transformaciones; estas partes están aprobadas. ADR-011 permanece sujeto a
aprobación externa de la integración completa. Se identificó una insuficiencia del
diagnóstico 010: una tercera inferencia se guardaba y recuperaba correctamente, pero
no se comparaba con el pronóstico certificado. Además, solo se contaban las velas.
Un servicio sintético con retorno 0.99 y versión wrong-model podía pasar el roundtrip.

El diagnóstico 010.1 distingue tres garantías:

1. Paridad con el notebook original: las rutas A/B conservan la comprobación histórica.
2. Correspondencia entre inferencias: `persistence_check` recibe explícitamente la
   Prediction certificada de MarketSnapshot (ruta B), ejecuta el `predict_and_save`
   aprobado y contrasta símbolo, fecha observada, objetivo, versión, tres semillas y
   ensemble. Errores absolutos máximos 1e-8, tolerancia relativa cero, sin ampliación.
   UUID, generated_at e inference_ms pueden diferir entre ejecuciones independientes.
3. Fidelidad del almacenamiento: igualdad completa de Prediction efectivamente guardada
   y recuperada después de reabrir SQLite, incluyendo UUID, instante y latencia; consulta
   de predicciones consistente y comparación integral de las 21 MarketCandle por
   identidad y contrato completo, con fechas/timestamps, OHLC y ambos volúmenes Decimal.

Se rechazan faltantes, adicionales, duplicados y cambios de cualquier campo; igualdad
Decimal numérica admite representaciones equivalentes. No se reparan registros. Se
conservan PRAGMA, integridad referencial, Alembic check y cero registros operativos.
El informe conserva correspondencia/metadatos, errores por semilla/ensemble,
roundtrip_equal, contadores/igualdad integral de velas y verified. Ante discrepancias
verified queda false y la CLI devuelve 1, también bajo `python -O`. No hay cuerpos
sensibles de excepciones ni filtros que oculten advertencias. El servicio, cargador,
arquitectura y transformaciones aprobados no se modificaron.

Evidencias nuevas, generadas sin red y con CPU oficial:
[normal](evidence/forecasting-010.1-parity.json) y
[optimizada](evidence/forecasting-010.1-parity-optimized.json), diagnostic_version=010.1.
En ambas: paridad histórica satisfactoria, metadatos coincidentes y errores de
correspondencia 0 por semilla y ensemble; Prediction recuperada íntegra y 21 velas
completamente iguales, sin filas operativas ni divergencias de migración.
Los JSON 010 anteriores permanecen byte por byte intactos y no acreditan
retroactivamente estas garantías nuevas.

La revisión independiente reportó 501 pruebas previas en 14.38 s con Python 3.13.5,
torch 2.10.0+cpu, NumPy 2.3.5, Scikit-learn 1.8.0 y Joblib 1.5.3. El cargador oficial
rechazó correctamente 1.8.0; la comprobación externa cargó por separado los artefactos
verificados, manteniendo advertencias, y utilizó la inferencia entregada. Predicciones
externas: 101=0.002219265792518854, 202=0.0016888868995010853,
303=0.0015732805477455258, ensemble=0.001827144413255155, todas dentro de 1e-8.
Son evidencia comunicada, distinta de las ejecuciones Windows/Python 3.12.10 y
Scikit-learn 1.6.1. No se afirma ejecución externa de las 553 pruebas con versiones
oficiales. [Resultados 010.1 y alcance](forecasting-010-review.md#fortalecimiento-0101).

Los apartados siguientes conservan la entrega 010 como antecedente.

Implementación autorizada por Prompt 010; diseño ADR-011 sujeto a revisión externa.
Inferencia CPU explícita y reutilizable, paridad de una sola ventana histórica y
persistencia de Prediction. No hay integración con el ciclo operativo del agente.

## Procedencia e integridad

Se parte de `main`, commit `eccd7d8d7a813dbfb90962cddfe8bbebde438243`, árbol limpio,
Python 3.12.10 en `D:\GitHub\btc-trading-agent\.venv`; paquetes en
`.venv\Lib\site-packages`. Las 501 pruebas anteriores pasaron en 24.62 s.

La responsable comunicó recuperación de los originales del Avance 5 y reproducción
independiente. Se inspeccionó `D:\GitHub\insumos_lstm_prompt_010.zip`: seis entradas
exactas autorizadas, CRC correcto y ningún destino fuera del repositorio. SHA-256
del ZIP calculado localmente:
`ea7477eee553075d73e5f7b9150f99418bdba1849e8d38e520e4a3313ef529f2`.
No se suministró un hash previo del ZIP; la identidad se comprueba con los hashes
aprobados de sus cinco artefactos. No existían archivos de destino diferentes.

| Archivo | Bytes | SHA-256 aprobado y comprobado |
|---|---:|---|
| lstm1_seed_101.pt | 20768 | `faefd4282417f88a6296d62b0986b9c78b7d75213ad1e559d465529661c33d5c` |
| lstm1_seed_202.pt | 20768 | `cfa71c008febf3523b21334f136059bbd0610861bccaf162a040875db1df1363` |
| lstm1_seed_303.pt | 20768 | `3afd98c1701b0965de2056c54809a6bd7af1a8e2c9daf0d55c3a41c7f52fd986` |
| scaler_X_TR.joblib | 623 | `776822c6ce005d25ea2d62c1e4931a80f3e6cfb542bfa642cd98ddc7e18f220d` |
| scaler_y_TR.joblib | 623 | `864365c4e8083e1dbd8ed6fdf7a6bae982ddeed2abb1cd7292cee46f595bd5a7` |

El [manifiesto versionable](../artifacts/lstm-v1/manifest.json) registra arquitectura,
metadatos verificados, tamaños, procedencia y versiones. Las anclas SHA-256 del código
son independientes de ese manifiesto descriptivo; no se actualizan automáticamente.
Se leen y verifican los cinco archivos completos antes de deserializar cualquiera;
se cargan los mismos bytes en memoria para evitar una segunda lectura distinta.

Fixture original de 10479 bytes, SHA-256 calculado:
`13b8e1078aff33d82ec25a41972154c9f843efe4a25031a71fd80a9289064c9d`.
Conserva únicamente 21 velas y 20 rendimientos. La recuperación del CSV completo de
3311 filas y coincidencia con el hash histórico
`1525d16639e91cc5fae79e9ba3f0d38268679e3faa7bd0088f4844690323751d`
es evidencia comunicada por la responsable, no inspección local del CSV. No se incorpora
ese dataset, históricos TE completos ni checkpoints con indicadores.

## Arquitectura y carga

`nn.LSTM(input_size=1, hidden_size=32, num_layers=1, batch_first=True)`, último
timestep, `nn.Linear(32, 1)`. Entrada `(1, 20, 1)` float32, CPU; sin dropout,
attention, otras capas, activaciones ni indicadores. Semillas en orden 101, 202, 303.
Los seis tensores float32 por checkpoint se validan por claves exactas, dimensiones
y finitud; `load_state_dict(strict=True)`, `eval()` y parámetros sin gradientes.
`torch.load(map_location="cpu", weights_only=True)` sin fallback inseguro.

| Seed | epochs | hidden_size | lookback | learning_rate | GPU histórica |
|---|---:|---:|---:|---:|---|
| 101 | 21 | 32 | 20 | 0.001 | Tesla T4 |
| 202 | 8 | 32 | 20 | 0.001 | Tesla T4 |
| 303 | 4 | 32 | 20 | 0.001 | Tesla T4 |

`Tesla T4` es metadato del checkpoint; no acredita por sí solo toda la evidencia
académica de entrenamiento previo. Dimensiones: weight_ih `(128,1)`, weight_hh
`(128,32)`, bias_ih/bias_hh `(128,)`, output.weight `(1,32)`, output.bias `(1,)`.

Los dos escaladores son exactamente StandardScaler de Scikit-learn 1.6.1, una
característica, `with_mean=True`, `with_std=True`; se validan forma, finitud,
varianza no negativa, escala positiva, número de muestras y parámetros aproximados
de referencia. La inferencia usa los parámetros serializados completos.

| Escalador | n_samples_seen | Media | Varianza | Escala |
|---|---:|---:|---:|---:|
| X | 45300 | 0.0016694318524739045 | 0.0015258069950749985 | 0.0390615795261149 |
| y | 2265 | 0.0016396414805148454 | 0.0015060023646789086 | 0.038807246290852804 |

Joblib se usa solo con los originales conocidos, después de verificar sus hashes.
Verificar procedencia confiable no garantiza seguridad absoluta de pickle; quien
pueda modificar código y anclas está dentro de la frontera de confianza del servidor.
No hay rutas de artefactos seleccionables por peticiones externas ni variables de
entorno que cambien los originales. Advertencias de versión de Scikit-learn se
convierten en error; ninguna se oculta para certificar paridad.

## Dependencias y almacenamiento

Versiones instaladas: Python 3.12.10, torch 2.10.0+cpu, NumPy 2.3.5,
Scikit-learn 1.6.1, Joblib 1.5.3, SciPy 1.18.1 y threadpoolctl 3.8.0.
Transitivas de torch: filelock 4.2.4, sympy 1.14.0, networkx 3.7, Jinja2 3.1.6,
fsspec 2026.9.0, setuptools 78.1.0 y mpmath 1.3.0. typing-extensions 4.16.0 y
MarkupSafe 3.0.4 ya estaban instalados y se conservaron, igual que todo el stack
FastAPI/Pydantic/SQLAlchemy/Alembic/HTTPX. `pip` sigue en 25.0.1.

Únicamente Scikit-learn 1.6.1 es versión original confirmada de serialización.
Las versiones exactas originales de PyTorch, NumPy y Joblib de entrenamiento siguen
sin confirmar. Las seleccionadas aquí son versiones de ejecución del agente.
`torch.version.cuda=None` y `torch.cuda.is_available()=False` comprobados.

Fuentes oficiales consultadas el 28 de noviembre de 2026, UTC−6:
[PyTorch 2.10.0 CPU](https://pytorch.org/get-started/previous-versions/#v2100),
[Scikit-learn 1.6.1 en PyPI](https://pypi.org/pypi/scikit-learn/1.6.1/json),
[NumPy 2.3.5](https://pypi.org/pypi/numpy/2.3.5/json),
[SciPy 1.18.1](https://pypi.org/pypi/scipy/1.18.1/json) y
[Joblib 1.5.3](https://pypi.org/pypi/joblib/1.5.3/json).
La compatibilidad se verificó además con resolución pip, wheels cp312-win_amd64,
imports reales, inferencia, pruebas y pip check; sin compilación desde fuente.

Se usaron en cada proceso de instalación `PIP_CACHE_DIR=D:\pip_cache`,
`TORCH_HOME=D:\AI-Dev\cache\torch`, `TEMP=TMP=D:\AI-Dev\temp`.
Sin cambios permanentes ni instalación global. Get-CimInstance devolvió acceso
denegado; se utilizó `System.IO.DriveInfo.AvailableFreeSpace` como medición fiable.
Medición inicial: C: 5022236672 bytes, D: 309487112192 bytes
(4.677 / 288.232 GiB). Antes de instalar: 4995493888 / 309298683904 bytes;
después de torch: 4993757184 / 308678021120; después del stack científico:
4993327104 / 308432838656. C: siempre superó 4 GiB en las comprobaciones.
La medición final figura en el informe de verificación. Mediciones anteriores se
conservan en sus documentos históricos.

La primera resolución falló por red restringida; se reintentó con acceso autorizado.
Una descarga de torch agotó el timeout a 86.8 MB; la resolución posterior con 120 s
terminó correctamente antes de instalar. No hubo instalación parcial fallida.
No se borraron cachés ni archivos personales. No se actualizó pip.

## Inferencia y ciclo de vida

`ForecastService()` no carga nada. `initialize()` publica el ensemble completo solo
tras cargar/verificar los cinco artefactos; repetirlo reutiliza la instancia. Una
carga incompleta impide predecir; ningún fallback sustituye semillas o resultados.
No hay carga en imports, FastAPI ni configuración, ni consultas de red.

`predict(snapshot)` revalida el contrato MarketSnapshot mutable: BTCUSDT, fecha
válida, exactamente 20 rendimientos finitos y sin faltantes. Solo `returns20` entra
a la red: NumPy float64 → `(20,1)` → scaler_X.transform → float32 → `(1,20,1)` →
tensor CPU. Cada modelo se ejecuta bajo `torch.inference_mode()`, se valida su salida,
se aplica individualmente scaler_y.inverse_transform y se convierte a float Python.
La media aritmética de los tres rendimientos originales forma el ensemble.
Se comprueba finitud en cada etapa, sin redondear ni recortar las predicciones.
SMA20, distancia y volatilidad no son características neuronales.

Prediction conserva UUID backend, fecha observada, objetivo exactamente al día
siguiente, versión `lstm-v1`, instante UTC real y las tres predicciones. El reloj
monotónico mide `inference_ms` desde la revalidación del snapshot hasta obtener los
tres rendimientos y su media. El contrato aprobado exige milisegundos enteros:
se redondea solo esta duración, nunca el pronóstico. Excluye carga inicial,
construcción final de Prediction y persistencia; `load_ms` se reporta por separado.
La primera inferencia puede incluir calentamiento de kernels CPU.

`predict_and_save(snapshot, engine)` termina la inferencia antes de abrir
`transaction(engine)` y delega en MarketRepository.save_prediction. La FK exige
que exista la vela observada, sin exigir la vela futura. No se modificaron
repositorios, contratos, ORM ni migraciones. El diagnóstico migra una base temporal
en D:, guarda las 21 velas, predice, cierra/reabre y exige igualdad completa por
get_prediction y consulta de predicciones. Verifica PRAGMA y cero filas en tablas
operativas. El directorio temporal creado por la utilidad se limpia al terminar.
No se implementa idempotencia de ciclos del agente.

## Paridad histórica y evidencia

Fixture del 29 de octubre al 18 de noviembre de 2026, 21 cierres; los rendimientos
corresponden al 30 de octubre–18 de noviembre. Objetivo 19 de noviembre.
Cierre `63071.49` y SMA20 `72795.0045` comprobados separadamente.

| Resultado | Original esperado | CPU local | Error absoluto |
|---|---:|---:|---:|
| Seed 101 | 0.002219265792518854 | 0.002219266025349498 | 2.3283064365386963e-10 |
| Seed 202 | 0.0016888872487470508 | 0.0016888872487470508 | 0 |
| Seed 303 | 0.0015732805477455258 | 0.0015732805477455258 | 0 |
| Ensemble | 0.001827144529670477 | 0.0018271446072806914 | 7.761021447900973e-11 |

Tolerancia preestablecida: absoluta 1e-8 por semilla y ensemble, relativa cero,
en unidades de rendimiento. No se aumentó. Las rutas A (rendimientos originales)
y B (MarketCandle → build_snapshot aprobado) tienen diferencia máxima de rendimientos
1.693523793422358e-16; tensor float32 idéntico y predicciones idénticas.
Se conserva la señal histórica reportada EFECTIVO (sin compra), con delta VA 0.0005;
no se implementa un servicio de estrategia ni una operación.

El diagnóstico produce JSON y salida no cero ante fallo, con validaciones explícitas
activas también con `python -O`. No necesita Internet ni descarga datos. Guarda
evidencia sanitizada en [paridad normal](evidence/forecasting-010-parity.json) y
[paridad optimizada](evidence/forecasting-010-parity-optimized.json).
Versiones, carga, latencias reales, UUID e instantes de cada ejecución están allí.
No son benchmarks: dependen del equipo, calentamiento y carga concurrente.

## Verificación y límites

52 pruebas nuevas cubren integridad antes de deserializar, archivos ausentes o
alterados, metadatos, claves/dimensiones/dtype/finitud, escaladores, versión, carga
estricta y sin fallback, inicialización incompleta, transformaciones, ausencia de
gradientes/refit/red, tensor CPU, media y transformación inversa individual,
fallos de semillas, paridad real, contratos, persistencia/reapertura, FK observada,
inferencia fuera de transacciones, diagnóstico fallido y validaciones con `-O`.
Las 501 anteriores se conservan. Resultados finales en el
[informe de verificación](forecasting-010-review.md).

La advertencia conocida Starlette/TestClient sobre HTTPX sigue visible. No se
instaló HTTPX2. Una prueba deliberada de contrato mutable inválido produce además
advertencia de serialización Pydantic; no afecta la carga de escaladores.
No hubo advertencias de incompatibilidad de Scikit-learn en la paridad oficial.

Sin entrenamiento, reajuste de escaladores, evaluación TE, backtesting, métricas
financieras, nuevas consultas MEXC, Ollama, autenticación, scheduler, riesgo operativo,
Paper Trading ni carteras. No hay endpoints financieros, integración UI ni ciclo
operativo. Las aprobaciones de parámetros ADR-004/005 siguen pendientes. No hubo
git add, commit, push, cambios de historia/ramas/remotos ni avance al Prompt 011.

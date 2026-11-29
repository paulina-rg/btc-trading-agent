# Informe de entrega — Prompt 010

## Consolidación 010.2

**Prompts 010/010.1 y ADR-011 aprobados externamente**, por confirmación expresa de
la responsable el 29 de noviembre de 2026 (UTC−6). El fortalecimiento 010.1 conserva
su lugar como actualización del mismo ADR. Se autoriza un único commit local:
`feat(backend): integrate frozen LSTM ensemble forecasting`, sin push. El hash y
estado posterior se informan después de crearlo, fuera del propio commit.

Revisión independiente comunicada de ZIP 010.1: 111 archivos, CRC correcto y SHA-256
`125f7449696bee552c272912e177e41116d5b688bb8c582c05b979a7555cab7e`.
Respecto a ZIP 010: 102 idénticos, seis modificados, tres nuevos y ninguno eliminado.
Cinco originales y fixture idénticos al insumo aprobado; arquitectura, cargador,
inferencia, servicio, dependencias y evidencias históricas intactos. Ejecuciones
externas: 501 pruebas anteriores en 14.16 s y 12 nuevas compatibles en 7.05 s,
total 513; nueve comprobaciones directas SQLite adicionales satisfactorias, con
detección de diferencias de ensemble, semillas, versión, Prediction guardada y
velas faltantes/adicionales/volumen/OHLC. No ejecutó las 577 completas por diferencia
de Scikit-learn. Su entorno Python 3.13.5/Scikit-learn 1.8.0 se distingue del oficial.
Las tres ejecuciones de 577 en 010.1 corresponden exclusivamente a Windows oficial.

En esta consolidación se comprobó main y HEAD esperado
eccd7d8d7a813dbfb90962cddfe8bbebde438243, mensaje anterior
`feat(backend): integrate public MEXC market data`. Antes de editar documentos,
los 111 archivos coincidían byte por byte con ZIP 010.1 y no había otros archivos
versionables. Se actualizan exclusivamente los diez documentos autorizados.
Código, pruebas, requirements/configuración, artefactos, fixture, manifiesto y
evidencias se conservan sin cambios frente a la entrega aprobada.
Comparación final con ZIP 010.1: solo los diez documentos autorizados difieren;
los otros 101 miembros son idénticos byte por byte. Enlaces locales de los documentos
actualizados verificados sin destinos faltantes; revisión de rutas y patrones de
secretos sin hallazgos. git diff --check y diff frontend/áreas protegidas sin errores.

| Verificación local nueva 010.2 | Resultado real |
|---|---|
| Pytest completo Windows/Python 3.12.10 | 577 passed, 0 failed, 63.93 s |
| pip check | No broken requirements found |
| Ruff check backend | All checks passed |
| Ruff format --check backend | 55 files already formatted |
| Diagnóstico CPU offline, solo stdout | verified=true, salida 0 |
| Alembic check en base temporal migrada | No new upgrade operations detected |
| Integridad SQLite y FK | ok, foreign_keys=ON, foreign_key_check vacío |
| Correspondencia certificada / persistida | metadatos iguales; errores 0 en 3 semillas y ensemble |
| Prediction recuperada / velas | contrato íntegro / 21 contratos completos iguales |

Se conservaron visibles las advertencias HTTPX y Pydantic. Ninguna evidencia
aprobada se sobrescribió: el diagnóstico adicional se emitió solo en stdout.
No se instaló ni actualizó nada. Entorno: Python 3.12.10, torch 2.10.0+cpu,
NumPy 2.3.5, Scikit-learn 1.6.1, Joblib 1.5.3, SciPy 1.18.1 y threadpoolctl 3.8.0;
resto de transitivas exactas en requirements sin cambios. Versiones históricas
originales de PyTorch, NumPy y Joblib continúan sin confirmar.

Resultados Windows certificados, conservados: seed 101=0.002219266025349498,
202=0.0016888872487470508, 303=0.0015732805477455258,
ensemble=0.0018271446072806914. Error histórico del ensemble
7.761021447900973e-11, tolerancia absoluta 1e-8 y relativa 0. Tensor igual entre
rendimientos originales y MarketSnapshot. Los errores de correspondencia del
pronóstico persistido son 0; no son métricas de rentabilidad. Solo las evidencias
010.1 acreditan la correspondencia y comparación integral añadidas entonces.

Archivos de la consolidación documental: README.md, artifacts/README.md,
docs/architecture.md, docs/decisions.md, docs/development-status.md,
docs/local-development.md, docs/model-contract.md, docs/forecasting-integration.md,
docs/forecasting-010-review.md y docs/traceability.md. El commit incorpora además
la implementación aprobada 010/010.1: ocho módulos forecasting, cinco binarios,
manifiesto, fixture, tres archivos de pruebas forecasting, requirements científicos,
.env.example autorizado y cuatro evidencias JSON. Se preparan por rutas explícitas,
inspeccionando índice, diff, binarios y exclusiones antes del único commit.
El índice contiene 34 rutas explícitas; los cinco binarios y la fixture mantienen
sus SHA-256 exactos. Git aplica la normalización LF ya establecida en .gitattributes
a algunos textos CRLF (incluidos manifiesto y JSON diagnósticos); sus archivos de
trabajo permanecen byte por byte iguales a ZIP 010.1 y el contenido del índice
coincide tras esa normalización. No se modificaron atributos ni configuraciones.

Espacio inicial 010.2: C: 5203197952 bytes, D: 308389900288 bytes (DriveInfo).
Medición final y estado Git se informan tras el commit. No hay cambios a credenciales,
remotos, autoría o historia previa; backup/before-author-correction se conserva.
No se incluyen entornos, bases/WAL/SHM, cachés, wheels, temporales, secretos, .env
reales, CSV completo, históricos TE ni checkpoints con indicadores.

La siguiente etapa es Ollama local, sin instalarlo ni iniciar Prompt 011. Persisten
selección/evaluación LLM, JSON estructurado, herramientas de solo lectura,
autenticación gateway, ciclo/scheduler, reintentos/pausa/stop, reconciliación,
motor de riesgo y parámetros financieros definitivos, precisión/incrementos MEXC,
Paper Trading, dashboard, escenarios completos de fallo, evaluación independiente,
advertencias HTTPX/Pydantic y alineación @types/node. No hay agente completo,
entrenamiento, reajuste, TE, backtesting, consultas MEXC, trading o push.
Los apartados siguientes conservan antecedentes históricos sin cambiar sus resultados.

## Fortalecimiento 010.1

Corrección del 29 de noviembre de 2026 (UTC−6), autorizada exclusivamente para el
diagnóstico y regresiones. La revisión externa confirmó 108 archivos, CRC y hash
del ZIP 010; originales y fixture intactos; 75 archivos idénticos, 12 modificados,
21 nuevos y ninguno eliminado frente a 009.1. El working tree de inicio coincidía
byte por byte con los 108 miembros del ZIP 010, todavía sin commit.

El roundtrip anterior demostraba almacenamiento fiel de una tercera inferencia,
pero no su correspondencia con la predicción que superó la paridad. Tampoco el
conteo de velas detectaba cambios de contenido. Ahora la referencia certificada de
MarketSnapshot se pasa explícitamente a persistence_check; se mantiene la llamada
real a predict_and_save y se contrastan metadatos y cuatro resultados numéricos,
con tolerancia absoluta 1e-8 y relativa cero. UUID, instante y latencia no deben
ser idénticos entre inferencias; sí deben conservarse en el roundtrip completo.
Las 21 velas se comparan por identidad y contrato completo con Decimal exacto,
sin reparaciones ni registros adicionales. El informe conserva fallos parciales
y nunca marca verified si alguna comprobación falla.

Archivos modificados respecto a ZIP 010:

- backend/app/forecasting/diagnostics.py.
- docs/forecasting-integration.md.
- docs/forecasting-010-review.md.
- docs/development-status.md.
- docs/decisions.md.
- docs/traceability.md.

Archivos nuevos: `backend/tests/integration/test_forecasting_diagnostic_certification.py`,
`docs/evidence/forecasting-010.1-parity.json` y
`docs/evidence/forecasting-010.1-parity-optimized.json`.
Las 553 pruebas anteriores permanecen intactas; 24 regresiones nuevas verifican:
correspondencia válida; ensemble o semilla alterados incluso con ensemble igual;
versión/símbolo/fechas incompatibles; UUID, generación y latencia independientes;
límite absoluto sin tolerancia relativa; semillas completas; contratos de velas,
duplicados y Decimal equivalente; roundtrip manipulado; vela faltante/adicional;
volumen/OHLC alterados; verified=false y CLI=1 en los 11 escenarios negativos;
validaciones explícitas con `-O`. Los casos negativos usan servicios sintéticos y
bases migradas independientes, sin entrenamiento ni reajuste. Pruebas específicas:
24 passed, 0 failed, 50.53 s.

| Verificación 010.1, entorno Windows oficial | Resultado real |
|---|---|
| Pytest completo normal | 577 passed, 0 failed, 88.18 s |
| Pytest APP_ENV inicialmente inválido | 577 passed, 0 failed, 87.95 s |
| Pytest APP_API_PREFIX inicialmente inválido | 577 passed, 0 failed, 87.95 s |
| pip check | No broken requirements found |
| Ruff check backend | All checks passed |
| Ruff format --check backend | 55 files already formatted |
| Alembic check en ambos diagnósticos | No new upgrade operations detected |
| Integridad y claves foráneas | ok, foreign_keys=ON y foreign_key_check vacío |
| CLI normal / optimizada | verified=true, salida 0 en ambas |
| git diff --check / frontend | salida 0 / sin diferencias |

Las tres suites se ejecutaron en procesos independientes concurrentes; tiempos
observados, no benchmarks. Los 11 escenarios sintéticos negativos rechazan la
discrepancia y verifican salida 1 de la CLI; no hay fallback ni reparación.

La revisión externa ejecutó 501 pruebas anteriores en 14.38 s con Python 3.13.5 y
Scikit-learn 1.8.0; no ejecutó las 553 pruebas completas con las versiones oficiales.
Su inferencia separada sobre bytes verificados conservó advertencias de versión y
pasó la tolerancia original. [Entornos y predicciones externas](forecasting-integration.md#fortalecimiento-0101--29-de-noviembre-de-2026-utc6).
La arquitectura, artefactos, carga y transformaciones están aprobados por la
responsable según Prompt 010.1; ADR-011 continúa sujeto a aprobación externa.

Ambas nuevas evidencias tienen verified=true, notebook_parity_verified=true,
matches_certified=true y metadata_equal=true. Errores de correspondencia: 0 en
las tres semillas y ensemble. Roundtrip completo y 21 velas integrales iguales;
integrity_check=[ok], foreign_key_check vacío, cero registros operativos y Alembic
sin operaciones nuevas. Predicciones Windows: 101=0.002219266025349498,
202=0.0016888872487470508, 303=0.0015732805477455258,
ensemble=0.0018271446072806914; error histórico ensemble 7.761021447900973e-11.
Carga normal 12.295999797061086 ms, inferencias A/B 155/2 ms; con `-O`, carga
12.820599833503366 ms e inferencias 6/2 ms. No son benchmarks ni garantías de latencia.
No se sustituyeron ni se atribuyeron garantías nuevas a las evidencias 010 históricas.

Espacio inicial 010.1: C: 5131010048 bytes, D: 308395016192 bytes, medido con
DriveInfo. Sin instalaciones, actualizaciones, descargas ni consultas externas.
Se conservan advertencias HTTPX/Pydantic. Sin entrenamiento, reajuste, TE,
backtesting, trading, git add, commit, push ni Prompt 011. ZIP anterior conservado.
Verificación previa al empaquetado: C: 5133709312 bytes (4.781 GiB),
D: 308390268928 bytes (287.211 GiB). No quedaron bases de los diagnósticos.
Frente al ZIP 010: exactamente seis archivos modificados, tres añadidos y 102
miembros anteriores idénticos byte por byte, ninguno eliminado. Esto incluye
los cinco originales, fixture, manifiesto, cargador, arquitectura, transformaciones,
servicio, requirements, market, contratos, ORM/migraciones, frontend/salud,
las 553 pruebas previas y las cuatro evidencias históricas MEXC/LSTM.
Los hashes de checkpoints/escaladores y fixture siguen siendo los aprobados.
ZIP 010 conservado, SHA-256 `2a3218423d314f6dc0df6c88cbf596d230176fdb9ce8ee73c0c61b9ee0230dff`.

Git continúa en main, HEAD eccd7d8d7a813dbfb90962cddfe8bbebde438243. Se mantienen
sin preparar los cambios 010 y 010.1; no se tocaron índice, credenciales, historia,
remotos ni ramas, incluida backup/before-author-correction. Sin desviaciones de alcance;
la insuficiencia previa se corrige exclusivamente en el diagnóstico y nuevas pruebas.
Limitaciones: ventana histórica única, sin ciclo operativo; evidencia externa comunicada
con versiones diferentes; tiempos dependientes de carga. ADR-011 pendiente.

Nuevo paquete: `D:\GitHub\btc-trading-agent-review-010.1.zip`, 111 archivos versionables.
Se comprueban CRC y coincidencia byte por byte con el working tree y con todos los
originales protegidos del ZIP 010. Excluye entornos, bases, cachés, wheels, secretos,
.env reales, datasets completos y temporales. El SHA-256 se entrega fuera del ZIP
para evitar autorreferencia.
Los apartados siguientes son evidencia histórica 010, no resultados nuevos de 010.1.

Implementación realizada entre el 28 y el 29 de noviembre de 2026 (UTC−6),
sujeta a revisión externa. Sin aprobación automática de ADR-011 o etapas futuras.

Se integró el ensemble original con verificación previa de hashes, carga explícita
CPU reutilizable, transformaciones congeladas, paridad histórica por dos rutas y
persistencia Prediction fuera de la inferencia. [Diseño completo, hashes, versiones,
arquitectura y metadatos](forecasting-integration.md).

## Árbol real de la entrega nueva

```text
artifacts/lstm-v1/
  lstm1_seed_101.pt
  lstm1_seed_202.pt
  lstm1_seed_303.pt
  scaler_X_TR.joblib
  scaler_y_TR.joblib
  manifest.json
backend/app/forecasting/
  __init__.py
  config.py
  model.py
  artifacts.py
  inference.py
  service.py
  errors.py
  diagnostics.py
backend/tests/
  fixtures/lstm_parity_2026-11-18.json
  unit/test_forecasting.py
  integration/test_forecasting_persistence.py
docs/
  forecasting-integration.md
  forecasting-010-review.md
  evidence/forecasting-010-parity.json
  evidence/forecasting-010-parity-optimized.json
```

Archivos existentes modificados: `.env.example`, `README.md`, `artifacts/README.md`,
`backend/requirements.txt`, `docs/architecture.md`, `docs/decisions.md`,
`docs/development-status.md`, `docs/local-development.md`, `docs/model-contract.md`
y `docs/traceability.md`. No se modificaron otros archivos existentes.

## Resultados observados

| Comprobación | Resultado |
|---|---|
| Baseline desde backend | 501 passed, 0 failed, 24.62 s |
| Nuevas pruebas específicas | 52 passed, 0 failed, 27.17 s |
| Pytest completo normal | 553 passed, 0 failed, 33.89 s |
| Pytest APP_ENV inicialmente inválido | 553 passed, 0 failed, 33.71 s |
| Pytest APP_API_PREFIX inicialmente inválido | 553 passed, 0 failed, 33.70 s |
| pip check inicial y final | No broken requirements found |
| Ruff check backend | All checks passed |
| Ruff format --check backend | 54 files already formatted |
| Alembic check en SQLite desechable | No new upgrade operations detected |
| PRAGMA integrity_check | ok |
| PRAGMA foreign_key_check | vacío, foreign_keys=ON |
| Reapertura Prediction | contrato completo idéntico, consultas coinciden |
| Registros operativos en diagnóstico | 0 |
| Diagnóstico normal y Python -O | verified=true, salida 0 |
| git diff --check | salida 0 |
| git diff --exit-code frontend y áreas protegidas | salida 0 |

Las tres suites completas se ejecutaron en procesos independientes concurrentes;
los tiempos no son benchmarks de rendimiento. El diagnóstico usa bases temporales
aisladas en D: y las elimina al terminar. No quedan bases generadas de esta tarea.

Advertencia Starlette/TestClient sobre HTTPX visible, conservada sin instalar HTTPX2.
La prueba deliberada de snapshot mutable con fecha inválida produce una advertencia
Pydantic de serialización, también visible. No hubo advertencias de versión de
Scikit-learn al cargar los originales con 1.6.1.

| Pronóstico | Valor CPU real | Error absoluto contra original |
|---|---:|---:|
| Seed 101 | 0.002219266025349498 | 2.3283064365386963e-10 |
| Seed 202 | 0.0016888872487470508 | 0 |
| Seed 303 | 0.0015732805477455258 | 0 |
| Ensemble | 0.0018271446072806914 | 7.761021447900973e-11 |

Tolerancia absoluta 1e-8, relativa cero, por semilla y ensemble. No se modificó.
MarketSnapshot reconstruido desde 21 velas: rendimientos con diferencia máxima
1.693523793422358e-16, tensor float32 idéntico, pronósticos idénticos, cierre/SMA20
y fechas comprobados separadamente. Objetivo 2026-11-19. No se comparó con un
rendimiento objetivo real ni se calcularon MAE, RMSE o rentabilidad.

Evidencia normal registrada: carga 10.675099911168218 ms; inferencia 5 ms por la
ruta de rendimientos originales y 2 ms mediante MarketSnapshot. Con `-O`: carga
15.878699952736497 ms; inferencia 6/2 ms. Son observaciones reales, no garantías;
la medición de carga excluye imports y la latencia de inferencia excluye carga y SQLite.
La primera ejecución exploratoria midió carga 32.80679997988045 ms e inferencia 6/2 ms.
Los JSON guardados conservan instantes UTC reales, UUID, versiones y resultados.

## Entorno y conservación

`D:\GitHub\btc-trading-agent\.venv`, Python 3.12.10; paquetes en
`D:\GitHub\btc-trading-agent\.venv\Lib\site-packages`.
torch 2.10.0+cpu, NumPy 2.3.5, Scikit-learn 1.6.1, Joblib 1.5.3,
SciPy 1.18.1, threadpoolctl 3.8.0. CUDA no compilada (`None`) y no disponible (`False`).
Versiones transitivas exactas en requirements y manifiesto. Las 25 líneas de
requirements previas se conservaron, sin actualizar dependencias anteriores ni pip.

Los cinco SHA-256, tamaños y metadatos exactos están en el
[manifiesto](../artifacts/lstm-v1/manifest.json) y en
[integración](forecasting-integration.md#procedencia-e-integridad).
Los originales permanecen idénticos a los miembros del ZIP de insumos.
52 archivos protegidos no presentan diferencias de contenido frente al commit base.
Trece tienen representación CRLF previa en el working tree frente a LF del blob Git;
no se tocaron esos archivos ni se normalizaron. `git diff` confirma ausencia de cambios.
Frontend, contratos, market, ORM, migraciones, salud y evidencia MEXC conservados.
Sin dataset completo, secretos, wheels o bases en los archivos de entrega.

Espacio inicial medido con DriveInfo: C: 5022236672 bytes (4.677 GiB),
D: 309487112192 (288.232 GiB). Después de instalaciones: C: 4993327104,
D: 308432838656 bytes. Verificación previa al empaquetado: C: 4969390080
(4.628 GiB), D: 308395536384 (287.216 GiB). Mínimo 4 GiB siempre respetado en
las mediciones. Cachés/temporales de instalación exclusivamente en las rutas D:
autorizadas, variables solo por proceso. No se eliminaron archivos personales/cachés.

## Problemas y límites

La primera llamada Pytest desde la raíz falló en colección por no encontrar `app`;
se corrigió el directorio a backend y se verificó el baseline antes de implementar.
Get-CimInstance denegó acceso: DriveInfo proporcionó la medición alternativa.
La red restringida bloqueó la primera resolución; se repitió con acceso autorizado.
Una descarga de torch agotó el timeout; se reintentó a 120 s y se revisó la resolución
completa antes de instalar. Instalaciones finales sin incompatibilidades ni fallos.

Scikit-learn 1.6.1 es versión histórica confirmada; PyTorch, NumPy y Joblib originales
no confirmados. El CSV completo y su recuperación se conocen por el reporte de la
responsable; no se inspeccionaron localmente. Paridad de una ventana no demuestra
rendimiento financiero, toda la evaluación académica o un ciclo operativo integrado.
El servicio requiere inicialización explícita por el llamante; concurrencia y ciclo
de vida operativo definitivo quedan para su etapa. Pickle mantiene una frontera de
confianza, incluso con hashes aprobados. ADR-004/005 continúan pendientes.

## Git y paquete de revisión

Rama `main`, HEAD `eccd7d8d7a813dbfb90962cddfe8bbebde438243`, sin cambios de
credenciales, autoría, historia, ramas o remotos. `backup/before-author-correction`
no se modificó, eliminó ni publicó. Archivos existentes modificados y nuevos sin
preparar en el índice, disponibles para revisión; sin git add, commit o push.

Paquete: `D:\GitHub\btc-trading-agent-review-010.zip`. Incluye archivos versionables
pertinentes del repositorio, cinco binarios originales, manifiesto, fixture, módulo,
pruebas, requirements, documentación y evidencia. Excluye .git, .venv, node_modules,
dist, bases/WAL/SHM, cachés, wheels, .env reales, secretos, temporales, datasets e
históricos completos. Su integridad CRC y coincidencia byte por byte con el working
tree se comprueban después de crearlo; el hash del paquete se entrega fuera del ZIP
para evitar autorreferencia.

Se confirma expresamente: sin entrenamiento, reajuste de escaladores, evaluación TE,
backtesting, trading, nuevas consultas MEXC, Ollama, autenticación, scheduler, riesgo
operativo, Paper Trading, carteras, commit, push ni avance al Prompt 011.

# Estado de desarrollo

- Revisión documental del contexto aportado completada; PDF académico no inspeccionado directamente.
- Prompt 001 completado según estado comunicado.
- Prompt 002 completado satisfactoriamente con el mínimo actualizado de 5 GiB en C:, autorizado expresamente por la responsable; sustituye la observación basada en 10 GiB.
- Prompt 003 completado y revisado externamente mediante inspección de los 15 archivos del ZIP, según auditoría proporcionada: archivos revisados, enlaces relativos comprobados, reglas de exclusión verificadas y git diff --check sin errores. Diagramas Mermaid revisados estáticamente; sin validación automática ni instalación de herramientas.
- Inicialización del frontend completada: Prompt 005 aprobado mediante revisión técnica externa, confirmada por la responsable en Prompt 005.1. Backend inicial y entorno virtual implementados posteriormente en Prompt 006; agente pendiente. Dashboard financiero definitivo, API, autenticación y controles aún no implementados.
- Artefactos definitivos, evidencia Avance 5 y entrenamiento previo NVIDIA T4 pendientes de verificar/incorporar.
- Ollama, selección del LLM, dependencias financieras del backend, pruebas funcionales del agente, nueve escenarios, 20 ciclos y evaluación pendientes. Dependencias y comprobaciones de la base frontend realizadas en Prompt 005. Sin resultados financieros.

## Roadmap aprobado

1. Estructura del repositorio.
2. Consolidación Git y GitHub.
3. Inicialización frontend — completada y aprobada en Prompt 005.1.
4. Inicialización backend — implementada en Prompt 006; arquitectura e implementación aprobadas técnicamente según confirmación de la responsable en Prompt 006.1.
5. Contratos de API y modelos de datos — aprobados y consolidados en Prompt 007.2.
6. Persistencia SQLite.
7. Integración MEXC.
8. Integración LSTM.
9. Ollama local.
10. Autenticación.
11. Ciclo del agente.
12. Riesgo y Paper Trading.
13. Dashboard.
14. Pruebas de errores y persistencia.
15. Evaluación y documentación final.

No avanzar sin autorización ni aprobar parámetros pendientes.

## Verificación documental

La auditoría aportada reportó 5.56 GiB libres en C:. Get-PSDrive devolvió cero para C: y D: en esta sesión; no se considera una medición fiable. Volver a medir antes de instalaciones futuras. No hubo instalaciones ni descargas.

- Prompt 003.1 completado: correcciones documentales verificadas; 20 subcriterios suman 100 puntos, matriz con criterios específicos, roadmaps coincidentes, enlaces internos y exclusiones comprobados, revisión de patrones de secretos y git diff --check sin errores. Mermaid revisado estáticamente, sin validador automático. Esta verificación no constituye aprobación académica.

- Prompt 004: revisión documental externa del ZIP de Prompt 003.1 aprobada según comunicación de la responsable. Título formal y referencias de las secciones 14–16 confirmados por esa revisión externa; Codex no inspeccionó directamente el PDF. Ajustes documentales de referencias, comparación equitativa y criterios de aceptación incorporados. Consolidación Git/GitHub reportada posteriormente como publicada mediante GitHub Desktop; al iniciar Prompt 005 se verificó `main` limpio en `cdd2d8fe23a72219f7a5c69d5b550f42327f0b4c`. La autorización de Prompt 005 llegó en la solicitud actual.

## Prompt 005 — Base del frontend (2026-11-28)

Autorizado y limitado a React, TypeScript, Vite, CSS y ESLint. Plantilla oficial `create-vite@9.4.0`, `react-ts --eslint --no-devtools --no-immediate --no-interactive`; opciones consultadas mediante `--help`. Sin React Compiler ni complementos experimentales. Nombre de paquete `btcusdt-ai-trading-agent-frontend`, privado y lockfile conservado. TypeScript estricto en aplicación y configuración Vite. Servidores dev y preview limitados a localhost, puertos estrictos 5173 y 4173.

Pantalla inicial responsive, oscura, en español y sin recursos remotos. Identifica BTCUSDT / MEXC Spot, Paper Trading, desarrollo inicial y backend sin integrar. Separa presentación general y lista de componentes previstos. Sin valores financieros, predicciones, gráficos o conexiones ficticias ni controles de agente.

### Evidencia de comprobaciones

- Entorno: Node.js 24.22.1, npm.cmd 11.6.2; ruta y commit de referencia comprobados, rama `main` y estado inicial limpio.
- Registro npm: create-vite 9.4.0 y Vite 8.4.0 declaran Node `^20.19.0 || >=22.12.0`, compatible con el entorno.
- Variables efectivas verificadas antes de descargas: caché `D:\AI-Dev\cache\npm`, TEMP y TMP `D:\AI-Dev\temp`. Asignadas de nuevo en cada proceso npm, sin configuración global.
- `npm.cmd install --no-fund --fetch-retries=0 --fetch-timeout=30000`: código 0, 162 paquetes añadidos, 163 auditados y 0 vulnerabilidades reportadas en ese momento. No se hizo una segunda instalación.
- `npm.cmd run lint`: código 0.
- `npm.cmd run typecheck`: código 0; ejecuta `tsc -b --pretty false` sobre ambos proyectos.
- `npm.cmd run build`: código 0; Vite 8.4.0, 18 módulos transformados; genera `dist/index.html`, CSS y JavaScript.
- `npm.cmd ls --depth=0`: código 0, sin dependencias faltantes o inválidas.
- Versiones directas resueltas: React y React DOM 19.3.1; Vite 8.4.0; TypeScript 6.0.3; ESLint 10.16.0; @vitejs/plugin-react 6.3.0; @eslint/js 10.0.1; @types/node 26.6.11; @types/react 19.3.3; @types/react-dom 19.3.0; eslint-plugin-react-hooks 7.1.1; eslint-plugin-react-refresh 0.5.8; globals 17.14.0; typescript-eslint 8.74.0. Versiones exactas e integridad en package-lock.json.
- `npm.cmd run dev`: Vite listo en 237 ms, http://localhost:5173. HTTP 200 en `/`, entrada TSX, App, componente y ambos CSS. Inspección de socket con CIM: escucha solo en `::1:5173`.
- Servidor temporal detenido: Ctrl+C no lo cerró y Stop-Process falló; se identificó la línea de comandos y se terminó exclusivamente el PID 36512 de Vite con taskkill. Sin escucha posterior en 5173 y HTTP dejó de responder.
- `node_modules/` y `dist/` excluidos por Git y sin archivos rastreados; `package-lock.json` no ignorado. Revisión de fuentes sin secretos ni rutas personales innecesarias.
- `git diff --check`: sin errores. Estado esperado de entrega: tres documentos modificados y `frontend/` nuevo, sin staging. Sin commit ni push.

### Almacenamiento e incidencias

Mínimo para esta tarea: **4 GiB en C:** por instrucción expresa de Prompt 005, prevaleciendo sobre los 5 GiB documentados anteriormente; no se modificó ADR-006. Medición inicial CIM con permisos ampliados: C: 4,980,678,656 bytes (4.639 GiB), D: 310,730,358,784 bytes (289.390 GiB). La consulta CIM dentro del sandbox falló por acceso denegado; .NET DriveInfo produjo después mediciones válidas y coherentes. Tras descargar el generador: C: 4,978,626,560 bytes, D: 310,686,564,352 bytes. Después de instalar: C: 4,978,913,280 bytes (4.637 GiB), D: 310,243,389,440 bytes (288.937 GiB). No se eliminaron archivos para liberar espacio.

Las consultas npm iniciales dentro del sandbox fallaron por EACCES; se resolvieron con permisos ampliados para registro, generación e instalación. Get-NetTCPConnection también requirió permisos ampliados. No se cambiaron credenciales ni configuraciones globales.

### Límites y trazabilidad

La evidencia cubre únicamente la base de UI de RF-19 y RUB-01.3; no acredita sus funciones finales ni puntaje académico. La revisión visual quedó pendiente al entregar Prompt 005; fue realizada y confirmada posteriormente por la responsable en Prompt 005.1, como se registra a continuación. HTTP correcto y compilación por sí solos no demuestran renderizado completo. `npm ci` está documentado, pero no se ejecutó una reinstalación adicional. Sin backend, API, clientes HTTP, autenticación, integración MEXC/Ollama/LSTM, trading ni resultados financieros. No se inició Prompt 006.

## Prompt 005.1 — Aprobación y consolidación (2026-11-28)

La responsable comunicó la conclusión satisfactoria de la revisión técnica externa y aprobó el código fuente de Prompt 005. Confirmó personalmente renderizado correcto en navegador, diseño responsive correcto, ausencia de desplazamiento horizontal innecesario y funcionamiento de las comprobaciones manuales de accesibilidad solicitadas. La inicialización del frontend está completada; estas verificaciones manuales se atribuyen a la responsable, no a Codex.

El mínimo operativo de **4 GiB libres en C:** queda autorizado de forma general y permanente, sustituyendo los 5 GiB anteriores. AGENTS.md, ADR-006 y desarrollo local reflejan el cambio, conservando las mediciones históricas y las precauciones de almacenamiento.

Deuda técnica menor: futura alineación de `@types/node` 26.6.11 con Node.js 24.22.1, en una etapa autorizada. No se modifican dependencias, lockfile ni interfaz aprobada durante esta consolidación.

Prompt 005.1 autoriza preparar explícitamente y crear un commit local exclusivamente del frontend y documentación aprobados, con mensaje `feat(frontend): initialize React and TypeScript application`. La publicación corresponde a la responsable mediante GitHub Desktop; Codex no ejecuta push ni modifica credenciales o configuraciones globales.

La aprobación de esta base no completa los requisitos del dashboard financiero definitivo ni acredita puntaje académico. Sin backend, API, integración MEXC/Ollama, .venv ni resultados financieros. Siguiente etapa: inicialización del backend; no se inicia Prompt 006 sin nueva autorización.

## Prompt 006 — Backend inicial (2026-11-28)

Autorizado por solicitud expresa. Base modular FastAPI con Python 3.12.10, Pydantic Settings sin lectura implícita de `.env`, endpoint público local `GET /api/v1/health` y OpenAPI. 16 pruebas aprobadas, Ruff check y formato correctos, pip check sin conflictos. HTTP real 200 en salud, docs, redoc y OpenAPI; escucha verificada solo en 127.0.0.1:8000 y proceso de prueba cerrado. Dependencias directas y transitivas fijadas en dos requirements, sin actualizar pip ni instalar componentes financieros. [Informe completo, árbol, versiones, incidencias y almacenamiento](backend-006-review.md).

Inicio limpio en `main`, HEAD `aae47da78a8a307ba99a5b9983349fad5a655375`; cuatro commits, sin rebase activo. Referencia documental corregida: `24f8e8f` (documentación) y `aae47da` (frontend), tras corrección de autoría realizada por la responsable. Los hashes anteriores se conservan como evidencia histórica. Sin cambios en historia, autoría, credenciales ni rama de respaldo. Frontend intacto; sin staging, commit ni push. RF-20 cuenta solo con evidencia parcial; no se aprueban pendientes ni se inicia Prompt 007.

## Prompt 006.1 — Correcciones y consolidación (2026-11-28)

La responsable confirmó que la revisión técnica externa de los 46 archivos del ZIP de Prompt 006 concluyó satisfactoriamente y aprobó la arquitectura e implementación inicial del backend. La comparación externa de los 14 archivos del frontend encontró nueve idénticos byte por byte y cinco con diferencias exclusivamente LF/CRLF; no hubo cambios de contenido. Esta evidencia se atribuye a la revisión externa, no a una nueva comparación independiente de Codex. La aprobación no comprende integración frontend/backend, API financiera ni funcionalidades futuras; RF-20 sigue parcial.

Se difirieron los imports de `app.main` en la fixture de cliente y la prueba de aplicaciones independientes para evitar crear la aplicación durante la recopilación antes de limpiar `APP_*`. La fixture de cliente depende explícitamente del aislamiento. Producción no cambió: se sigue rechazando configuración inválida. En test_config.py la sobrescritura se compara mediante un diccionario explícito de campos y valores, sin depender del orden. Se conservan todas las pruebas existentes.

Verificaciones reales: Python virtual 3.12.10 en `.venv/Scripts/python.exe`; pip check sin conflictos; Pytest normal **16 passed, 1 warning (0.17 s)**; con `APP_ENV=invalid` inicial **16 passed, 1 warning (0.16 s)**; con `APP_API_PREFIX=invalid` inicial **16 passed, 1 warning (0.17 s)**. Las variables inválidas se pasaron mediante copias del entorno a procesos hijos, sin modificar el original. Imports de producción en otros procesos con cada variable inválida fallaron con ValidationError, como corresponde. Ruff check y Ruff format --check correctos (13 archivos). Requirements de ejecución y desarrollo idénticos byte por byte a sus originales del ZIP de Prompt 006; sin instalaciones ni actualizaciones.

Deuda técnica vigente:

- TestClient emite `StarletteDeprecationWarning` por el uso de HTTPX en favor de HTTPX2. Advertencia visible en las tres ejecuciones; no se oculta ni filtra. Pendiente evaluar compatibilidad de la infraestructura de pruebas en una etapa autorizada. No instalar HTTPX2 ni actualizar paquetes en esta tarea.
- Se mantiene la alineación pendiente de `@types/node` 26.6.11 con Node.js 24.22.1. Sin cambios en el frontend ni su lockfile.

AGENTS.md y desarrollo local reflejan la política vigente: publicación de la responsable mediante terminal o GitHub Desktop, operaciones Git de Codex solo autorizadas y rama de respaldo protegida. Los registros de prompts anteriores conservan su carácter histórico.

Consolidación autorizada únicamente tras comprobaciones satisfactorias: archivos explícitos de backend, configuración y documentación de Prompt 006 y sus correcciones; mensaje `feat(backend): initialize FastAPI application and health endpoint`. Sin push, cambios de credenciales, autoría ni historia previa. No se inicia Prompt 007. [Detalle y verificaciones](backend-006-review.md#prompt-0061--correcciones-verificadas).

## Prompt 007 — Contratos de API y datos (2026-11-28)

Autorizado por prompt adjunto de la responsable. Inicio limpio en `main`, commit
`9eca780772ec3c9c611612830519e2f4d3919a7d`, sin rebase activo. `.venv` existente con
Python 3.12.10; pip check inicial correcto y 16 pruebas iniciales aprobadas (0.15 s).
No se instalaron ni actualizaron paquetes.

Implementados MarketCandle, MarketSnapshot, Prediction, SeedPredictions, LLMProposal,
RiskValidation, AgentDecision, PaperOrder, Portfolio, EquitySnapshot, AgentRun, AgentState
y ErrorEvent. Enumeraciones compartidas en common.py y EventCode en events.py.
[Catálogo de datos, campos e invariantes](data-contracts.md) y
[catálogo API previsto](api-contracts.md). El diseño implementado está sujeto a revisión
externa. No se aprobaron límites financieros ni se implementó una máquina de estados.

### Archivos de esta etapa

```text
README.md                                      modificado
backend/app/schemas/
  common.py                                    nuevo
  market.py                                    nuevo
  prediction.py                                nuevo
  decision.py                                  nuevo
  trading.py                                   nuevo
  portfolio.py                                 nuevo
  agent.py                                     nuevo
  events.py                                    nuevo
backend/tests/unit/test_contracts.py            nuevo
docs/
  api-contracts.md                             nuevo
  data-contracts.md                            nuevo
  architecture.md                              modificado
  decisions.md                                 modificado
  development-status.md                        modificado
  traceability.md                              modificado
```

### Evidencia final

- Pytest completo: **141 passed, 1 warning**, 0.39 s; incluye las 16 pruebas originales
  y 125 casos nuevos exclusivamente sintéticos, sin TE ni resultados de evaluación.
- APP_ENV=invalid inicial: **141 passed, 1 warning**, 0.37 s.
- APP_API_PREFIX=invalid inicial: **141 passed, 1 warning**, 0.37 s.
  Se usaron entornos copiados en procesos hijos, sin alterar configuración global.
- La advertencia conocida StarletteDeprecationWarning sobre HTTPX permanece visible
  en las tres ejecuciones; no se filtró ni se instaló HTTPX2.
- pip check: `No broken requirements found.`
- Ruff check correcto y Ruff format --check correcto: 22 archivos.
- Los 13 modelos nuevos generan JSON Schema de entrada/salida y pasan roundtrip JSON;
  imports conjuntos sin ciclos. Decimal exacto serializado como cadena, sin conversión a float.
- Frontend, requirements, contrato de salud y pruebas originales permanecen intactos.
- Git sin staging, commit ni push; rama de respaldo e historia sin modificaciones.

### Límites, decisiones y revisión

Pendientes validaciones de continuidad/cierre real, antigüedad con reloj explícito,
procedencia/agregación del modelo, contexto del orquestador, saldos, exposición, pérdida,
redondeos y precisión, conciliación de patrimonio/costos, existencia de referencias,
transacciones, idempotencia persistente y sanitización de texto libre. Las comprobaciones
actuales son estructurales. Capital 50,000 USDT y comisión 0% se conservan como requisitos
de servicios futuros; no hay inicialización de cartera ni parámetros financieros por defecto.

Se ajusta la estructura orientativa únicamente con SeedPredictions, Strategy y EventCode
para tipar metadatos, estrategias y eventos. No se implementan envoltorios de solicitudes
sin servicios: se documentan como pendientes. No representa avance al Prompt 008.
Sin endpoints nuevos, ORM, conexión MEXC, carga de checkpoints, Ollama, autenticación,
riesgo operativo ni Paper Trading. Sin cambios a frontend, .venv o decisiones congeladas.
ZIP de revisión solicitado: `D:\GitHub\btc-trading-agent-review-007.zip`, con archivos
versionables y comprobación de integridad/contenido; excluye Git, entornos, dependencias,
cachés, secretos, generados y temporales. La autorización del prompt incluye esta salida
fuera del directorio del repositorio.

## Prompt 007.1 — Fortalecimiento de contratos (2026-11-28)

Autorizado mediante prompt adjunto. Revisión técnica externa comunicada: ZIP 007 con
57 archivos íntegros, 13 modelos, arquitectura aceptada y 141 pruebas aprobadas también
en entorno independiente con dependencias distintas. Esa evidencia se atribuye a la
revisión externa. Se conserva el estado pendiente de parámetros financieros.

Inicio en main, HEAD `9eca780772ec3c9c611612830519e2f4d3919a7d`, sin rebase activo;
los cambios sin consolidar del Prompt 007 estaban presentes y se conservaron.

Archivos corregidos respecto al ZIP 007:

- backend/app/schemas/common.py: Instant valida tipos/formato antes de coerción.
- backend/app/schemas/decision.py: rechazo financiero coherente, códigos no blancos,
  default_factory, reconstrucción Python/date y comparación temporal según modo.
- backend/app/schemas/agent.py: contexto obligatorio de COMPLETED y RUNNING.
- backend/app/schemas/portfolio.py: disponibilidad de patrimonio, coherencia sin BTC,
  equity_snapshot_id obligatorio y comparación temporal según modo.
- backend/tests/unit/test_contracts.py: fixtures adaptados, reconstrucción Python para
  todos los modelos y 47 casos nuevos de regresión; se conservan los 141 anteriores.
- docs/data-contracts.md y docs/api-contracts.md: invariantes, relojes, UTF-8 corregido,
  limitaciones JSON Schema, claves duplicadas y desempate por equity_snapshot_id.
- docs/decisions.md, docs/traceability.md y docs/development-status.md: trazabilidad.

Resultados finales reales:

| Verificación | Resultado |
|---|---|
| Pytest completo | 188 passed, 1 warning; 0.56 s |
| APP_ENV=invalid inicial | 188 passed, 1 warning; 0.41 s |
| APP_API_PREFIX=invalid inicial | 188 passed, 1 warning; 0.49 s |
| pip check | No broken requirements found. |
| Ruff check | All checks passed! |
| Ruff format --check | 22 files already formatted |
| git diff --check | Correcto; avisos Git de normalización CRLF/LF visibles |
| Frontend, requirements y salud frente a HEAD | Sin diferencias |

Las variables inválidas se suministraron a procesos hijos mediante copias del entorno.
Advertencia conocida de HTTPX/Starlette visible en las tres ejecuciones, sin filtros.
Los modelos generan JSON Schema de entrada/salida, se reconstruyen desde JSON y
model_dump y se importan juntos sin ciclos. Los casos nuevos comprueban rechazos,
contexto de ciclo/estado, tipos temporales explícitos, UTC, propuestas anidadas,
patrimonio condicional, UUID obligatorio y distinción de relojes Live/Replay.

Limitaciones: no se implementa detección de claves duplicadas en gateway, ni existencia
de referencias en persistencia, reconciliación con posición valorada, redondeos o motor
financiero. JSON Schema no cubre todas las validaciones personalizadas. Diseño sujeto a
revisión externa. Sin desviaciones funcionales del alcance autorizado.

No se instalaron paquetes ni se modificaron frontend, requirements o salud. Sin SQLite,
ORM, autenticación, servicios externos, modelos, TE, cálculos financieros operativos,
trading ni cambios de parámetros. Sin staging, commit, push o avance al Prompt 008;
historia y rama de respaldo intactas. README y arquitectura conservan los cambios 007,
sin modificaciones adicionales en 007.1.

Entrega solicitada: `D:\GitHub\btc-trading-agent-review-007.1.zip`, archivos versionables
actualizados; integridad ZIP y coincidencia byte por byte verificadas al empaquetar.

## Prompt 007.2 — Aprobación y consolidación (2026-11-28)

La responsable confirmó revisión técnica externa satisfactoria de Prompts 007/007.1:
57 archivos revisados, ZIP íntegro, 13 modelos con JSON Schema, 188 pruebas aprobadas
en ejecución normal, con APP_ENV inválido inicial y con APP_API_PREFIX inválido inicial.
Esas pruebas independientes emplearon versiones distintas al entorno Windows oficial;
no se atribuyen a una nueva ejecución local ni justifican cambiar dependencias.
Contratos Pydantic y enumeraciones consolidados; diseño inicial del catálogo API aprobado.
ADR-008 queda aprobado para esta etapa y el fortalecimiento 007.1 es su actualización.
Las rutas financieras continúan pendientes de implementación.

Antes de editar: main en `9eca780772ec3c9c611612830519e2f4d3919a7d`, sin rebase activo.
Los 57 archivos versionables coincidían byte por byte con el ZIP 007.1 aprobado, sin
cambios ajenos. Los esquemas y pruebas se conservaron íntegros. En esta consolidación
solo se actualizaron README, arquitectura, decisiones, contratos de datos/API, estado
y trazabilidad; se corrigió el encabezado UTF-8 de relojes.

Verificación local Windows oficial: Python 3.12.10; Pytest completo **188 passed,
1 warning, 0.52 s**. La advertencia HTTPX/Starlette permanece visible. pip check:
`No broken requirements found.`; Ruff check correcto; Ruff format --check correcto
(22 archivos). git diff --check correcto; frontend, requirements y salud sin diferencias.
Los enlaces locales y patrones de claves privadas/tokens se revisaron sin hallazgos.
La generación de JSON Schema y reconstrucción de contratos están cubiertas por pruebas.

Se autoriza preparar explícitamente ocho módulos nuevos de schemas, test_contracts.py
y los siete documentos indicados, e inspeccionar el índice antes del commit local
`feat(backend): define validated data and API contracts`. La responsable realizará
la publicación; no se autoriza push ni modificación de historia o rama de respaldo.

Pendientes conservados: integridad referencial; consistencia de decisiones, ciclos y
órdenes persistidas; idempotencia persistente; reconciliación monetaria y de patrimonio;
normalización de datos externos; detección de claves JSON duplicadas en gateway LLM;
sanitización de errores/texto libre; advertencia HTTPX; alineación de @types/node;
recuperación y verificación de artefactos originales del LSTM. Sin implementarlos.
No se aprueban parámetros financieros ni se instalan/actualizan dependencias.
Siguiente etapa: persistencia SQLite; no se inicia Prompt 008 en esta consolidación.

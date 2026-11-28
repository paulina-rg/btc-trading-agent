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
5. Contratos de API y modelos de datos.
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

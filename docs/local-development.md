# Desarrollo local

## 017.A - CLI offline sin instalaciones

Usar Python 3.12.10 existente desde backend: ..\.venv\Scripts\python.exe -m app.replay.cli validate-config y create-synthetic. Los comandos run-synthetic, resume-synthetic, inspect, reconcile y export aceptan un UUID experimental; nunca rutas de dataset o base operativa. Temporales y resultados permanecen en D:. [Comandos completos](replay.md).

## Consolidación 016.2 — Verificación sin activar la composición operativa

ADR-018 aprobada externamente; se conservan los comandos deliberados documentados en
[dashboard](dashboard.md). En 016.2 no se ejecuta start-live-paper-backend.ps1, LiveDatabase,
MEXC, Ollama ni otro ciclo contra la cartera privada. Python 3.12.10 de .venv y npm.cmd
existentes, sin instalaciones; temporales y SQLite aislado en D:, C mínimo 4 GiB.
Se repiten full de 1699, seis bloques -O, frontend de 47/typecheck/lint/build, Ruff/pip/Alembic y
congelados. Los recorridos CDP previos se conservan por igualdad de fuentes, pruebas y
capturas con el ZIP aprobado; no se vuelven a declarar como ejecución nueva.
La utilidad existente scripts/verify-llm-git-reproducibility.py certifica una copia aislada
del índice bajo .cache en D:, sin iniciar Ollama ni modificar el índice. No realizar push.

[Informe de consolidación](dashboard-016.2-review.md). Las entradas siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


## 016 — Inicio completo y pruebas controladas

Sin instalar paquetes: Ollama mediante scripts/start-ollama.ps1, backend deliberado mediante scripts/start-live-paper-backend.ps1, frontend con npm.cmd run dev en frontend. El launcher nuevo usa create_live_app --factory, loopback, un worker, sin reload/proxy headers/access logs, y solicita secretos de forma segura. Arranca STOPPED; START es una acción humana autenticada. No se ejecuta este launcher operativo durante 016. [Comandos, cierre y reproducción controlada](dashboard.md). El launcher diagnóstico 012 permanece intacto.


## Consolidación 015.B.3 — ADR-017 aprobada externamente

Consolidación aprobada de 015.B: la composición específica y verificaciones habilitan Live Paper sin alterar flags diagnósticos históricos. La línea base administrativa usa START con renovación, cookie/CSRF y modelo local previamente gestionado por mecanismos aprobados. En 015.B.3 no se inicia ningún servicio ni se repite el ciclo. Siguiente etapa 016 pendiente de autorización; no hay cambios de frontend, proxy, dependencias o configuración global.

[Informe de consolidación](agent-015b.3-review.md). Las secciones siguientes conservan antecedentes históricos; sus estados pendientes no sustituyen esta aprobación.


## Continuación 015.B.2

La composición deliberada create_live_app sigue requiriendo autenticación y arranca STOPPED. Con dependencias ya gestionadas por sus mecanismos aprobados, el administrador usa login y POST /api/v1/agent/start con cookie, CSRF, Origin y {}. START prepara automáticamente; tras PAUSE prolongada se usa la misma ruta. Si Ollama está ausente devuelve 503, sin iniciarlo. No hace falta invocar preflight desde Python. Este flujo se prueba offline en 015.B.2: no se repite el ciclo operativo aceptado. El backend normal app.main conserva su modo no operativo.

[Informe y evidencia](agent-015b.2-review.md). Las secciones siguientes conservan los antecedentes.


## 015.B — comprobación acotada

Usar exclusivamente .venv con Python 3.12.10, sin instalar paquetes ni descargar modelos. Con TEMP/TMP, PIP_CACHE_DIR y TORCH_HOME en D:, ejecutar primero `.\.venv\Scripts\python.exe scripts/verify-agent-015b.py`. Solo con fuentes idénticas y verificación satisfactoria, el comprobador autorizado `scripts/check-agent-015b.py` realiza preflight, como máximo un ciclo, controles, recuperación y cierre. Revisar [informe](agent-015b-review.md) antes de repetirlo; no dejar ejecución desatendida. No cambiar políticas globales.

## Actualización 015.A — integración controlada

Para reproducir verificación 015.A usar .venv/Scripts/python.exe scripts/verify-agent-015a.py, sin instalaciones. Temporales y bases aisladas quedan en .cache en D:. No iniciar MEXC/Ollama ni agente real. Generar ejemplos con scripts/agent-015a-evidence.py solo si no existen sus archivos de evidencia.

[Diseño, contratos y límites](agent-orchestration.md) — [Informe y verificaciones](agent-015a-review.md).


## Consolidación 012.2 — alternativa local comprobada por la responsable

ADR-013 aprobado en el alcance local actual. La responsable comunicó 9/9 pruebas
Chrome satisfactorias; no son pruebas visuales de Codex. Ante dificultad de entrada
manual en el lanzador, generó dos códigos mediante secrets.token_urlsafe(32), los
asignó al entorno del proceso y trasladó temporalmente el administrativo mediante
Set-Clipboard. Se documenta esa alternativa sin conservar los valores utilizados.
No se debilita el formato ni se modifica el lanzador aprobado.

En una terminal PowerShell dedicada, desde la raíz, con el puerto 8000 libre:

```powershell
try {
    $env:ADMIN_AUTH_SECRET = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo generar el código administrativo.' }
    $env:LLM_GATEWAY_API_KEY = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo generar la clave del gateway.' }
    $env:AUTH_ENABLED = 'true'
    Set-Clipboard -Value $env:ADMIN_AUTH_SECRET
    .\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers --no-access-log
} finally {
    try { Set-Clipboard -Value '' }
    finally {
        Remove-Item Env:ADMIN_AUTH_SECRET,Env:LLM_GATEWAY_API_KEY,Env:AUTH_ENABLED -ErrorAction SilentlyContinue
    }
}
```

Pegar el código administrativo en el campo enmascarado del navegador; no imprimir
ni enviar valores al chat, Git, logs o archivos. Limpiar el portapapeles inmediatamente
después de pegar, desde otra terminal con `Set-Clipboard -Value ''`; el finally
repite la limpieza al detener el servidor propio con Ctrl+C y retira variables
solo del proceso. Si se usó historial de portapapeles, retirar también la entrada
desde su interfaz; la aplicación no puede garantizar limpieza de gestores externos.
No establecer variables persistentes/globales ni cambiar políticas PowerShell.
No reproducir estos comandos sobre procesos ajenos ya activos; usar el servidor
propio y cerrar la terminal dedicada al terminar.

012 consolidada; 013 motor de riesgo pendiente de autorización. Concurrencia
interactiva avanzada, red lenta y recuento Network pendientes de 018; favicon de
016. [Aceptación y límites](security-012.2-review.md).

## Autenticación local — Prompt 012

Usar entorno y node_modules existentes, sin instalar/actualizar dependencias.
Iniciar backend con `& .\scripts\start-secure-backend.ps1`; no se guarda ni imprime
la credencial. Generación local, alternativa manual y retirada de variables en
[security.md](security.md#configuración-y-credenciales). Vite desde frontend con
`npm.cmd run dev`, abrir http://127.0.0.1:5173. Un worker, loopback estricto,
sin proxy headers ni access log. No iniciar Ollama. Autenticación desactivada
por defecto; `.env.example` no se carga automáticamente. Preview local en 4173.
Nunca introducir credenciales reales en Swagger/ReDoc; deshabilitados al activar
auth. Reiniciar servidor invalida sesiones. Verificador HTTP reproducible:
`.\.venv\Scripts\python.exe scripts/verify-security-012.py`; requiere puertos
8000/5173 libres y 11434 detenido, usa fixtures públicos sintéticos y detiene sus
propios procesos. No es prueba visual ni inferencia real. [Informe](security-012-review.md).

## Consolidación 011.8 — reproducción offline desde Git

Componente seleccionado arquitectónicamente: Qwen3 2048 grounded-v1; únicamente
diagnóstico, sin autorización operativa. El perfil 011.7 congelado no cambia sus
indicadores históricos. Esta consolidación **no arranca Ollama ni repite inferencias**.

Las evidencias y fuentes vinculadas por SHA conservan bytes con reglas exactas
`/ruta -text !eol` en .gitattributes, sin desactivar normalización global ni tocar
reglas LSTM. No ejecutar renormalización indiscriminada. La utilidad aislada
`scripts/verify-llm-git-reproducibility.py` recupera el índice en un directorio
nuevo bajo D: y ejecuta los tres evaluadores con el intérprete .venv existente,
sin copiar el entorno o instalar dependencias. Véase [certificación](llm-011.8-review.md).
Los comandos de inferencia antiguos siguientes son antecedentes reproducibles,
no una instrucción de arrancar servidor durante 011.8.

## Ollama explícito — Prompt 011

CLI independiente oficial en D:, sin PATH global ni servicio automático. Iniciar
desde raíz con `& .\scripts\start-ollama.ps1`; comprobar PID, loopback y log cloud.
Parar exclusivamente el proceso propio con `& .\scripts\stop-ollama.ps1` después de
liberar el modelo mediante CLI local. No se requiere SDK ni nuevas dependencias.
Identidad fija en `config/llm.json`; no se actualiza automáticamente el digest.
Desde backend: `..\.venv\Scripts\python.exe -m app.llm.diagnostics --output ../docs/evidence/llm-011-quality.json`
solo por invocación voluntaria y con servidor preparado. No sobrescribir evidencias
históricas al repetir: elegir otro nombre. Suite Pytest offline, sin servidor requerido.
[Rutas, variables de proceso, alternativa manual y límites](llm-integration.md).
No cambiar política PowerShell, firewall, credenciales ni configuración global.

## Consolidación 010.2

Integración 010/010.1 y ADR-011 aprobados externamente. Entorno oficial conservado:
Python 3.12.10, torch 2.10.0+cpu, NumPy 2.3.5, Scikit-learn 1.6.1, Joblib 1.5.3,
SciPy 1.18.1 y threadpoolctl 3.8.0; resto de versiones exactas en requirements.
577 pruebas Windows verificadas en tres modos. No confundir con las 513 pruebas
compatibles y nueve comprobaciones directas independientes con otra versión de
Scikit-learn. Los comandos siguientes se conservan como procedimiento reproducible;
en 010.2 no se instala ni actualiza nada. Las cuatro evidencias forecasting son
históricas: las verificaciones adicionales no deben sobrescribirlas.
Ollama local es la siguiente etapa y requiere autorización para iniciarse.

## Inferencia CPU explícita — Prompt 010

Entorno existente: `D:\GitHub\btc-trading-agent\.venv`, Python 3.12.10 x86-64.
Wheels Windows CPython 3.12; no instalar globalmente ni actualizar paquetes previos.
Medir espacio antes y después de descargas/instalaciones; mínimo permanente 4 GiB
en C:. Get-CimInstance no tuvo permiso; alternativa fiable usada:

```powershell
[System.IO.DriveInfo]::GetDrives() | Where-Object Name -in 'C:\','D:\' |
  Select-Object Name,AvailableFreeSpace
if ([System.IO.DriveInfo]::new('C:\').AvailableFreeSpace -lt 4GB) {
  throw 'Espacio en C: inferior al mínimo autorizado'
}
$env:PIP_CACHE_DIR = 'D:\pip_cache'
$env:TORCH_HOME = 'D:\AI-Dev\cache\torch'
$env:TEMP = 'D:\AI-Dev\temp'
$env:TMP = 'D:\AI-Dev\temp'
.venv\Scripts\python.exe -m pip install --dry-run --only-binary=:all: --timeout 120 -r backend/requirements-dev.txt
# Revisar resolución y espacio antes de ejecutar la instalación efectiva:
.venv\Scripts\python.exe -m pip install --only-binary=:all: --timeout 120 -r backend/requirements-dev.txt
.venv\Scripts\python.exe -m pip check
```

Variables solo del proceso. Los directorios de D: deben existir y ser escribibles;
no cambiar variables permanentes ni limpiar cachés automáticamente. requirements.txt
fija el wheel CPU por URL oficial exacta (cp312-win_amd64), evitando una distribución
GPU por defecto. La instalación original se resolvió por separado para torch con
`--index-url https://download.pytorch.org/whl/cpu`; los demás paquetes desde PyPI,
con restricciones de todas las versiones anteriores. Las versiones instaladas y
compatibilidad real figuran en [integración](forecasting-integration.md).

Desde `backend`, sin Internet ni consultas MEXC:

```powershell
..\.venv\Scripts\python.exe -m app.forecasting.diagnostics
..\.venv\Scripts\python.exe -O -m app.forecasting.diagnostics
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe -m ruff check .
..\.venv\Scripts\python.exe -m ruff format --check .
```

El diagnóstico crea/migra una base desechable en `data/runtime/` y la elimina al
terminar, sin usar la ruta SQLite operativa del entorno. Comprueba paridad, versiones,
CPU, persistencia/reapertura, PRAGMA y Alembic check; salida 1 ante fallo. Los JSON
registrados están en `docs/evidence/forecasting-010-parity*.json`. Para código Python:
`ForecastService().initialize().predict(snapshot)`; para persistir, llamar
`predict_and_save(snapshot, engine)` con vela observada ya guardada y base migrada.
ARTIFACTS_PATH permanece reservada y no se lee: los artefactos aprobados son internos.
No arrancar automáticamente el modelo con FastAPI. Sin endpoints financieros.

Las instrucciones siguientes conservan antecedentes de las etapas anteriores.

## Mercado público — Prompt 009

Integración 009/009.1 aprobada externamente y consolidada en 009.2; 501 pruebas
automatizadas aprobadas. El diagnóstico compara íntegramente el lote original cerrado
contra SQLite, separado de las 21 velas predictivas. Conectividad real previamente
comprobada; en 009.2 no se repiten consultas ni se sobrescriben evidencias. Código,
pruebas y requirements conservan los bytes de ZIP 009.1. Las versiones externas de la
revisión no sustituyen al entorno Windows oficial. Siguiente etapa: ensemble LSTM
congelado, requiere autorización y recuperar/auditar artefactos y versiones originales.
[Alcance, pendientes y resultados](market-009-review.md#consolidación-0092).

Desde `backend/`, invocar voluntariamente:

```powershell
..\.venv\Scripts\python.exe -m app.market.diagnostics --output ../docs/evidence/market-diagnostic.json
```

Solo cuatro GET públicos MEXC; requiere red directa al dominio oficial. No usa claves,
proxies del entorno ni archivos .env. La utilidad crea una base única en `.cache/` en D:,
migra y verifica esa base; no utiliza SQLITE_PATH habitual. No se borran cachés ni bases.
HTTPX 0.29.0, httpcore 1.0.9 y certifi 2026.11.20 pasan de requirements-dev.txt a
requirements.txt; todas las dependencias de ejecución transitivas ya están fijadas allí.
No instalar ni actualizar paquetes para esta entrega. Advertencia HTTPX visible.

Variables de proceso independientes: MEXC_BASE_URL (solo https://api.mexc.com),
MEXC_TIMEOUT_SECONDS=10, MEXC_MAX_ATTEMPTS=3 totales y MEXC_BACKOFF_SECONDS=1.
Son valores técnicos consolidados para el cliente; la política operativa del agente sigue pendiente.
Relojes, transporte y espera inyectables. Los tests no requieren Internet:

```powershell
$testRoot009 = Join-Path (Get-Location) ('..\.cache\pytest-009-' + [guid]::NewGuid().ToString('N'))
..\.venv\Scripts\python.exe -m pytest --basetemp $testRoot009
..\.venv\Scripts\python.exe -m ruff check .
..\.venv\Scripts\python.exe -m ruff format --check .
```

[Fuentes, seguridad, formatos y resultados reales](market-integration.md).
C: se midió inicialmente en 3.891 GiB, por debajo del mínimo operativo de 4 GiB;
se continuó solo con código, comprobaciones y pequeñas respuestas públicas, sin
instalaciones/descargas importantes. Las verificaciones nuevas usan temporales en D:.
La ejecución inicial de la suite anterior utilizó el temporal predeterminado de pytest.
Los apartados siguientes conservan antecedentes, no autorizan nuevas instalaciones.

## Persistencia — Prompt 008

Infraestructura de Prompts 008/008.1 aprobada externamente y consolidada en Prompt 008.2:
diez entidades ORM, migración e958db89272a y 335 pruebas verificadas. Representación
monetaria exacta TEXT, SQLAlchemy síncrono, BEGIN IMMEDIATE e índices únicos parciales;
idempotencia, atomicidad de evidencia/cartera/ciclos, decisiones fallidas, correlación de
eventos y recuperación verificadas. SQL directo puede eludir invariantes de repositorio.
MEXC es la siguiente etapa, pendiente de autorización; no se integra en esta consolidación.

La revisión independiente comunicada usó Python 3.13.5, SQLAlchemy 2.0.50,
Alembic 1.18.4 y Pydantic 2.13.5. Es evidencia externa distinta del entorno Windows
oficial descrito abajo; no se cambian dependencias ni se reinstala el entorno aprobado.

SQLAlchemy 2.0.58 y Alembic 1.20.1 síncronos; SQLite 3.49.1 integrado en Python
3.12.10. Nuevas transitivas: greenlet 3.5.6, Mako 1.4.3, MarkupSafe 3.0.4.
Versiones fijadas en requirements.txt; requirements-dev.txt las incluye sin duplicación.
Las instrucciones anteriores de caché/temporales D: y medición de espacio siguen vigentes.

Desde la raíz del repositorio, ejecutar explícitamente:

```powershell
# Sin esta asignación se usa data/runtime/agent.sqlite3, relativo a la raíz real.
$env:SQLITE_PATH = 'D:\ruta-autorizada\agent.sqlite3'
$env:SQLITE_BUSY_TIMEOUT_MS = '5000'
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini current --check-heads
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
```

No copiar literalmente la ruta de ejemplo sin elegir una ubicación autorizada.
Desde backend también funciona `..\.venv\Scripts\python.exe -m alembic upgrade head`.
No hay migraciones automáticas durante imports/arranque HTTP ni carga de .env personal.
DatabaseSettings es independiente de las cuatro variables APP_* del servicio HTTP.
Importar app.db no crea la base; abrir una conexión explícita puede crear el archivo.
Alembic opera online; generación SQL offline no implementada.

Para pruebas en bases desechables dentro de D:, desde la raíz:

```powershell
$testRoot008 = Join-Path (Get-Location) ('.cache\pytest-008-' + [guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe -m pytest backend/tests --basetemp $testRoot008
```

Usar una ruta nueva: pytest administra su basetemp; no señalar carpetas personales ni
una base de ejecución. Las pruebas hacen downgrade/upgrade únicamente sobre su propia
base temporal. No ejecutar downgrade en la base de ejecución. No se borraron cachés ni
archivos personales para esta entrega. Primeras ejecuciones usaron temporales de pytest
en C:; las verificaciones finales inyectan basetemp en D: explícitamente.

El engine activa FK y synchronous=FULL en todas las conexiones. BEGIN IMMEDIATE
serializa transacciones, también lecturas: mantenerlas breves y fuera de llamadas externas.
busy_timeout acota la espera de bloqueo por operación. Se conserva DELETE en bases nuevas,
sin activar WAL. No copiar únicamente un archivo SQLite activo para respaldarlo; WAL/SHM,
si una base externa los usa, son auxiliares. La política de respaldo operativa queda pendiente.
[Diseño y límites](database-design.md). Los apartados siguientes conservan antecedentes.

Entorno reportado por la auditoría anterior: Windows y PowerShell; Python 3.12.10 disponible mediante intérprete absoluto configurable, aunque `py` puede no detectarlo. No usar inicialmente Python global 3.14. Node.js 24.22.1 y npm 11.6.2 reportados; usar `npm.cmd` si `npm.ps1` está bloqueado. No cambiar la política de ejecución ni instalar globalmente. Node.js 24.22.1 y npm.cmd 11.6.2 se verificaron al implementar Prompt 005; Python no se utilizó en Prompt 005; en Prompt 006 se creó y verificó `.venv` con Python 3.12.10.

Equipo reportado: Intel Core i7-11370H, 4 núcleos/8 hilos, 15.77 GiB RAM, Intel Iris Xe; sin NVIDIA detectada. Diseñar para inferencia CPU, evitar CUDA innecesario y no afirmar rendimiento ni aceleración sin pruebas. Evaluar posteriormente candidatos LLM cuantizados de aproximadamente 3B–7B; modelo definitivo pendiente.

## Almacenamiento

El mínimo operativo general y permanente autorizado es **4 GiB libres en C:** por instrucción expresa de la responsable en Prompt 005.1, que sustituye los 5 GiB anteriores. Véase la actualización de [ADR-006](decisions.md#adr-006--umbral-de-almacenamiento-actualizado). Prompt 005 ya utilizó 4 GiB para esa tarea; Prompt 002 se consideró completado con su umbral histórico de 5 GiB. Los 5.56 GiB de su auditoría se conservan como medición histórica.

Mantener dependencias, modelos, cachés, temporales y archivos pesados en D: cuando sea técnicamente posible. Antes y después de instalaciones y descargas importantes, medir espacio en C: y D: y comprobar que se conserva el mínimo; si no se cumple, reportarlo y posponer la operación. Contemplar el espacio transitorio de extracción. No eliminar archivos personales ni modificar configuraciones globales sin autorización. Algunas herramientas y procesos del sistema pueden seguir necesitando espacio en C:.

Ejemplo de consulta de solo lectura en PowerShell:

```powershell
[System.IO.DriveInfo]::new('C:\'),[System.IO.DriveInfo]::new('D:\') | Select-Object Name,AvailableFreeSpace,@{Name='FreeGiB';Expression={$_.AvailableFreeSpace / 1GB}}
```

Rutas configurables reportadas (no requisitos personales): repositorio en D:, `.venv` existente dentro del repositorio desde Prompt 006, caché pip `D:\pip_cache`, npm `D:\AI-Dev\cache\npm`, TORCH_HOME `D:\AI-Dev\cache\torch`, temporales `D:\AI-Dev\temp`, aplicación Ollama `D:\AI-Dev\ollama\app` y modelos `D:\AI-Dev\ollama\models`. Las rutas externas fueron reportadas como creadas; las variables solo se verificaron a nivel de proceso y no son permanentes. No se modifican aquí.

En una etapa autorizada se podrán asignar variables solo a la sesión: `PIP_CACHE_DIR`, `npm_config_cache`, `TORCH_HOME`, `TEMP`, `TMP` y `OLLAMA_MODELS`, usando rutas configurables en D:. Elegir el intérprete mediante una variable local y su ruta absoluta verificada; no imponer una ruta de usuario.

La preparación de entornos, instalaciones y descargas solo se realizarán dentro de su etapa autorizada.

Get-PSDrive produjo mediciones no fiables (cero en ambas unidades) dentro del sandbox. Alternativa de consulta de solo lectura:

```powershell
Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:' OR DeviceID='D:'" | Select-Object DeviceID,@{Name='FreeGiB';Expression={$_.FreeSpace / 1GB}},@{Name='SizeGiB';Expression={$_.Size / 1GB}}
```

Si la medición es inválida o no verificable, no comenzar instalaciones importantes. Obtener una medición válida antes de proceder; esta alternativa tampoco garantiza acceso desde cualquier sandbox.

## Frontend implementado — instrucciones portables

Requisitos verificados: Node.js 24.22.1 y npm 11.6.2. No requiere Python, backend ni variables VITE. Desde la raíz del repositorio:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Abrir http://localhost:5173. `localhost` limita el acceso a la computadora local; `strictPort` evita cambiar de puerto silenciosamente. No usar `--host 0.0.0.0`. Cerrar el servidor con Ctrl+C en su propia terminal.

```powershell
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
npm.cmd ls --depth=0
```

`typecheck` verifica los proyectos referenciados mediante `tsc -b`, ambos con `strict: true`. `build` verifica tipos y genera `dist/`. Para inspeccionar el build: `npm.cmd run preview`, en http://localhost:4173 y solo localhost. Preview no sustituye un servidor de producción.

`package-lock.json` debe versionarse; `npm ci` instala sus versiones exactas y exige coherencia con package.json. Para la creación inicial se ejecutó `npm install`; no es necesario repetir ambos comandos. `node_modules/` y `dist/` quedan excluidos de Git. No se han añadido frameworks de pruebas.

## Configuración específica de este equipo (D:)

Medir primero C: y D: con CIM o DriveInfo, comprobando una lectura positiva y el umbral vigente. Si no puede verificarse o C: tiene menos de 4 GiB, detenerse antes de instalar. En este equipo, ejecutar las asignaciones siguientes **en la misma sesión de PowerShell que invoque npm**, antes de instalar o iniciar comandos:

```powershell
$env:npm_config_cache = 'D:\AI-Dev\cache\npm'
$env:TEMP = 'D:\AI-Dev\temp'
$env:TMP = 'D:\AI-Dev\temp'
$env:npm_config_cache
$env:TEMP
$env:TMP
npm.cmd config get cache
```

Las rutas anteriores son específicas del equipo; adaptar a almacenamiento autorizado en otras computadoras. No usar `npm config set --global` ni modificar políticas de ejecución. Las variables no se presuponen persistentes entre terminales o llamadas independientes. Con el repositorio en D:, `frontend/node_modules` también queda en D:. Volver a medir después de instalar. El registro de instalación, versiones y limitaciones está en [estado de desarrollo](development-status.md#prompt-005--base-del-frontend-2026-11-28).

Prompt 005 aprobado mediante revisión técnica externa. En Prompt 005.1, la responsable confirmó renderizado correcto en navegador, diseño responsive, ausencia de desplazamiento horizontal innecesario y funcionamiento de las comprobaciones manuales de accesibilidad solicitadas. Estas comprobaciones fueron realizadas por la responsable; no se atribuyen a una ejecución de navegador de Codex. La inicialización del frontend está completada; el dashboard financiero definitivo sigue pendiente y el backend aún no está integrado.

## Consolidación y deuda técnica menor

Política vigente (Prompt 006.1): la responsable puede publicar commits aprobados mediante Git desde la terminal o GitHub Desktop. Codex requiere autorización para git add, commit o push; no modifica credenciales, autoría, historia, ramas ni remotos sin autorización. No modificar, eliminar ni publicar `backup/before-author-correction`. La autorización de Prompt 005.1 se conserva como antecedente histórico en el estado de desarrollo. Prompt 006.1 autoriza preparar explícitamente y crear solo el commit local del backend y su documentación tras verificaciones satisfactorias; sin push.

Deuda técnica menor: alinear en una etapa futura autorizada `@types/node` (actualmente 26.6.11, tipos de Node.js 26) con el entorno Node.js 24.22.1. No se modifican dependencias ni package-lock.json en esta consolidación.

Estado vigente: backend inicial y `.venv` implementados en Prompt 006, con arquitectura e implementación aprobadas por revisión técnica externa confirmada en Prompt 006.1. La integración frontend/backend y los componentes financieros siguen pendientes. No avanzar a Prompt 007 sin autorización.

## Backend inicial — Prompt 006

La base ya está implementada y aprobada técnicamente. Los comandos de creación e instalación siguientes son instrucciones para una preparación nueva; no recrear ni instalar sobre el entorno verificado durante Prompt 006.1.

Requisito: Python **3.12.10**. Desde la raíz, medir primero espacio con DriveInfo (mínimo 4 GiB en C:) y verificar la exclusión de `.venv`. Seleccionar la ruta absoluta del intérprete 3.12.10 de cada equipo; no usar Python 3.14 ni depender de `py` o de activar PowerShell.

```powershell
$python312 = Read-Host 'Ruta absoluta al python.exe 3.12.10'
& $python312 --version
# Continuar únicamente si informa 3.12.10.
git check-ignore .venv/probe
$env:PIP_CACHE_DIR = 'D:\pip_cache'
$env:TORCH_HOME = 'D:\AI-Dev\cache\torch'
$env:TEMP = 'D:\AI-Dev\temp'
$env:TMP = 'D:\AI-Dev\temp'
& $python312 -m venv .venv
.\.venv\Scripts\python.exe -c "import sys; print(sys.version); print(sys.executable); print(sys.prefix)"
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pip list --format=freeze
```

Adaptar las rutas D: a almacenamiento autorizado si se usa otro equipo; los directorios deben existir. Las asignaciones son temporales y deben repetirse en cada proceso de instalación. Volver a medir espacio al terminar. Para ejecución sin herramientas de desarrollo, instalar solo `backend/requirements.txt`. Ambos archivos fijan versiones directas y transitivas para Windows/Python 3.12; desarrollo incluye ejecución con `-r requirements.txt`, sin gestor ni lockfile adicional. No constituyen un archivo de paquetes offline ni una garantía de compatibilidad con otras plataformas. No actualizar pip por rutina.

Desde la raíz:

```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Detener con Ctrl+C en la misma terminal. No usar 0.0.0.0 ni túneles. En otra terminal, `Invoke-RestMethod http://127.0.0.1:8000/api/v1/health` devuelve exclusivamente `status=ok`, `service=btcusdt-ai-trading-agent` y `version=0.1.0`. No comprueba otros servicios. `/docs` y `/redoc` sirven HTML local pero usan recursos visuales CDN por defecto: visualización completa sin conexión no garantizada. `/openapi.json` se genera localmente.

Desde `backend/`, sin servidor ni Internet:

```powershell
..\.venv\Scripts\python.exe -m pytest
..\.venv\Scripts\python.exe -m ruff check .
..\.venv\Scripts\python.exe -m ruff format --check .
```

Configuración implementada: `APP_SERVICE_NAME`, `APP_VERSION`, `APP_ENV` (`development`, `test`, `production`) y `APP_API_PREFIX`. Se leen del entorno del proceso al crear cada aplicación; sin caché global ni carga automática de archivos `.env`, independientemente del directorio de trabajo. `.env.example` conserva variables futuras que todavía no se leen. No hacen falta secretos. El prefijo exige segmentos de ruta sin barra final ni query; nombre y versión no pueden estar vacíos. Para cambiar una variable en PowerShell, asignar por ejemplo `$env:APP_ENV = 'test'` antes de iniciar el servidor.

[Versiones y evidencia real de Prompt 006](backend-006-review.md). La advertencia de Starlette sobre HTTPX en TestClient se conserva visible; no se instaló HTTPX2 porque está fuera de las dependencias autorizadas. Las pruebas pasan con HTTPX autorizado. No se ha verificado una reinstalación en una segunda máquina ni una visualización de los CDN en navegador.

Prompt 006.1: los imports de `app.main` en pruebas se difieren hasta después del aislamiento de `APP_*`; en la fixture `client` se expresa además la dependencia de `isolate_environment`. Se conservan las 16 pruebas. Tres procesos Pytest independientes (normal, `APP_ENV=invalid` y `APP_API_PREFIX=invalid`) pasan sin modificar el entorno original. La validación de producción sigue rechazando valores inválidos. Evaluación de compatibilidad TestClient/HTTPX pendiente, sin filtros de advertencias ni cambios de paquetes.

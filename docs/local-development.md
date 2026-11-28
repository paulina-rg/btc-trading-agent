# Desarrollo local

Entorno reportado por la auditoría anterior: Windows y PowerShell; Python 3.12.10 disponible mediante intérprete absoluto configurable, aunque `py` puede no detectarlo. No usar inicialmente Python global 3.14. Node.js 24.22.1 y npm 11.6.2 reportados; usar `npm.cmd` si `npm.ps1` está bloqueado. No cambiar la política de ejecución ni instalar globalmente. Node.js 24.22.1 y npm.cmd 11.6.2 se verificaron al implementar Prompt 005; Python no se utilizó.

Equipo reportado: Intel Core i7-11370H, 4 núcleos/8 hilos, 15.77 GiB RAM, Intel Iris Xe; sin NVIDIA detectada. Diseñar para inferencia CPU, evitar CUDA innecesario y no afirmar rendimiento ni aceleración sin pruebas. Evaluar posteriormente candidatos LLM cuantizados de aproximadamente 3B–7B; modelo definitivo pendiente.

## Almacenamiento

El mínimo operativo general y permanente autorizado es **4 GiB libres en C:** por instrucción expresa de la responsable en Prompt 005.1, que sustituye los 5 GiB anteriores. Véase la actualización de [ADR-006](decisions.md#adr-006--umbral-de-almacenamiento-actualizado). Prompt 005 ya utilizó 4 GiB para esa tarea; Prompt 002 se consideró completado con su umbral histórico de 5 GiB. Los 5.56 GiB de su auditoría se conservan como medición histórica.

Mantener dependencias, modelos, cachés, temporales y archivos pesados en D: cuando sea técnicamente posible. Antes y después de instalaciones y descargas importantes, medir espacio en C: y D: y comprobar que se conserva el mínimo; si no se cumple, reportarlo y posponer la operación. Contemplar el espacio transitorio de extracción. No eliminar archivos personales ni modificar configuraciones globales sin autorización. Algunas herramientas y procesos del sistema pueden seguir necesitando espacio en C:.

Ejemplo de consulta de solo lectura en PowerShell:

```powershell
[System.IO.DriveInfo]::new('C:\'),[System.IO.DriveInfo]::new('D:\') | Select-Object Name,AvailableFreeSpace,@{Name='FreeGiB';Expression={$_.AvailableFreeSpace / 1GB}}
```

Rutas configurables reportadas (no requisitos personales): repositorio en D:, futura `.venv` dentro del repositorio, caché pip `D:\pip_cache`, npm `D:\AI-Dev\cache\npm`, TORCH_HOME `D:\AI-Dev\cache\torch`, temporales `D:\AI-Dev\temp`, aplicación Ollama `D:\AI-Dev\ollama\app` y modelos `D:\AI-Dev\ollama\models`. Las rutas externas fueron reportadas como creadas; las variables solo se verificaron a nivel de proceso y no son permanentes. No se modifican aquí.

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

La responsable publica los commits mediante GitHub Desktop. Prompt 005.1 autoriza a Codex a preparar explícitamente los archivos aprobados y crear el commit local, sin push ni cambios de credenciales o configuración global.

Deuda técnica menor: alinear en una etapa futura autorizada `@types/node` (actualmente 26.6.11, tipos de Node.js 26) con el entorno Node.js 24.22.1. No se modifican dependencias ni package-lock.json en esta consolidación.

Siguiente etapa: inicialización del backend, pendiente de autorización para Prompt 006. No crear backend, .venv ni instalar Ollama en Prompt 005.1.

# Desarrollo local

Entorno reportado por la auditoría anterior: Windows y PowerShell; Python 3.12.10 disponible mediante intérprete absoluto configurable, aunque `py` puede no detectarlo. No usar inicialmente Python global 3.14. Node.js 24.22.1 y npm 11.6.2 reportados; usar `npm.cmd` si `npm.ps1` está bloqueado. No cambiar la política de ejecución ni instalar globalmente. Estas versiones no se han vuelto a ejecutar en esta tarea documental.

Equipo reportado: Intel Core i7-11370H, 4 núcleos/8 hilos, 15.77 GiB RAM, Intel Iris Xe; sin NVIDIA detectada. Diseñar para inferencia CPU, evitar CUDA innecesario y no afirmar rendimiento ni aceleración sin pruebas. Evaluar posteriormente candidatos LLM cuantizados de aproximadamente 3B–7B; modelo definitivo pendiente.

## Almacenamiento

El mínimo operativo autorizado en C: es **5 GiB**; sustituye los 10 GiB anteriores según [ADR-006](decisions.md#adr-006--umbral-de-almacenamiento-actualizado). Prompt 002 se considera completado satisfactoriamente con este umbral. Los 5.56 GiB de su auditoría son una medición histórica.

Mantener dependencias, modelos, cachés, temporales y archivos pesados en D: cuando sea técnicamente posible. Antes y después de instalaciones y descargas importantes, medir espacio en C: y D: y comprobar que se conserva el mínimo; si no se cumple, reportarlo y posponer la operación. Contemplar el espacio transitorio de extracción. No eliminar archivos personales ni modificar configuraciones globales sin autorización. Algunas herramientas y procesos del sistema pueden seguir necesitando espacio en C:.

Ejemplo de consulta de solo lectura en PowerShell:

```powershell
Get-PSDrive C,D | Select-Object Name,@{Name='FreeGiB';Expression={$_.Free / 1GB}}
```

Rutas configurables reportadas (no requisitos personales): repositorio en D:, futura `.venv` dentro del repositorio, caché pip `D:\pip_cache`, npm `D:\AI-Dev\cache\npm`, TORCH_HOME `D:\AI-Dev\cache\torch`, temporales `D:\AI-Dev\temp`, aplicación Ollama `D:\AI-Dev\ollama\app` y modelos `D:\AI-Dev\ollama\models`. Las rutas externas fueron reportadas como creadas; las variables solo se verificaron a nivel de proceso y no son permanentes. No se modifican aquí.

En una etapa autorizada se podrán asignar variables solo a la sesión: `PIP_CACHE_DIR`, `npm_config_cache`, `TORCH_HOME`, `TEMP`, `TMP` y `OLLAMA_MODELS`, usando rutas configurables en D:. Elegir el intérprete mediante una variable local y su ruta absoluta verificada; no imponer una ruta de usuario.

La preparación de entornos, instalaciones y descargas solo se realizarán dentro de su etapa autorizada.

Get-PSDrive produjo mediciones no fiables (cero en ambas unidades) dentro del sandbox. Alternativa de consulta de solo lectura:

```powershell
Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:' OR DeviceID='D:'" | Select-Object DeviceID,@{Name='FreeGiB';Expression={$_.FreeSpace / 1GB}},@{Name='SizeGiB';Expression={$_.Size / 1GB}}
```

Si la medición es inválida o no verificable, no comenzar instalaciones importantes. Obtener una medición válida antes de proceder; esta alternativa tampoco garantiza acceso desde cualquier sandbox.

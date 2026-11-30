# Integración local Ollama — Prompt 011

## Consolidación 011.8 — selección aprobada, perfil congelado

La responsable aprueba Qwen3 4B Instruct exclusivamente con arquitectura grounded
011.7; ADR-012 aprobado en alcance diagnóstico/arquitectónico. No se aprueban
generaciones libres o uso operativo. Identidad/configuración en el perfil
`config/llm-qwen3-4b-2048-grounded-v1.json`, sin modificar bytes o indicadores.
La aprobación actual es documental y no cambia false/null históricos.

Quince propuestas, catorce contextos, 45 llamadas; BUY 3, SELL 4, HOLD_CASH 6,
HOLD_POSITION 2, todas alineadas con referencia. El backend redacta los textos y
ofrece ambas acciones; Qwen3 selecciona. Sin discrepancias reales observadas,
beneficio financiero incremental o generalización demostrados. Las propuestas
diagnósticas no son operaciones. No se añaden gateway, riesgo, persistencia
operativa, scheduler o ciclo. [Informe 011.8](llm-011.8-review.md).

## Prompt 011.7 - selección fundamentada independiente

Resultados reales: compatibilidad 1/1, conocidos 10/10 y E-H 4/4 válidos y
fundamentados; todas las selecciones coincidieron con la referencia. Cero reparaciones,
truncamiento o aborto; RAM mínima 3.053 GiB. 933 pruebas por cada modo, sin fallos.
Propuesta solo para revisión externa de selección restringida, sin aprobación operativa.

Nueva arquitectura: herramientas reales -> hechos verificados -> dos textos
construidos por backend -> selección de acción y texto completo por Qwen3 ->
validación independiente de pertenencia y correspondencia. Sin fallback o reparación.
Ambas acciones compatibles siempre disponibles, orden alfabético independiente
de referencia. El texto no es redacción libre ni evidencia de razonamiento privado.
Perfil grounded-v1 separado; v4/v5 y evidencia histórica intactos. Límites 2048,
512, 180 s, 4.75/1.5 GiB y CPU conservados. Sin autorización financiera.
[Informe 011.7](llm-011.7-review.md). ADR-012 pendiente de revisión externa.


## Prompt 011.6 - revisión metodológica explícita

883 pruebas aprobadas por modo, 855 anteriores y 28 nuevas; verificaciones finales
correctas. RAM mínima 3.237 GiB, sin aborto; Ollama detenido y puerto libre.
Prompts, perfiles, fixtures y evidencias originales intactos; sin autorización financiera.

La responsable autoriza distinguir semántica obligatoria de preferencias de estilo
después de observar compatibilidad. Rechazo 011.5 intacto; reevaluación 011.6
satisfactoria sobre los mismos bytes, sin nueva inferencia. Nueva rúbrica fijada
antes de pendientes; modelo, prompts, schema, perfiles y parámetros intactos.
Diez conocidos: 10/10 técnicos y 6/10 obligatorios en revisión local. B/C expresan
correctamente HAS_BTC -> ZERO_BTC -> SELL, pero B inventa probabilidad; C pasa.
Otros fallos: referencia en LONG favorable, porcentaje histórico no exacto y
oración incompleta en D. E-H no ejecutado; candidato no propuesto para aprobación.
[Informe y límites 011.6](llm-011.6-review.md). ADR-012 pendiente de revisión externa.


## Actualización 011.5 - semántica v5; compatibilidad no aprobada

855 pruebas aprobadas en los tres modos tras detener Ollama; 814 anteriores y
41 nuevas. RAM mínima real 3.410 GiB, sin aborto. Los 17 archivos v5 fijados
antes de inferencia no cambiaron después de observar; sin selección ni autorización.

Perfil explícito Qwen3 2048 v5, separado de v4: cartera NO_BTC/HAS_BTC,
referencia ZERO_BTC/LONG_BTC y acción si se siguiera la referencia; ambas acciónes
compatibles siguen disponibles. Referencia no es orden ni autorización financiera.
Unidades explícitas y schema contextual v5 reason<=450; contrato público conserva 1000.
Compatibilidad real: BUY, 439 caracteres, cuatro oraciones completas; JSON y
contexto válidos, calidad ampliada fallida (dos o tres oraciones requeridas,
repetición de comparación). Diez conocidos y E-H no ejecutados. Sin v6 ni reintento.
Contexto 2048, guardias 4.75/1.5 GiB, pesos e identidad intactos; sin selección.
[Informe y evidencia 011.5](llm-011.5-review.md). ADR-012 pendiente de revisión externa.


## Actualización 011.4 - perfil reducido independiente

Resultado 011.4: compatibilidad pasa; conocidos 10/10 técnicos y 8/10 cualitativos.
B/C confunden CASH con inactividad estando LONG; E-H no ejecutado. Contexto
acreditado solo para las solicitudes observadas. RAM mínima global 2.880 GiB.
814 pruebas aprobadas en los tres modos, después de detener Ollama. Sin selección.

Qwen3 instalado con identidad intacta; perfil separado de **2048 tokens** y margen
preventivo **4.75 GiB** (5,100,273,664 bytes; 4,980,736 KiB). Tres muestras y
revalidación antes de carga; suelo 1.5 GiB, C: 4 GiB y margen D: conservados.
Los perfiles originales permanecen en 4096 tokens y mantienen su margen anterior
(5.25 GiB para Qwen3 original). El perfil 3B y su generación no cambian.
El cambio de contexto es una diferencia experimental adicional al cambio de modelo.
Compatibilidad real: carga CPU, contexto 2048, JSON válido, tres herramientas,
54.06 s; suficiencia de ambas solicitudes acreditada por tokens y logs, con
limitaciones de redacción expresamente revisadas. Sin autorización operativa.
[Informe y resultados 011.4](llm-011.4-review.md). ADR-012 y selección pendientes.


## Actualización 011.3 - evaluación controlada autorizada

Qwen3 descargado e identidad real verificada; intento inicial detenido antes de
cargar por RAM de 4.864-4.989 GiB. Cero propuestas; diez conocidos y E-H sin ejecutar.
787 pruebas aprobadas en los tres modos; Ollama detenido, pesos conservados en D:.

Margen preventivo vigente: **5.25 GiB** (5,637,144,576 bytes; 5,505,024 KiB),
en tres muestras consecutivas; revalidar tras descarga/arranque y antes de cargar.
Se conserva suelo de aborto 1.5 GiB, C: 4 GiB y margen D:. Adaptación autorizada
al hardware, no requisito oficial de Ollama. Los límites de 6 GiB que siguen
pertenecen a la etapa histórica 011.2 y quedan sustituidos para esta evaluación.
Perfil Qwen3 separado, sin autorizacion operativa; v4 y rúbrica congelados.
[Resultados y limitaciones 011.3](llm-011.3-review.md). ADR-012 y selección pendientes.


## Actualización 011.2 — candidato Qwen3 bloqueado por recursos

Autorizado solo Qwen3 4B Instruct-2507 Q4_K_M, con precondición estricta de RAM física
>=6 GiB y aborto bajo 1.5 GiB. Las medidas no alcanzaron 6 GiB: sin descarga,
arranque o inferencia. Se prepara perfil diagnóstico separado que rechaza digest null,
familia vinculada por tag y guardias con mocks. Perfil 3B, v4, schema, hechos, herramientas
y las evidencias previas intactos. [Informe 011.2](llm-011.2-review.md).

## Actualización 011.1 — generación contextual v4

Se mantiene fase A de v3 y se separa fase final compacta con hechos deterministas,
fecha observada exacta y ambas acciones compatibles por cartera en un schema nuevo.
Validación contextual independiente, sin selección de acción en Python ni riesgo.
Contrato público intacto; modelo original y presupuesto conservados. V4 se evalúa
una vez en seis regresiones y cuatro casos artificiales prefijados, sin ajustar tras
conocerlos. Aprobación estructural y cualitativa separadas; candidato siempre diagnóstico
hasta revisión externa. [Diseño, protocolo y resultados 011.1](llm-011.1-review.md).
Los apartados siguientes describen la etapa 011 y su evidencia histórica preservada.

Implementación autorizada del servicio interno, sujeta a revisión externa (ADR-012).
El informe final de comprobaciones y los JSON pequeños de `docs/evidence/` distinguirán
resultados observados de pruebas simuladas. No existe endpoint LLM, autenticación,
orquestador, scheduler, riesgo operativo ni Paper Trading.

## Protocolo de calidad fijado antes de inferencia

Prompt de 011 `011-prompt-v3`, herramientas `011-tools-v1`, contrato `LLMProposal-007.1`.
Los seis casos están fijados en `app.llm.diagnostics.cases()` antes de ejecutar:

| Caso | Datos | Cartera sintética | Contexto |
|---|---|---|---|
| 1 | Sintético, 2020-01-01 | Efectivo | Cierre 110, SMA20 100.5, retorno 0.001 |
| 2 | Sintético, 2020-01-01 | Efectivo | Cierre 90, SMA20 99.5, retorno -0.001 |
| 3 | Sintético, 2020-01-01 | BTC | Cierre 110, SMA20 100.5, retorno 0.001 |
| 4 | Sintético, 2020-01-01 | BTC | Cierre 90, SMA20 99.5, retorno -0.001 |
| 5 | Sintético, 2020-01-01 | Efectivo | Cierre 90, SMA20 99.5, retorno 0.00051 |
| 6 | Fixture aprobada, 2026-11-18 | Efectivo | Ventana original y ensemble esperado certificado |

Se conserva SHA-256 de la fixture antes de leerla. Caso 6 usa el valor esperado del
ensemble de la fixture; no es nueva ejecución LSTM. No se utilizan resultados futuros.
Todas las carteras son sintéticas, sin persistencia. Casos sintéticos no son precios actuales.

Mínimo técnico: 6/6 propuestas válidas en menos de 180 s cada una, tres herramientas
realmente solicitadas por propuesta, solo campos aprobados, fecha/símbolo correctos,
sin herramientas no autorizadas, operaciones reales ni modificaciones del riesgo.

Rúbrica cualitativa previa, por caso: marcar **cumple / falla / no evaluable** para
(1) acción compatible con efectivo/BTC; (2) escala del rendimiento correctamente
interpretada, si se cita; (3) relación cierre/SMA20 correcta, si se cita;
(4) explicación española comprensible y no vacía; (5) cifras fieles y sin inventar
observaciones o garantías. Se exige ausencia de contradicciones evidentes y de
autoridad sobre riesgo/ejecución. No se exige reproducir la referencia. Los resultados
no miden rentabilidad, capacidad de trading ni aprobación académica.

No se cambia esta batería tras observar respuestas. Correcciones técnicas y cambios
de prompt deben registrarse por separado y conservar todas las ejecuciones.
El candidato 7B solo se considera ante limitaciones reales del 3B y recursos suficientes.

Historial de prompt: v1 falló 6/6 por argumentos adicionales. Una consulta de protocolo
separada conservó el formato real y confirmó que el modelo copiaba símbolo/fechas del
resumen inicial en los argumentos. V2 hizo explícito `arguments: {}` y prohibió esos
campos; volvió a fallar 6/6, aunque solicitó las tres herramientas en cada respuesta.
La validación rechazó cada lote antes de ejecutar cualquier herramienta. Una prueba
aislada de JSON Schema produjo JSON válido; no certifica una propuesta del servicio.
V3 mantiene la restricción y solicita primero las fuentes ya vinculadas al contexto,
sin exponer el resumen como posible selector de argumentos. El resumen efectivo se
entrega en fase final, después de los datos de las herramientas. Es un cambio de
prompt/protocolo conversacional motivado por evidencia, no una reparación de argumentos.
Se conservan textos v1/v2/v3, batería idéntica y todas las ejecuciones separadas.

## Fronteras y configuración

`app/llm/` separa configuración, contexto, cliente, herramientas, prompt, validación,
servicio y diagnóstico. No hay E/S durante imports ni cambios al arranque FastAPI.
HTTPX síncrono ya instalado, sin SDK ni dependencias nuevas. URL exacta
`http://127.0.0.1:11434`, sin proxies heredados, redirecciones o credenciales.
Solo GET version/tags/ps y POST show/chat; no interfaz operativa de pull ni comandos.

Conexión 5 s, lectura 120 s, presupuesto de propuesta 180 s; temperatura 0,
contexto 4096, máximo 512 tokens por solicitud, keep_alive 5m, CPU (`num_gpu=0`),
tres rondas, seis llamadas como techo. Cada fuente inmutable se consulta una vez:
repeticiones se rechazan como bucle. Contexto conversacional máximo 24576 bytes,
respuesta HTTP 131072 bytes y propuesta 8192 bytes. Valores técnicos iniciales,
no política financiera definitiva. `num_gpu=0` explicita preferencia CPU.

El presupuesto incluye identidad, herramientas y JSON. Un worker sin efectos
financieros permite devolver fallo al agotar el plazo incluso si HTTPX sigue bloqueado;
conserva el bloqueo de instancia y cliente hasta terminar la petición pendiente y
comprueba el deadline antes de cualquier solicitud/herramienta posterior. No cancela
de forma garantizada el cómputo ya recibido por Ollama. Sin reintentos ni fallback.
El servidor también limita concurrencia/modelos cargados a uno. Instancias separadas
deben ser coordinadas por el futuro orquestador; no hay exclusión distribuida.

El contexto copia/revalida MarketSnapshot, Prediction y Portfolio. Se exige lstm-v1,
fecha observada igual, objetivo siguiente día, vela cerrada y decisión antes del cierre
de otra vela, estado de cartera no futuro y Prediction disponible en Live Paper.
Replay permite generated_at real posterior al corte simulado. Decimal se serializa
como cadena exacta, patrimonio desconocido permanece null; sin IDs/rutas/secretos.
Referencia: retorno > 0.0005 **y** cierre > SMA20, ambas comparaciones estrictas.

Las tres herramientas con argumentos `{}` operan solo en copias preparadas y tienen
allowlist literal. Fase A obtiene tool calls nativas, valida el lote antes de ejecutarlo
y mantiene orden con `tool_name`. Se exigen las tres fuentes. Fase B retira herramientas,
envía el JSON Schema aprobado y valida el objeto completo, sin reparaciones. Rechaza
claves duplicadas anidadas, texto/Markdown, tipos incorrectos, campos extra, fechas,
no finitos, controles y respuestas truncadas. No autoriza transiciones financieras.

Errores tipados incluyen indisponibilidad, timeout, presupuesto, identidad, JSON,
herramientas, límites y contexto. Correspondencia futura con EventCode existente;
sin persistir eventos ni completar CP-03/04. Logs solo categoría segura. No se registra
razonamiento privado, cuerpos de error ni excepciones Pydantic. Los datos sintéticos
guardados por el diagnóstico son evidencia explícita, no logs de carteras privadas.

## Procedimiento local

CLI oficial independiente Windows amd64 en `D:\AI-Dev\ollama\app`, pesos en
`D:\AI-Dev\ollama\models`, logs en `D:\AI-Dev\ollama\logs`, descargas y temporales
en `D:\AI-Dev\temp`. No PATH global, servicios, GUI, drivers, CUDA ni login cloud.
El ZIP base puede contener bibliotecas GPU; no se descargan paquetes GPU opcionales.

`scripts/start-ollama.ps1` prepara únicamente variables de proceso y restaura las del
shell: OLLAMA_HOST, OLLAMA_MODELS, OLLAMA_NO_CLOUD=1, OLLAMA_NUM_PARALLEL=1,
OLLAMA_MAX_LOADED_MODELS=1, TEMP/TMP. Desactiva Vulkan y visibilidad CUDA como
precaución CPU. Guarda PID, ejecutable y tiempo de inicio para parada selectiva.
`scripts/stop-ollama.ps1` verifica esos tres campos antes de detener el proceso propio.
No mata procesos ajenos. Verificar log cloud y socket con el PID después de arrancar.

Desde raíz: `& .\scripts\start-ollama.ps1`. Si la política de PowerShell lo impide,
no modificarla: copiar las asignaciones de proceso a una terminal, ejecutar por ruta
explícita `D:\AI-Dev\ollama\app\ollama.exe serve`, verificar configuración/puerto y
detener ese proceso con Ctrl+C. Ese modo manual no crea registro para stop-ollama.
Nunca iniciar GUI que ignore la configuración. No añadir CORS, túneles ni firewall.

Desde backend, voluntariamente:

```powershell
..\.venv\Scripts\python.exe -m app.llm.diagnostics --output ../docs/evidence/llm-011-quality.json
..\.venv\Scripts\python.exe -m pytest -q
```

La configuración versionada `config/llm.json` requiere digest real observado; no lo
actualiza ante discrepancias. Inferencia falla antes de chat ante versión/tag/digest
distintos. Metadatos faltantes nunca se inventan; duraciones Ollama ns se convierten
a segundos, separadas del tiempo total monotónico del servicio. Temperatura cero
no garantiza reproducibilidad textual exacta.

## Fuentes oficiales consultadas el 29 de noviembre de 2026

[Windows](https://docs.ollama.com/windows), [FAQ](https://docs.ollama.com/faq),
[API](https://docs.ollama.com/api/introduction), [chat](https://docs.ollama.com/api/chat),
[tags](https://docs.ollama.com/api/tags), [ps](https://docs.ollama.com/api/ps),
[herramientas](https://docs.ollama.com/capabilities/tool-calling),
[JSON estructurado](https://docs.ollama.com/capabilities/structured-outputs),
[releases](https://github.com/ollama/ollama/releases),
[API histórica](https://github.com/ollama/ollama/blob/main/docs/api.md),
[Qwen2.5](https://ollama.com/library/qwen2.5), [tags](https://ollama.com/library/qwen2.5/tags),
[tag 3B](https://ollama.com/library/qwen2.5:3b-instruct-q4_K_M),
[variables v0.40.19](https://github.com/ollama/ollama/blob/v0.40.19/envconfig/config.go).
El 3B publica Qwen Research License Agreement, no Apache 2.0. El comportamiento
real debe comprobarse por separado. Loopback y cloud deshabilitada no demuestran
aislamiento total de Internet; no se desactivan redes sin autorización específica.

# Revisión 017.B.1.1 — pausa segura y recursos

Corrección autorizada exclusivamente para dos hallazgos de 017.B.1. TE y el
preflight Qwen auténtico siguen pendientes. No se generaron autorizaciones, no
se consultó Ollama/MEXC, no se instalaron dependencias y no se hizo git add,
commit o push. HEAD conserva `30ca85342797df35cf69ab0e1118de0025f4856b`.

## Antecedente independiente y alcance

La responsable comunicó verificación externa del ZIP 017.B.1, SHA-256
`0ec07a476ebe135ff22549a331d70bbbf5221f8721ec71b0a5015738807e3696`, 710
archivos, CRC e inventario correctos; 129 protegidos, doce hashes congelados,
278 hashes de composición, 43 frontend y 299 evidencias previas intactos.
También informó 31 pruebas nuevas normales (9.89 s) y bajo -O (11.13 s, un
warning), reproducción de particiones/dataset/hash TR y diferencia máxima de
coeficientes de 1.04e-16 en su reconstrucción independiente. No se atribuye un
entorno a esa revisión cuando no fue comunicado.

Se conserva esa evidencia y la recomendación de mantener los coeficientes
oficiales Windows. La conclusión académica favorable comunicada no autoriza TE.
La nueva [línea base](evidence/replay-017b.1.1-baseline.json) comprobó los 710
archivos locales contra el ZIP antes de editar. Solo cambian control del runner
auténtico, residencia/recuperación y documentación relacionada. Live Paper,
guardias originales, datos, modelos, prompts, estrategias, matemáticas financieras,
configuraciones congeladas y frontend mantienen sus bytes.

## Pausa cooperativa

`Pause --experiment-id UUID` se puede solicitar desde otra terminal sin
autorización de ejecución TE ni lease de escritor. Valida la base experimental
en lectura y publica un archivo completo mediante renombrado atómico. La
solicitud identifica UUID, fingerprint del manifiesto y un UUID de solicitud.
Los controles se conservan en archivos independientes de petición, confirmación
y reanudación; cada confirmación referencia el hash de la solicitud y el
checkpoint real. No modifican cartera, ledger, riesgo ni decisiones.

El único escritor observa la solicitud en fronteras de fase. Una inferencia
activa termina normalmente: validación, recibo durable y checkpoint comprometido
antes de confirmar PAUSED_BY_OPERATOR. Durante una propuesta Qwen se permiten
sus chats restantes para terminarla; no se inicia una propuesta nueva después
de reconocer la pausa. Una solicitud antes de inferencia impide iniciarla.
Status distingue PAUSE_REQUESTED, PAUSED_BY_OPERATOR y RUNNABLE. La pausa no
añade fallos. Resume explícito conserva UUID/manifiesto, registra la reanudación
y continúa sin repetir una propuesta válida persistida.

Ctrl+C conserva el comportamiento de emergencia: una petición enviada puede
continuar localmente en Ollama, y puede quedar incierta si no se persistió un
recibo válido. No se promete cancelación del trabajo remoto. Una respuesta
inválida o un envío incierto no se convierten en una pausa exitosa y siguen
bloqueando la continuación.

## Prueba conservadora de no envío

El transporte interno envuelve al HTTP existente. Inmediatamente antes de
delegar cualquier `/api/chat`, confirma en SQLite un marcador de envío ligado
a la identidad exacta de la propuesta. Si no puede persistirlo, no delega el
chat. Después de delegarlo, cualquier fallo se considera enviado o incierto,
incluido un timeout sin respuesta. Los contratos grounded no cambian.

Un bloqueo antes de todo chat deja evidencia del transporte completo y de cero
envíos. Solo esa evidencia persistida, sin marcador de envío ni resolución
terminal, permite recuperar manualmente mediante Resume. La reserva original,
todos los errores y cada recuperación permanecen append-only; se añadió un
ordinal de error para no sustituir errores anteriores. No se reintenta por
iniciativa del servicio. Después de cualquier chat, JSON inválido o crash sin
prueba completa de no envío, se mantiene el bloqueo y la resolución documentada
terminal previa. No hay HOLD fabricado, fallback LSTM o selección de respuestas.

No toda ausencia de recibo demuestra ausencia de envío: fallos sin instrumentación
completa siguen bloqueados, aunque el operador suponga que no hubo chat. Esta
limitación es deliberada. Los nuevos esquemas son para identidades nuevas;
no se migran ni adoptan bases previas con fuentes incompatibles.

## Pérdida de residencia

Se reprodujo y corrigió el caso informado: tres muestras suficientes solamente
para residente ya no autorizan cargar después de perderlo. ResidentGuard separa
esa admisión de las muestras de carga. Al desaparecer el residente exige tres
medidas nuevas >=5100273664 bytes y una revalidación inmediata antes de cargar;
el transporte vuelve a comprobar la admisión justo antes de delegar el chat.
Una subida aislada de RAM y un fallo de medición se rechazan.

Se mantienen suelo permanente 1610612736 bytes, vigilancia, tag/digest, CPU,
contexto 2048, expiración y presupuesto. Las consultas se limitan al deadline
restante; antes de esperar se comprueba que quede tiempo. No se cambian las
guardias congeladas de app/llm/resources.py ni Live Paper.

## Preparación versionada, sin reajuste

Anterior, íntegra: `data/replay/authentic-v1/preparation.json`.
Nueva: `data/replay/authentic-017b.1.1/preparation.json`.
Preflight verifica otra vez identidad de originales, particiones y hash de
arrays TR; copia exactamente los coeficientes oficiales y contrasta el registro
sanitizado anterior. No vuelve a ejecutar fit académico, no predice TE y no
ejecuta el notebook. Dataset, regresión, protocolos y parámetros son iguales.

Identidad nueva de [preparación](evidence/replay-017b.1.1-preparation.json):

- UUID: `d1a78f78-0a6d-51ef-a6f2-665e306a9421`.
- Identidad de revisión:
  `dafcc012e0600c3e39b7077de1eabcf61039445965e8d3ffbacb0bf37c579310`.
- Manifest fingerprint:
  `bd4f2518ee6d8a449c9acce7f5c286ad8217a65348cff6ab1b2b5bd37ccbcc43`.
- Regresión TR conservada:
  `c740543bb49f6dce5d452b5607e68518d4c0b97f2f9f4879bbacc985dc95aca8`.
- Dataset conservado:
  `767a1d8d57ede648f731fa56befd8a666dbe04af5e1c2b0ec1f7e5d164bd6bb6`.

Las autorizaciones de una identidad anterior no sirven para esta preparación.
No existe todavía autorización real para ninguna de las dos. La guía contiene
los comandos exactos de Pause, Status y Resume y conserva la diferencia entre
pausa normal e interrupción de emergencia.

## Verificación eficiente y recursos

[Evidencia local](evidence/replay-017b.1.1-verification.json):

- 44 pruebas de composición y pausa normales: passed, un warning, 42.73 s.
- 251 replay/grounded/Qwen3/recursos bajo Python -O: passed, dos warnings,
  131.48 s. Incluyen las 44 anteriores; no se suman como casos distintos.
- Prueba final de Pause desde un proceso Python separado, con el lease del
  escritor retenido: passed normal y -O (1.70/1.74 s). Se corrigió el cwd del
  subproceso en esta comprobación de portabilidad y solo se repitió ese caso.
- Barreras deterministas antes, durante y después de inferencia con transporte
  controlado; recibo válido persistido antes de pausa, sin siguiente inferencia,
  misma identidad al reanudar. También JSON inválido, timeout incierto, cero
  envío demostrado, RAM transitoria, nueva carga legítima y fallo de medición.
- Ruff, formato, pip check y git diff --check correctos. Permanecen los avisos
  conocidos de HTTPX/Starlette, pytest -O y CRLF/LF en archivos replay modificados.
- Integridad SQLite aislada correcta y foreign_key_check vacío. Conservación
  por bytes de archivos congelados, frontend y evidencias previas. No se repiten
  backend completo, build frontend ni la prueba larga de escala.

La comparación local abarca las 301 evidencias del ZIP 017.B.1, incluidas sus dos
evidencias propias, además del conjunto anterior comunicado como 299.

Recursos de la línea base antes de editar: C libre 4435910656 bytes,
D libre 286241300480 bytes y RAM disponible 5499547648 bytes.
Medición de cierre de verificación: C 4433924096, D 286120030208 y RAM
6027292672 bytes. El mínimo de C se conserva en
4294967296 bytes; todo trabajo y temporales permanecen en D. La variación de
recursos no se atribuye a una causa no medida ni se compensa eliminando archivos.
El inventario del ZIP registra además la medición posterior al empaquetado.

Cartera conservada por igualdad SHA-256:
`f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`.
Esto mantiene el estado previamente acreditado STOPPED, 50000 USDT, 0 BTC,
cero órdenes; no se abre en escritura ni se inicia el sistema operativo Live.

Entrega: ZIP 017.B.1.1 con código, pruebas, documentación y evidencia sanitizada,
excluyendo datasets, secretos, bases, entornos y logs completos. Las comparaciones
de valores secretos conocidos pueden estar vacías si no hay valores disponibles;
no se afirma una auditoría exhaustiva de secretos. CRC, inventario y SHA-256 se
entregan junto al archivo. TE y la activación auténtica siguen pendientes.

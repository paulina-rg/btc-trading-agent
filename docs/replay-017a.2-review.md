# Consolidación 017.A.2 — ADR-019 aprobada

La responsable aprueba externamente 017.A.1 y ADR-019 exclusivamente para
infraestructura Historical Replay sintética. Se aprueban las correcciones
financieras, checkpoints compactos, recuperación, trazabilidad y cobertura parcial.
017.B sigue pendiente de autorización; no se evalúa TE ni se certifica rentabilidad.

## Aprobación y evidencia anterior

ZIP aprobado: btc-trading-agent-review-017a.1.zip, 694 archivos, SHA-256
`2964a29dc435b9350cd950200f0a251c7e752d4454d75f7f162dcaae1ddff9c8`.
La revisión independiente confirmó CRC, inventario y hashes; respecto a 017.A:
639 archivos idénticos, 18 modificados, 37 nuevos y ninguno eliminado.

Resultados independientes comunicados, Linux/Python 3.13.5: replay 115 passed
en 54.96 s y repetición de las mismas 115 bajo -O en 57.19 s, con un warning.
No representan 230 pruebas distintas. No se reprodujeron independientemente las
1814 pruebas completas ni se inspeccionó la base operativa privada.

Resultados oficiales Windows previos de [017.A.1](replay-017a.1-review.md):
1814 pruebas backend en cada una de tres ejecuciones, 47 frontend y siete bloques
optimizados aprobados. Escala sintética: 486 fechas, diez carteras, 48600
checkpoints, SQLite 280047616 bytes y máxima memoria de proceso 72257536 bytes.
La revisión independiente inspeccionó y aceptó esta evidencia Windows; no repitió
la medición larga. Las advertencias originales permanecen documentadas.

## Verificación nueva reducida

Antes de editar documentación, los 694 archivos locales coincidieron byte por
byte con el ZIP, cuyo hash y CRC se verificaron nuevamente. Después de consolidar,
687 permanecen idénticos y solo cambian README y las secciones necesarias de
decisions, development-status, architecture, traceability, replay y
evaluation-protocol. Este informe es el único archivo nuevo de 017.A.2.
Los informes y las evidencias anteriores se conservan íntegros como antecedentes.

Se verificaron nuevamente 129 rutas protegidas, 12 hashes congelados 011.7, cinco
artefactos LSTM/escaladores y la fixture de paridad. SHA-256 de la fixture:
`13b8e1078aff33d82ec25a41972154c9f843efe4a25031a71fd80a9289064c9d`.
El conjunto funcional y las versiones de dependencias coinciden exactamente con
source_identity de la verificación 017.A.1. No se modifican código, pruebas,
dependencias, políticas, modelos, migraciones, frontend ni evidencias previas.

Protocolos conservados byte por byte, fingerprints canónicos verificados:

- v1: `2fc57248cdad6478f8eae5f3f146341e0178a46fa6a6525432d980f078212b6e`.
- v1.1: `301577e9951e43c6be00f15cbac454f739cc174448481fc4f46f56ed9dde8cd4`.
- Riesgo: `e4b2d9c07e301b919560f57fd55491f54722e99d49288c34c1730c50ce2f1c66`.
- Agent: `04c7311d50fbf8361dc23371f3b804f688c36f520893bb1c924887ed52544789`.
- Clock: `cfd4f5ae01eb4707702d95f7dbf917e3f09d65ece4abe4e10b68644e49f920f7`.

Live Paper, manifiesto, prompts, perfiles y restantes configuraciones mantienen
los bytes del ZIP aprobado. Ruff check pasa; Ruff format --check confirma 199
archivos; pip check informa que no hay requisitos incompatibles. git diff --check
pasa con la advertencia CRLF preexistente de schemas/common.py, cuyo contenido
crudo es idéntico al aprobado. No se repiten suites generales, inferencias,
evaluadores ni escala porque no hay discrepancias funcionales o de versiones.

## Cartera y recursos

Hash inicial y posterior a la verificación de data/runtime/agent.sqlite3:
`f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`.
Conserva el estado registrado STOPPED, 50000 USDT, 0 BTC y cero órdenes. La
conservación se acredita por igualdad exacta del archivo privado, sin migrarlo,
copiarlo, escribirlo ni iniciar servicios; no se atribuye inspección independiente.

| Medición local nueva | C libre bytes | D libre bytes | RAM disponible bytes |
| --- | ---: | ---: | ---: |
| Inicial | 4746248192 | 286599151616 | 5742997504 |
| Final de verificación reducida | 4746047488 | 286599122944 | 5724327936 |

C supera el mínimo de 4294967296 bytes. Temporales de consolidación en D:.
No se instalan dependencias, consultan MEXC/Ollama ni ejecutan inferencias.

## Git y alcance de consolidación

HEAD inicial verificado: `9b4c9152fb1e6ccf5eb9c719ad3695abb7ed7e39`.
Respaldo conservado: `2baf983f32506e73fb568d701d967190dbba9085`.
Se autoriza exclusivamente un commit local que reúne los archivos aprobados de
017.A/017.A.1 y esta consolidación, con mensaje:
`feat(replay): add verified historical replay infrastructure`.
El hash resultante y el estado final se entregan en la respuesta de consolidación
y se consultan con git log -1. No se modifica autoría, credenciales, ramas,
remotos o historia previa; no se realiza push ni se crea otro ZIP.

El índice inspeccionado contiene 97 rutas autorizadas del ZIP aprobado y este
informe, con contenido verificado frente al árbol de trabajo según atributos Git.
git diff --cached --check pasa; los 129 archivos protegidos mantienen también sus
bytes crudos en el índice. Git advierte conversiones LF/CRLF para archivos de texto
según los atributos existentes; no se renormalizan archivos ni cambian sus bytes
locales aprobados. Se excluyen archivos privados. No hay valores conocidos de ADMIN_AUTH_SECRET o
LLM_GATEWAY_API_KEY disponibles en entorno/.env para comparar; esto se declara
como límite de esa comprobación, sin afirmar un escaneo universal de secretos.

## Limitaciones vigentes

La convención OHLC es una convención conservadora del simulador, no reconstruye
la trayectoria o liquidez intradiaria. La infraestructura y la escala sintética
no prueban rentabilidad, resultados TE ni cumplimiento de evaluación académica.
Antes de 017.B se requiere nueva autorización, reproducción efectiva del pipeline,
correspondencia con las particiones originales y verificación de las reglas
históricas de mercado y de la composición auténtica congelada. La explicación
documental de TR no sustituye esa reproducción. Se conservan las restantes
limitaciones del protocolo v1/v1.1 y del informe 017.A.1.

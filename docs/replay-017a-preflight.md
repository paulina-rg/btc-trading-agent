# Preflight 017.A — aclaración temporal pendiente

Estado: comprobaciones iniciales realizadas; motor, configuración experimental,
pruebas de replay y ZIP de entrega todavía no implementados. No es el informe
final de 017.A ni una aprobación de ADR-019.

La responsable autoriza exclusivamente infraestructura sintética en Prompt 017.A.
El protocolo comunicado queda como fuente de requisitos; no se modifica ningún
parámetro ni se inicia 017.B. [Evidencia de esta comprobación](evidence/replay-017a-preflight.json).

## Línea base verificada

- `main`, inicialmente limpia y sin diferencias locales con `origin/main`;
  HEAD `9b4c9152fb1e6ccf5eb9c719ad3695abb7ed7e39`. No se hizo fetch.
- Respaldo `2baf983f32506e73fb568d701d967190dbba9085`, sin modificaciones.
- No hay directorio `.git/rebase-merge`; la pestaña de IDE no acredita un rebase activo.
- Python 3.12.10 de `.venv`; no se instalaron dependencias.
- C: inicialmente 5249511424 bytes libres; D: 289754796032; RAM disponible
  5590110208. C: permanece por encima de 4294967296 bytes.
- CIM devolvió acceso denegado; discos medidos con DriveInfo y RAM con
  GlobalMemoryStatusEx, ambas alternativas de solo lectura.
- 129 rutas protegidas idénticas a HEAD, 12 hashes 011.7 correctos,
  cinco artefactos LSTM y fixture de paridad correctos, tres fingerprints
  financieros/operativos coincidentes con el prompt.
- Cartera inspeccionada con SQLite URI `mode=ro` y `query_only=ON`, sin
  LiveDatabase: STOPPED, cash 50000, BTC 0, una predicción, una decisión,
  un ciclo COMPLETED, un recibo NO_ORDER y cero órdenes.
- `integrity_check=ok`, `foreign_key_check` vacío. SHA-256 antes y después:
  `f41cbd0c85b44cc01d63455b4decb9f9c08aa2afb7de2b78c06e5b7765777289`.

## Discrepancia documental de TR

El intervalo inclusivo comunicado 2017-11-15 a 2024-03-10 contiene 2308 fechas
diarias, frente a 2265 ejemplos reportados: diferencia de 43. VA contiene 485
y TE 486, coincidentes con los conteos comunicados. Esto se calculó únicamente
con aritmética de fechas, sin leer observaciones del dataset ni resultados previos.

No se deduce una fecha nueva, no se imputan huecos ni se corrige el conteo.
Propuesta pendiente: conservar ambos datos como reportados y exigir contraste
con el pipeline original antes de 017.B. La diferencia por sí sola no demuestra
qué parte de la procedencia original es incorrecta.

## Convención financiera temporal que falta precisar

`backend/app/trading/service.py`, en `_dispatch`, construye una valoración
con el quote, observa el estado diario y posteriormente resuelve la protección.
`backend/app/trading/temporal.py`, en `validate_interval`, exige quote igual
al cierre de la vela completa. El camino existente no puede trasladarse sin
cambios al replay solicitado: ese cierre no debe autorizar ni bloquear de forma
retrospectiva una salida que el nuevo protocolo modela en un nivel anterior.
El broker actual conserva su contrato; no se modificó ni se atribuye un fallo
de Live Paper, que utiliza protección puntual.

Ejemplo exclusivamente sintético, sin ejecución del broker:

| Dato | Valor |
| --- | --- |
| Referencia diaria | 50000 USDT |
| Efectivo | 38000 USDT |
| Posición previa | 0.2 BTC, entrada a 60000 |
| SL | 57600 |
| OHLC | 60000 / 61000 / 53000 / 54000 |
| Patrimonio marcado en SL, antes del fill | 49520 USDT |
| Pérdida relativa en SL | 0.0096 |
| Patrimonio si se mantuviera hasta el cierre | 48800 USDT |
| Pérdida relativa en ese cierre | 0.024 |

Marcar primero a cierre activaría el bloqueo de 2%; observar en el nivel
protector antes del fill no lo activaría. Son resultados de convenciones
distintas. Estas valoraciones manuales no son PnL realizado y no incluyen
una venta; una venta autorizada aplicaría los costos congelados.

El apartado 25 del prompt exige: «Si aparece una ambigüedad de orden temporal
que no resuelve el protocolo aprobado, documentarla y detener su activación
experimental antes de adoptar una convención adicional».

Se solicitó aclaración: observar límites en apertura y en el nivel protector
modelado antes del fill, conservar bloqueos previos y valorar el cierre después,
sin inventar un timestamp intradía. Esta es una propuesta, no una decisión
aprobada. También debe separarse el cierre exclusivo UTC de la vela del día
financiero al que pertenecen sus eventos, sin retroceder el reloj ni trasladar
arbitrariamente el límite diario.

## Alcance efectivo de esta entrega parcial

Solo se añadieron este informe y la evidencia de preflight. No se cargó TE,
no se ejecutaron inferencias LSTM o Qwen3, no se consultaron MEXC/Ollama,
no se iniciaron servicios y no se abrió la cartera operativa para escritura.
No se alteraron fuentes, configuraciones, frontend, migraciones o evidencias
anteriores. No se ejecutaron suites ni se afirman resultados de regresión.
No se creó ZIP ni configuración experimental final para evitar presentar esta
comprobación como la infraestructura solicitada completa.

## Resolucion posterior de la responsable

Se conserva este preflight como antecedente. La responsable explico las 43
exclusiones mediante segmentos originales TR y autorizo expresamente la
convencion de observaciones protectoras consultada. Ambas aclaraciones quedan
incorporadas en [el protocolo](experimental-protocol-v1.md). La implementacion
de 017.A continua; las declaraciones de entrega parcial anteriores describen
solo el momento de esta comprobacion, no su estado posterior.

# Protocolo Experimental v1 — 017.A

La responsable aprobó el protocolo en Prompt 017.A y posteriormente aclaró
la segmentación original de TR y autorizó observar límites en apertura y en
el nivel protector modelado antes del fill, resolver protección y valorar
el cierre después. No se atribuye aprobación académica al profesor.

Configuración normativa: [evaluation-v1.json](../config/evaluation-v1.json).
Fingerprint canónico SHA-256:
`2fc57248cdad6478f8eae5f3f146341e0178a46fa6a6525432d980f078212b6e`.
El cargador rechaza JSON duplicado/no finito y cualquier cambio semántico,
incluidos campos desconocidos, fechas, tipos o combinaciones. No hay variables,
flags ni rutas HTTP para activar datos reales. La configuración metodológica
no constituye autorización de ejecución TE.

## Particiones originales y procedencia

| Partición | Primera fecha objetivo | Última fecha objetivo | Ejemplos |
| --- | --- | --- | --- |
| TR | 2017-11-15 | 2024-03-10 | 2265 |
| VA | 2024-03-11 | 2025-07-08 | 485 |
| TE | 2025-07-09 | 2026-11-06 | 486 |

Total: 3236. El cutoff de la primera decisión TE es la última observación
del 2025-07-08; el de la última es 2026-11-05. No se ejecutan esas decisiones
en 017.A. Las carteras futuras comienzan en efectivo; el contexto previo no
se transforma en operaciones iniciales.

La responsable informó inspección directa de `Avance_1_Capitulo_7.zip`, notebook
`Avance_1_Capitulo_7_BTCUSDT_MEXC.ipynb`, `data/processed/ejemplos_y_particiones.csv`
y `data/processed/BTCUSDT_daily_processed.csv`. SHA-256 comunicado del archivo
de ejemplos: `105b219b2532f2a5b5dcbd12973fb6fe07ef370ca531e606b3ec842cfcb9bb79`.
Esta procedencia es evidencia comunicada, no una nueva inspección local.

TR tiene 2308 fechas calendario y 43 objetivos excluidos por discontinuidades:

| Transición original UTC | Intervalo | Objetivos excluidos |
| --- | --- | --- |
| 2018-08-22 16:00 → 2018-08-23 00:00 | 8 horas | 2018-08-23–2018-09-12, 21 fechas |
| 2019-03-19 00:00 → 2019-03-21 00:00 | 48 horas | 2019-03-20–2019-04-10, 22 fechas |

Segmentos válidos reportados de ejemplos TR:

| Segmento | Objetivos | Ejemplos |
| --- | --- | --- |
| 1 | 2017-11-15–2018-08-22 | 281 |
| 2 | 2018-09-13–2019-03-19 | 188 |
| 3 | 2019-04-11–2024-03-10 | 1796 |

281 + 188 + 1796 = 2265; 2308 − 43 = 2265. La discrepancia documental queda
explicada. El rendimiento de una transición distinta de exactamente 24 horas
se invalida; cada ejemplo exige 20 rendimientos consecutivos dentro del mismo
segmento y una transición objetivo válida. Se requieren 21 cierres previos.
No se rellenan fechas, normalizan timestamps ni atraviesan segmentos. El contrato
de observaciones originales está separado de MarketCandle, que sigue exigiendo
apertura UTC a medianoche para el mercado operativo y fixtures de replay.

Dataset extendido esperado: BTCUSDT Spot diario UTC,
`BTCUSDT_daily_processed_extended.csv`, 3311 filas comunicadas,
SHA-256 `1525d16639e91cc5fae79e9ba3f0d38268679e3faa7bd0088f4844690323751d`.
La extensión posterior no amplía TE. Antes de 017.B se deben reproducir el pipeline,
los segmentos, las ventanas y las particiones originales, verificando su identidad.

## Matriz, estrategias y costos

Cinco estrategias por dos escenarios: diez carteras independientes de 50000 USDT,
con identidades de experimento, sesión, cartera y combinación propias. No se suma
su capital para presentarlo como una inversión agregada.

| Estrategia | Regla |
| --- | --- |
| LSTM_REFERENCE | Pronóstico > 0.0005 y close > SMA20; ambas desigualdades estrictas |
| LLM_AGENT | Propuesta independiente; puede coincidir o discrepar de la referencia |
| LINEAR_REFERENCE | Misma regla, con pronóstico lineal identificado expresamente |
| BUY_AND_HOLD | Compra única en primera apertura; efectivo máximo después de costos |
| CASH | 50000 constantes; sin intereses, predicción, decisión u orden ficticia |

OFFICIAL: fee 0; SENSITIVITY: fee 0.0005 por lado. Slippage adverso en ambos:
0.0005 por lado. Activas: presupuesto 1%, SL 4%, TP 8%, exposición máxima 50%,
pérdida diaria 2%, incremento 0.000001 BTC, una posición, long-only, sin recompras,
apalancamiento, cortos o llenados parciales. Bloqueos sin excepciones protectoras.
Buy & Hold usa una frontera pasiva, no una excepción a riesgo operativo: sin
SL/TP, rebalanceo o límite activo de exposición; conserva efectivo residual.

Modelos LSTM, escaladores, hashes, Qwen3, digest y perfil congelados constan en
la configuración. En 017.A solo hay predicciones y propuestas controladas,
identificadas como fixtures; el ajuste lineal de prueba usa entrenamiento
sintético propio y no representa coeficientes académicos. Inferencia auténtica,
ajuste lineal desde TR original y reconstrucción del pipeline requieren 017.B.

## Orden temporal y protección

Las fases persistidas separan contexto, intento/predicción, decisión comprometida,
apertura revelada/resuelta, vela completa revelada, protección resuelta y día
finalizado. La decisión y el contexto quedan fijados antes de revelar apertura;
una fase exige el checkpoint vigente y su identidad, no un UUID o etiqueta sueltos.

Referencia UTC: efectivo y cantidad anteriores, valorados con cierre t. Es única
e inmutable para el día objetivo. Observaciones financieras: apertura, nivel
protector modelado antes del fill y cierre posterior a protección. El cierre de
la vela pertenece al intervalo financiero objetivo; su disponibilidad es la
medianoche UTC siguiente. No se mueve el reloj hacia atrás ni se crea una hora
de cruce intradía ficticia. Se separan orden causal, intervalo y disponibilidad.

Gap de una posición previa: apertura tiene prioridad; SL/TP aplican precio de
apertura y costos. La salida invalida la señal incompatible, sin reentrada ni
segunda consulta al modelo. Intrabar: SL solo → SL; TP solo → TP; ambos → SL
primero. Un bloqueo previo permanece, aunque el patrimonio se recupere. El cierre
posterior no autoriza ni bloquea retrospectivamente un fill anterior modelado.

El día de entrada solo permite OHLC si la entrada se confirmó en apertura, con
recibo, posición, decisión anterior a revelación, precio vinculado y protección
persistida antes de los extremos. Cambios de posición o evidencia incompatible
se rechazan. La sucesión única de fases consume el intervalo una vez y el commit
incluye estado y cursor. Este comportamiento no existe en Live Paper.

## Métricas y finalización

Retornos decimales; presentación porcentual ×100. MAE, RMSE y exactitud direccional
usan fechas comparables y cobertura explícita. Cero tiene signo propio. Faltantes
no se imputan; sin cobertura completa las métricas agregadas quedan indefinidas.

La curva principal incluye 50000 inicial y cada cierre diario. Rentabilidad:
final/inicial−1. Maximum Drawdown positivo: máximo de 1−patrimonio/máximo previo.
Win Rate: posiciones cerradas con PnL neto >0/todas las cerradas; las de cero
permanecen en el denominador. Sin cerradas: null. Exposición media y tiempo en
mercado son promedios/proporciones de cierres, no duraciones intradía.

Principal: cash + quantity × último cierre. Adicional: liquidación teórica neta
de slippage y fee. La hipótesis no crea una venta, recibo, PnL realizado ni una
posición cerrada para Win Rate. Se diferencia de la liquidación obligatoria
de la práctica anterior y no se atribuye aprobación al profesor.

Comparación LLM/referencia emparejada por escenario y fechas: diferencias de
rentabilidad, drawdown, PnL, costos, exposición, operaciones, rechazos y acciones.
Las trayectorias pueden observar carteras distintas; no equivalen a comparación
de acciones bajo contexto idéntico. Sin atribución causal o significancia.

## Fallos, recuperación y límites

Persistir causa y fase; detener, conservar progreso y exigir recuperación explícita.
Sin fallback a referencia/HOLD, cambio de modelo/temperatura o repetición para
buscar acciones. Una propuesta persistida se recupera solo con identidad exacta.
Un intento iniciado sin respuesta persistida queda incierto; la recuperación
sintética explícita conserva el intento. Reglas nuevas de reintento real necesitan
aprobación antes de 017.B. Fixtures no acreditan veinte ciclos académicos.

TE fue reservado del entrenamiento original, pero hay antecedentes documentales
de evaluación académica previa: no se afirma que nunca fue consultado. La futura
evaluación será retrospectiva, con parámetros congelados, no prospectiva
completamente independiente. Causalidad de herramientas no elimina conocimiento
histórico del preentrenamiento de Qwen3. Apertura exacta no acredita latencia real;
OHLC no reconstruye secuencia intradía; slippage es modelado y las restricciones
del simulador no certifican reglas históricas de MEXC. La aprobación académica
corresponde al profesor; no hay rentabilidad, superioridad o significancia demostrada.

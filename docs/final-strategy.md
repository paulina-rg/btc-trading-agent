# Informe final de estrategia y resultados

## Tesis, reglas y riesgo

BTCUSDT Spot diario UTC, long-only: capturar movimientos alcistas pronosticados y conservar efectivo cuando no existe señal favorable. Spot evita préstamo, liquidaciones y cortos; no se implementa una tesis short. El enfoque puede fallar en mercados laterales, cambios de régimen, caídas rápidas y señales débiles frente a costos.

Referencia congelada: comprar si rendimiento LSTM > **0.0005** (0.05%) y cierre > SMA20; mantener long mientras corresponda y cerrar por invalidación de señal, SL o TP según estado y permisos. En efectivo, ausencia de señal produce HOLD_CASH/NO_ORDER. Qwen selecciona una propuesta grounded con contexto y tres herramientas; puede diferir de la referencia, pero no determina cantidad ni cambia límites. Riesgo puede rechazar; no se confunde propuesta con fill.

| Parámetro congelado | Valor |
| --- | --- |
| Capital inicial por cartera | 50000 USDT virtuales |
| Riesgo por operación | 1% del patrimonio |
| Stop loss / take profit | 4% / 8% desde precio de entrada ejecutado |
| Exposición máxima | 50% |
| Pérdida diaria máxima | 2% |
| Slippage adverso | 0.05% por lado |
| Comisión OFFICIAL | 0% |
| Comisión SENSITIVITY | 0.05% por lado |

Dimensionamiento determinista: cantidad limitada por riesgo monetario estimado al stop **incluyendo costos**, efectivo y exposición, redondeada conservadoramente a la convención Paper y validada contra filtros públicos. No es Kelly fraccional. SL/TP se fijan antes de abrir y se conservan. PAUSED/STOPPED y bloqueos pueden impedir salidas: el porcentaje nominal no garantiza una pérdida máxima. STOP conserva posiciones sin liquidar. [Fórmulas y contrato](risk-engine.md), [política](../config/risk.json).

Replay decide al cierre t y ejecuta en apertura t+1, con protección OHLC causal, apertura en gaps y SL primero ante ambigüedad. Live usa ticker verificado posterior a propuesta; no reconstruye la trayectoria intradía ni ejecuta retrospectivamente al extremo OHLC. No hay órdenes bracket/OCO, fills parciales ni expiración por tiempo máximo. Slippage adverso representa fricción; no hay spread independiente ni comisiones maker/taker diferenciadas.

## Resultados originales aprobados

Experimento `9cd7309c-74a5-5df5-baf9-ba4cc5e0d307`: AUTHENTIC_HISTORICAL_REPLAY, 486 fechas por combinación, 4860 días-portafolio, 972 inferencias. No son veinte ciclos Live Paper prospectivos. Valores originales completos en [CSV financiero](evidence/replay-017b.3/metricas_financieras.csv), [análisis](evidence/replay-017b.3/replay-017b.3-analysis.md) y [PDF canónico](evidence/replay-017b.3/Informe_017_B_3_Evaluacion_Historica.pdf). F01 cerrado y discrepancia PDF 017.C-R01 resuelta en [017.C](replay-017c-review.md); no se alteran originales.

| Estrategia / escenario | Retorno % | PnL observado USDT | MDD % | Win rate % | Comisión USDT | Slippage USDT |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LLM / oficial | 8.6181 | 4309.06 | 3.6976 | 52.0833 | 0 | 613.72 |
| LLM / sensibilidad | 4.2566 | 2128.32 | 6.5864 | 46.2963 | 656.12 | 656.12 |
| LSTM / oficial | 7.4984 | 3749.19 | 3.9958 | 50.0000 | 0 | 533.86 |
| LSTM / sensibilidad | 6.2359 | 3117.93 | 4.1634 | 47.6190 | 518.35 | 518.35 |
| Lineal / oficial | 0.0558 | 27.88 | 6.4589 | 47.3684 | 0 | 692.57 |
| Lineal / sensibilidad | −1.3081 | −654.06 | 6.8907 | 47.3684 | 671.92 | 671.92 |
| Cash / ambos | 0 | 0 | 0 | No definido | 0 | 0 |
| Buy & Hold / oficial | −30.4047 | −15202.36 | 52.9616 | No definido | 0 | 24.99 |
| Buy & Hold / sensibilidad | −30.4395 | −15219.76 | 52.9617 | No definido | 24.99 | 24.98 |

PnL observado = patrimonio final − capital, incluye valoración no realizada de Buy & Hold abierto. No es PnL cerrado para esa estrategia. Liquidación hipotética Buy & Hold: 34780.24 / 34745.47 USDT; no es una venta ejecutada. No añadir otra vez costos ya incorporados al retorno.

![Patrimonio oficial](evidence/replay-017b.3/equity_official.png)
*Curva histórica original oficial.*

![Patrimonio sensibilidad](evidence/replay-017b.3/equity_sensitivity.png)
*Curva histórica original con comisión 0.05% por lado.*

[Drawdown oficial](evidence/replay-017b.3/drawdown_pct_official.png) y [sensibilidad](evidence/replay-017b.3/drawdown_pct_sensitivity.png).

## Análisis descriptivo complementario comunicado por ChatGPT

Fuente comunicada por el auditor en el prompt final: cálculo desde `completed-experiment/export/closed-pnls.jsonl` y `equity-curve.jsonl`, ZIP original de resultados 017.B.2 SHA-256 `3e637392e49d025103104e1ed926aa79921d4cbe27dc48cd0ff89ca048255599`. No recalculado aquí ni atribuido retrospectivamente a 017.B.3.

| Estrategia / escenario | Expectativa USDT | Profit factor | Sharpe | RR realizado | Wilson 95% |
| --- | ---: | ---: | ---: | ---: | --- |
| Lineal / oficial | 0.4890 | 1.0032 | 0.0340 | 1.1147 | 34.99–60.08% |
| Lineal / sensibilidad | −11.4748 | 0.9258 | −0.1674 | 1.0287 | 34.99–60.08% |
| LSTM / oficial | 89.2663 | 1.6149 | 0.9740 | 1.6149 | 35.53–64.47% |
| LSTM / sensibilidad | 74.2365 | 1.5040 | 0.8387 | 1.6544 | 33.36–62.28% |
| LLM / oficial | 89.7720 | 1.7002 | 1.1055 | 1.5642 | 38.33–65.53% |
| LLM / sensibilidad | 39.4133 | 1.2723 | 0.5644 | 1.4759 | 33.69–59.39% |

Expectativa: media de PnL netos cerrados. Profit factor: suma positiva / valor absoluto de suma negativa. RR realizado: ganancia positiva media / pérdida absoluta media. Sharpe: media de retornos diarios de patrimonio / desviación muestral × raíz(365), tasa libre de riesgo cero. Wilson bilateral 95% para posiciones ganadoras / cerradas; no demuestra independencia ni significancia entre estrategias.

Sharpe Buy & Hold −0.4409 oficial / −0.4418 sensibilidad. Expectativa, profit factor, RR y Wilson no definidos para Cash/Buy & Hold por ausencia de posiciones cerradas; Sharpe Cash no definido por varianza cero.

## RR planificado y acierto teórico de equilibrio

RR nominal **2:1 antes de costos** (8/4) no es RR realizado: existen ventas por señal, gaps, tamaños variables y costos. Para un precio ejecutado de entrada E, SL=0.96E y TP=1.08E, comisión por lado f y slippage de salida s=0.0005:

`L/E = (1+f) − 0.96(1−s)(1−f)`; `G/E = 1.08(1−s)(1−f) − (1+f)`; `p_equilibrio = L/(L+G)`.

Supuestos: solo cierres exactamente al nivel SL/TP antes del slippage, misma entrada/tamaño, sin gaps, redondeos, bloqueos ni salidas por señal. El slippage de compra ya está incorporado en E y en los niveles anclados a E; no se descuenta dos veces. Oficial: **33.7502%**; sensibilidad: **34.5844%** (aritmética directa, no backtest). Sin costos sería 33.3333%. No son tasas observadas ni garantías.

## Interpretación

No se alcanzó +20%. El agente supera a LSTM por 1.1197 pp en oficial pero queda 1.9792 pp por debajo en sensibilidad: no hay mejora robusta, causalidad o significancia demostrada. No hay estrategia aleatoria comparativa ni prueba estadística de superioridad. TE tuvo consulta académica previa y Qwen puede conocer historia. Mantener parámetros congelados y separar históricos, pruebas sintéticas y operación Live Paper. [Matriz de límites](final-compliance.md).

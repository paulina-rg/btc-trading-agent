# 017.B.3 — Análisis comparativo de evaluación histórica auténtica

Fecha: 2026-12-02  
Experimento: `9cd7309c-74a5-5df5-baf9-ba4cc5e0d307`  
Preparación: `017.B.1.3` — `COMPLETED_AUTHENTIC`  
Procedencia: `AUTHENTIC_HISTORICAL_REPLAY`

## Alcance de la revisión independiente
Se verificaron los cuatro SHA-256 originales y los 799 miembros de los ZIP contra sus inventarios. Se reconstruyeron 4,860 valoraciones diarias y 602 movimientos desde el efectivo inicial, cantidades, precios de ejecución, comisiones y cierres del CSV académico original; se comprobaron 300 PnL cerrados, retornos, drawdowns y costos sin discrepancias. Se recalcularon MAE/RMSE/dirección de 486 fechas, y se comprobó consistencia entre seis combinaciones activas. Se inspeccionaron 972 registros de inferencia y 2,916 llamadas a herramientas. No se repitieron inferencias, entrenamientos, cadenas de checkpoints, pruebas ni certificación del entorno Windows en esta revisión.

## Protocolo congelado
TE: 2025-07-09 a 2026-11-06 (486 fechas). Capital inicial 50,000 USDT por cartera. Oficial: comisión 0%; sensibilidad: comisión 0.05%; ambos: slippage adverso 0.05% por lado. Política risk-v1: riesgo 1%, SL 4%, TP 8%, exposición máxima 50%, pérdida diaria 2%, long-only; Buy & Hold tiene frontera pasiva propia. Se conserva valoración final observada y liquidación teórica por separado.

## Resultados

### OFFICIAL

| Estrategia | Patrimonio USDT | Retorno % | MDD % | Compras | Ventas | Comisión USDT | Slippage USDT |
|---|---:|---:|---:|---:|---:|---:|---:|
| LLM_AGENT | 54309.06 | +8.6181 | 3.6976 | 48 | 48 | 0.00 | 613.72 |
| LSTM_REFERENCE | 53749.19 | +7.4984 | 3.9958 | 42 | 42 | 0.00 | 533.86 |
| LINEAR_REFERENCE | 50027.88 | +0.0558 | 6.4589 | 57 | 57 | 0.00 | 692.57 |
| CASH | 50000.00 | +0.0000 | 0.0000 | 0 | 0 | 0.00 | 0.00 |
| BUY_AND_HOLD | 34797.64 | -30.4047 | 52.9616 | 1 | 0 | 0.00 | 24.99 |

![Patrimonio](equity_official.png)

![Drawdown](drawdown_pct_official.png)

### SENSITIVITY

| Estrategia | Patrimonio USDT | Retorno % | MDD % | Compras | Ventas | Comisión USDT | Slippage USDT |
|---|---:|---:|---:|---:|---:|---:|---:|
| LLM_AGENT | 52128.32 | +4.2566 | 6.5864 | 54 | 54 | 656.12 | 656.12 |
| LSTM_REFERENCE | 53117.93 | +6.2359 | 4.1634 | 42 | 42 | 518.35 | 518.35 |
| LINEAR_REFERENCE | 49345.94 | -1.3081 | 6.8907 | 57 | 57 | 671.92 | 671.92 |
| CASH | 50000.00 | +0.0000 | 0.0000 | 0 | 0 | 0.00 | 0.00 |
| BUY_AND_HOLD | 34780.24 | -30.4395 | 52.9617 | 1 | 0 | 24.99 | 24.98 |

![Patrimonio](equity_sensitivity.png)

![Drawdown](drawdown_pct_sensitivity.png)

Buy & Hold queda abierto: liquidación teórica 34,780.24 USDT oficial, 34,745.47 sensibilidad. Sin PnL cerrado ni win rate definido. Cash tampoco tiene win rate definido.

## Predicción
| Modelo | MAE | RMSE | Dirección % |
|---|---:|---:|---:|
| ZERO_RETURN | 0.015318227 | 0.021886072 | 0.0000 |
| LINEAR_REFERENCE | 0.015739317 | 0.022334341 | 49.1770 |
| LSTM_ENSEMBLE | 0.015428274 | 0.021782698 | 47.7366 |

## Qwen
Oficial: +1.1197 pp y +559.87 USDT frente a LSTM; 6 discrepancias dentro del propio contexto y 12 entre trayectorias. Sensibilidad: -1.9792 pp y -989.61 USDT; 13 discrepancias dentro del propio contexto y 22 entre trayectorias. Media de latencia de inferencia registrada: 32.92 s; mediana: 32.09 s. No se atribuye causalidad o significancia; el cambio de escenario incluye decisiones y estados distintos además de costos.

## Hallazgos y límites
- F01: `backend/app/replay/metrics.py::paired` etiqueta erróneamente `SYNTHETIC_TEST`. Copia derivada corrige solo dos etiquetas, conserva valores. Corrección versionada en 017.C, no modificar original ni manifiesto.
- `.env.example` omitido de la entrega, verificar conservación en 017.C.
- No se certifica retrospectivamente `LLAMA_ARG_CACHE_RAM=0`. Preentrenamiento Qwen puede incluir conocimiento histórico. TE tuvo antecedentes de consulta académica; no es prueba prospectiva intacta. OHLC, slippage y apertura son modelados, no evidencia de ejecución real.
- No se alcanza +20%. LSTM supera lineal en error y retorno bajo ambos escenarios; no supera cero en MAE. Qwen no muestra mejora robusta. No retocar configuración con TE.
- Rúbrica: ACAD-02/03 cuentan con evidencia comparativa; ACAD-01/04/05 requieren demostración integral según alcance de 018. No se asignan puntos ni se atribuye aprobación al profesor. No equiparar ciclos de replay con 20 ciclos Live Paper o nueve casos de fallo. Documentar diferencia respecto a capital, costos y liquidación del protocolo académico previo.

## Dictamen
Análisis técnico 017.B.3 completado; apto para aprobación por la responsable. 017.C pendiente de autorización. Conservar evidencia histórica, consolidar derivados, corregir F01 y realizar regresión focalizada; no repetir TE.

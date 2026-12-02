# Reporte final del modelo

## Problema, datos y validación temporal

Regresión del rendimiento simple del día siguiente: `y_t = P_(t+1)/P_t − 1`. Entrada: 20 rendimientos consecutivos obtenidos de 21 cierres BTCUSDT Spot diarios UTC; tensor `(batch,20,1)`. Solo velas cerradas, sin imputar discontinuidades ni agregar indicadores al LSTM. SMA20/distancia/volatilidad son contexto de estrategia separado.

| Partición objetivo | Fechas | Ejemplos |
| --- | --- | ---: |
| TR | 2017-11-15–2024-03-10 | 2265 |
| VA | 2024-03-11–2025-07-08 | 485 |
| TE | 2025-07-09–2026-11-06 | 486 |

Cortes temporales originales 70%/85%, sin shuffle. Las 43 exclusiones TR por discontinuidad están justificadas en el [protocolo](experimental-protocol-v1.md) y [preparación](replay-017b.1-review.md). Son distintas de un embargo entre particiones: **no se aplica separación temporal adicional/purga**; ventanas cercanas comparten historia pasada. Escaladores StandardScaler ajustados exclusivamente TR, congelados; sin fit sobre VA/TE ni en inferencia. Referencia delta=0.0005 y SMA20 congelada en VA.

## Arquitectura y procedencia

Tres redes: LSTM una capa, input_size=1, hidden_size=32, último timestep y Linear(32,1), semillas **101/202/303**. Cada predicción se invierte con scaler_y_TR y después se promedia en unidades originales. Carga estricta CPU, eval y sin gradientes. Cinco artefactos originales protegidos por SHA-256 en el [manifiesto](../artifacts/lstm-v1/manifest.json); no reentrenados ni sustituidos.

Metadatos originales: learning_rate 0.001, lookback20, epochs 21/8/4 para semillas 101/202/303, GPU **Tesla T4**. Es metadato del checkpoint, no certificación completa de la sesión de entrenamiento. Scikit-learn original 1.6.1 acreditado por escaladores; versiones originales exactas de PyTorch, NumPy y Joblib sin confirmar. Versiones de ejecución actuales en README; no atribuirlas al entrenamiento. [Contrato](model-contract.md), [evidencia y tensores](forecasting-integration.md) y [revisión 010](forecasting-010-review.md).

Paridad CPU aprobada: error ensemble 7.761021447900973e-11, tolerancia absoluta 1e-8. Esa prueba de una ventana no sustituye la evaluación histórica; aquí se reutilizan ambas evidencias sin repetir inferencias.

## Comparación predictiva y financiera

Sobre las 486 fechas originales auditadas; errores en unidades de rendimiento simple, dirección en porcentaje según convención original (Zero Return sin signo, acierto 0%).

| Modelo | MAE | RMSE | Dirección % |
| --- | ---: | ---: | ---: |
| Zero Return | 0.015318227 | 0.021886072 | 0.0000 |
| Regresión lineal | 0.015739317 | 0.022334341 | 49.1770 |
| Ensemble LSTM | 0.015428274 | 0.021782698 | 47.7366 |

[CSV original](evidence/replay-017b.3/metricas_predictivas.csv). Regresión lineal ajustada únicamente a 2265 ejemplos TR, sin elegir con TE. No se atribuyen métricas finales a otros modelos sin evidencia homogénea. Cash y Buy & Hold son comparadores financieros, no modelos predictivos.

LSTM mejora MAE/RMSE respecto a lineal y supera sus retornos con costos: +7.4984%/+6.2359% frente a +0.0558%/−1.3081% (oficial/sensibilidad). **No supera Zero Return en MAE** ni a lineal en dirección. Error predictivo menor no garantiza PnL mayor. [Finanzas, costos y Qwen](final-strategy.md).

## Calibración y generalización

Salida continua de retorno, **no probabilidad calibrada**. No se implementan calibración probabilística, Brier ni diagramas de fiabilidad; convertir signo o magnitud en probabilidad sería injustificado. El reporte satisface el formato de entrega sin notebook nuevo, conservando esta limitación explícita.

El periodo TE tuvo consulta académica previa; no es una evaluación prospectiva intacta. Posible conocimiento histórico del preentrenamiento Qwen, régimen único, pocas operaciones cerradas y sensibilidad a fricciones limitan generalización. No hay significancia estadística de diferencias ni mejora Qwen robusta. Se conserva todo congelado, sin nueva evaluación TE, calibración retrospectiva u optimización.

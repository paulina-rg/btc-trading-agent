# Contrato del modelo congelado

## Aprobación 010.2

Integración 010/010.1 y ADR-011 aprobados externamente por confirmación expresa de
la responsable. Se conservan arquitectura, pesos, escaladores, parámetros, fórmulas,
fechas, resultados y tolerancias originales. La recuperación/verificación de los cinco
artefactos, inferencia CPU, transformaciones sin reajuste y media tras inversión
individual quedan consolidadas. Paridad histórica y tensor idéntico desde MarketSnapshot;
correspondencia con la predicción persistida, roundtrip íntegro y 21 velas iguales
verificados. Esta aprobación no modifica el contrato ni aprueba parámetros financieros,
evaluación TE o el ciclo operativo. [Evidencia y límites](forecasting-010-review.md#consolidación-0102).

## Verificación vigente — Prompt 010

Los cinco originales recuperados del Avance 5 se verificaron localmente contra
los hashes aprobados: [manifiesto](../artifacts/lstm-v1/manifest.json).
Arquitectura, semillas y metadatos coinciden. Ambos escaladores son StandardScaler,
serializados con Scikit-learn 1.6.1; parámetros exactos preservados, sin fit.
La agregación verificada es la media aritmética después de invertir individualmente
la escala de las tres predicciones. Entrada float64, transform X, conversión a
float32 `(1,20,1)` CPU; salida invertida con el scaler y original.

Paridad oficial Python 3.12.10/Scikit-learn 1.6.1 aprobada técnicamente en ejecución,
tolerancia absoluta 1e-8 y relativa cero; error ensemble 7.761021447900973e-11.
La ruta desde 21 velas por market produce el mismo tensor y pronóstico que los
rendimientos originales. [Diseño y evidencia](forecasting-integration.md).
La recuperación y coincidencia del CSV completo fueron comunicadas por la responsable;
no se inspeccionó ni incorporó ese CSV localmente. Versiones originales exactas de
PyTorch, NumPy y Joblib siguen sin confirmar; no confundirlas con las de ejecución.
Sin entrenamiento, reajuste, TE ni integración del ciclo operativo. La evidencia
completa de particiones, evaluación académica y entrenamiento previo no se acredita
con esta sola ventana. ADR-011 aprobado posteriormente en Prompt 010.2.

## Antecedentes anteriores a la recuperación (conservados)

Fuente: contexto académico aportado por la responsable, pendiente de contraste con originales. BTCUSDT MEXC Spot, diario UTC. Para cierre P_t, rendimiento simple r_t = P_t / P_(t-1) - 1; objetivo y_t = P_(t+1) / P_t - 1. Se requieren al menos 21 cierres consecutivos para obtener los últimos 20 rendimientos. Usar solo velas cerradas, ordenadas y sin huecos; no imputar silenciosamente observaciones.

Entrada `(batch, 20, 1)`. Ensemble de tres redes con semillas 101, 202 y 303: `nn.LSTM(input_size=1, hidden_size=32, num_layers=1, batch_first=True)`, último timestep y `nn.Linear(32, 1)`. Verificar contra originales el procedimiento exacto de agregación del ensemble, transformaciones e inversión de escala antes de integrar.

Artefactos esperados: `lstm1_seed_101.pt`, `lstm1_seed_202.pt`, `lstm1_seed_303.pt`, `scaler_X_TR.joblib`, `scaler_y_TR.joblib`. Escaladores ajustados exclusivamente con TR; no ejecutar fit ni fit_transform durante inferencia. Disponibilidad, contenido, versiones, compatibilidad, procedencia y SHA-256 pendientes. No crear sustitutos ni artefactos ficticios, reentrenar o añadir indicadores a la entrada del LSTM base.

SMA20 = promedio de últimos 20 cierres; distancia = cierre / SMA20 - 1; volatilidad20 = desviación estándar muestral de últimos 20 rendimientos, sin anualizar. Indicadores son contexto adicional, no nuevas entradas del modelo.

Referencia congelada en VA: LSTM base + SMA20, delta = 0.0005. Posición comprada cuando pronóstico > delta y cierre > SMA20; de lo contrario efectivo o cierre. TE fue evaluado según el contexto recibido; evidencia definitiva del Avance 5 pendiente. No usar TE para ajustar parámetros, prompts, estrategias ni políticas. Verificar particiones y alineación temporal originales.

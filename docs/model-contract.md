# Contrato del modelo congelado

Fuente: contexto académico aportado por la responsable, pendiente de contraste con originales. BTCUSDT MEXC Spot, diario UTC. Para cierre P_t, rendimiento simple r_t = P_t / P_(t-1) - 1; objetivo y_t = P_(t+1) / P_t - 1. Se requieren al menos 21 cierres consecutivos para obtener los últimos 20 rendimientos. Usar solo velas cerradas, ordenadas y sin huecos; no imputar silenciosamente observaciones.

Entrada `(batch, 20, 1)`. Ensemble de tres redes con semillas 101, 202 y 303: `nn.LSTM(input_size=1, hidden_size=32, num_layers=1, batch_first=True)`, último timestep y `nn.Linear(32, 1)`. Verificar contra originales el procedimiento exacto de agregación del ensemble, transformaciones e inversión de escala antes de integrar.

Artefactos esperados: `lstm1_seed_101.pt`, `lstm1_seed_202.pt`, `lstm1_seed_303.pt`, `scaler_X_TR.joblib`, `scaler_y_TR.joblib`. Escaladores ajustados exclusivamente con TR; no ejecutar fit ni fit_transform durante inferencia. Disponibilidad, contenido, versiones, compatibilidad, procedencia y SHA-256 pendientes. No crear sustitutos ni artefactos ficticios, reentrenar o añadir indicadores a la entrada del LSTM base.

SMA20 = promedio de últimos 20 cierres; distancia = cierre / SMA20 - 1; volatilidad20 = desviación estándar muestral de últimos 20 rendimientos, sin anualizar. Indicadores son contexto adicional, no nuevas entradas del modelo.

Referencia congelada en VA: LSTM base + SMA20, delta = 0.0005. Posición comprada cuando pronóstico > delta y cierre > SMA20; de lo contrario efectivo o cierre. TE fue evaluado según el contexto recibido; evidencia definitiva del Avance 5 pendiente. No usar TE para ajustar parámetros, prompts, estrategias ni políticas. Verificar particiones y alineación temporal originales.

# Matriz previa 018.A

Procedencia nueva: **CONTROLLED/SYNTHETIC_TEST**. Matriz preparada antes de
agregar pruebas. Las rutas de pruebas son relativas a `backend/tests/`.
Evidencia previa común: `../replay-017c/check-backend.json` (1889 pruebas),
`../replay-017c/check-replay.json` (191), `../replay-017c/check-f01.json` (10).
Estos resultados se reutilizan como regresión histórica; no equivalen a nuevas
comprobaciones integrales. Niveles: U unidad, I integración, B navegador real.

| Requisito | Pruebas existentes / cobertura efectiva | Nivel / procedencia | Brecha | Comprobación propuesta | Resultado esperado |
| --- | --- | --- | --- | --- | --- |
| Flujo autenticado, HOLD/BUY, dashboard | integration/test_live_api.py, test_live_runtime.py, test_dashboard.py; componentes conectados por bloques | I / transportes sintéticos; LSTM real en runtime | Exportar reconstrucción en una composición común | Nueva prueba con API autenticada, LiveRuntime aislado, LSTM CPU y exportación de tablas | STOPPED, START, NO_ORDER o ejecución reconciliada, proyección consistente |
| SELL, SL, TP, rechazo | test_live_signal_position.py, test_live_monitor_recovery.py, test_agent_lifecycle.py | I / días, forecast o HTTP sintéticos según prueba | Evidencia exportada SL/TP con LSTM real | Extender nueva composición; reutilizar SELL de dos días y rechazo existente | Una sola salida autorizada, rechazo conserva cartera |
| CP-01 timeout/503/429/418 | unit/test_market.py; test_agent_lifecycle.py; test_live_acquisition_controls.py; test_agent_failure_revision.py | U/I / HTTP y reloj controlados | Reunir resultados por caso, no duplicar lógica | Reejecutar selección y registrar nodeids | Reintentos acotados, pausa, cooldown persistente/revisión, recuperación sin autorización indebida |
| CP-02 ticker/vela/UTC/referencia | test_agent_orchestration.py; test_live_clock.py; test_live_signal_position.py; test_market_service.py | U/I / relojes y datos sintéticos | Resultado consolidado | Reejecutar; distinguir WAITING_DAILY_REFERENCE de FAILED | Ninguna ejecución con datos inválidos |
| CP-03 Ollama desconectado/tardío | unit/test_llm.py; test_live_preparation.py; test_agent_validation.py | U/I / MockTransport | Trazabilidad de combinación | Reejecutar | Sin propuesta válida, sin ejecución |
| CP-04 JSON/schema/herramientas | unit/test_llm.py, test_llm_grounded.py; test_agent_validation.py | U/I / respuestas controladas | Reunir rechazo y presupuesto | Reejecutar sin reemplazar validadores | Rechazo sin reparación ni bypass |
| CP-05 claves administrativas/gateway | test_security.py, test_security_revision.py, test_agent_api_security.py | I / ASGI autenticado, credenciales sintéticas | Resultado contemporáneo | Reejecutar cookies, CSRF, Origin, Host, revocación, secretos y contratos negativos | 401/403 antes de efectos; logs sanitizados |
| CP-06 saldo/costos/Decimal | unit/test_risk.py, test_risk_revision.py; test_paper_broker.py, test_paper_boundaries.py; test_agent_lifecycle.py | U/I / broker real, entradas sintéticas | Consolidar conservación | Reejecutar reglas/riesgo/broker; exportar cartera nueva | Sin efectivo/BTC negativos ni movimiento tras rechazo |
| CP-07 duplicados y concurrencia | test_paper_broker.py, test_paper_revision.py; test_agent_orchestration.py; test_agent_execution_history.py | I / SQLite temporal | Resultado contemporáneo | Reejecutar concurrencia y nueva repetición de ciclo | Un recibo/ejecución, sin doble contabilidad |
| CP-08 reinicio | test_agent_extended.py, test_agent_failure_revision.py; test_live_process_recovery.py, test_live_monitor_recovery.py, test_live_database.py | I / procesos y SQLite aislados | Evidencia contemporánea de terminación y exclusión | Reutilizar workers existentes; exportar estados antes/después | STOPPED, generaciones nuevas, reservas recuperadas, capital/ledger/restricciones conservados |
| CP-09 STOP | test_agent_extended.py, test_agent_orchestration.py, test_live_authorization.py, test_live_preparation.py; scripts/dashboard-016.1-browser.mjs | I/B / controlado | Nueva ejecución de botón real sin sobrescribir originales | Copia de script browser con destino 018.A; reutilizar barreras de preparación/mercado/inferencia/transacción | Límite efectivo respetado; posición no liquidada por STOP |
| Navegador avanzado 012/016 | scripts/dashboard-016.1-browser.mjs; frontend/tests/dashboard.test.mjs | B/U / interfaz real, backend de prueba | Dos pestañas, red lenta, logout pendiente, revocación cruzada | Ampliar CDP existente donde viable; procedimiento manual exacto si queda pendiente | Incertidumbre visible, respuestas obsoletas ignoradas, sin POST por polling |
| LSTM/Qwen congelados | test_forecasting.py; test_forecasting_persistence.py; test_llm_grounded.py; cinco artefactos e identidad 017.C | U/I / CPU, fixtures no TE; Ollama simulado | Evidencia nueva del flujo común | Usar LSTM original y perfil grounded-v1 intactos | Sin entrenamiento, TE ni inferencia Qwen auténtica |
| ACAD-01..05 / veinte ciclos | rúbrica literal y ciclo 015.B.1; evaluación 017.B.3 auténtica | Evidencia histórica y operativa previa | Criterios propuestos y revisión del ciclo existente | Inspección de JSON en lectura, sin abrir cartera | Sin puntos asignados; ninguna fixture cuenta como ciclo auténtico |

La cobertura efectiva queda limitada por las aserciones de cada prueba; un
resultado satisfactorio de un bloque no aprueba automáticamente todo el CP.
El informe final identificará explícitamente brechas y comprobaciones pendientes.

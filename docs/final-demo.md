# Guion de demostración Paper Trading — diez minutos

Actividad pendiente de realizar por la responsable ante el profesor. Esta consolidación no inició servicios ni una inferencia nueva. La reconstrucción registrada de 018.B se distingue de una nueva decisión en vivo. Usar el entorno aprobado y los comandos siguientes posteriormente, sin ejecutar scripts de auditoría ni repetir backtests.

## Preparación previa

Revisar puertos 11434/8000/5173 libres, C: ≥4 GiB, modelos originales y Qwen3 exacto ya instalados. El guard exige tres muestras con RAM disponible ≥4.75 GiB antes de carga y suelo 1.5 GiB. No iniciar procesos ajenos ni cambiar reloj. Conservar base y manifiesto existentes. Para una copia nueva sin esos archivos la factory inicializa una cartera nueva; no copiar ni reinicializar la cartera operativa. Instalación y recursos: [README](../README.md).

Terminal PowerShell desde la raíz:

```powershell
Set-Location D:\GitHub\btc-trading-agent
& .\scripts\start-ollama.ps1
& .\scripts\start-live-paper-backend.ps1
```

Introducir ADMIN_AUTH_SECRET y LLM_GATEWAY_API_KEY independientes (token_urlsafe(32)); no mostrarlos en proyección ni guardarlos en capturas. La terminal backend queda ocupada. Segunda terminal:

```powershell
Set-Location D:\GitHub\btc-trading-agent\frontend
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Abrir `http://127.0.0.1:5173`, autenticarse con ADMIN_AUTH_SECRET. Arranque conserva STOPPED y no pulsa START. La API usa loopback, un worker, sin reload; el frontend solo se conecta al backend. Si el entorno falla, explicar el bloqueo y usar evidencias preservadas; no fingir una demo en vivo completada.

## Recorrido cronometrado

| Minuto | Acción de la responsable | Explicación/evidencia |
| --- | --- | --- |
| 0–1 | Login y Resumen | Solo dinero virtual; patrimonio/cash/BTC, estado y fecha de observación |
| 1–2 | Mercado y predicción | MEXC público, vela cerrada UTC, OHLC, SMA20, distancia y volatilidad; distinguir datos persistidos de nueva cotización |
| 2–3 | Mostrar predicción vinculada | 21 cierres → 20 rendimientos → tres LSTM CPU → retorno continuo, sin probabilidad |
| 3–5 | Inteligencia y decisiones | Reconstruir ciclo aprobado 090dcefc-26e1-4697-a448-a7f4d96bba02: fechas, herramientas, propuesta y referencia |
| 5–6 | Riesgo y recibo | HOLD_CASH, riesgo NOT_APPLICABLE legítimo, NO_ORDER; no inventar autorización de compra o cantidad |
| 6–7 | Operaciones y patrimonio | Cero órdenes/posiciones, 50000 USDT antes/después; reconciliación y cuatro snapshots de la evidencia 018.B |
| 7–8 | Sistema, controles y STOP | Explicar START, PAUSE, STOP y generación; confirmar STOP sin liquidar ni borrar cartera |
| 8–9 | Resultados históricos | Comparar cinco estrategias y costos; +8.6181%/+4.2566%, sin +20% ni aporte Qwen robusto |
| 9–10 | Escenarios y límites | Mostrar cobertura CP-01..09 y distinguir pruebas controladas de operación auténtica; cerrar con los pendientes académicos |

START solo si corresponde a una fecha elegible aún no procesada y se desea una nueva ejecución virtual durante la demostración. No forzar duplicados ni cambiar scheduler 00:05 UTC. Si ya existe el ciclo de esa fecha, recorrer su decisión persistida sin prometer inferencia nueva; una pantalla en vivo que reconstruye evidencia previa no es una nueva decisión en vivo.

## Decisión auténtica aprobada para reconstruir

Vela 2026-12-01; objetivo 2026-12-02; COMPLETED/HOLD_CASH/NO_ORDER. Pronóstico **+0.022074413330604634%**, cierre BTC **59699.69**, SMA20 **62266.3135**: pronóstico bajo umbral y cierre bajo SMA20. Duración comunicada **45.594 s**. Herramientas auténticas `get_market_snapshot`, `get_portfolio_state`, `get_reference_signal`. Qwen seleccionó la opción grounded; el backend redacta las razones seleccionables. Capital 50000 USDT, BTC 0, cartera final STOPPED.

[Informe auténtico](validation-018b-review.md), [resumen](evidence/validation-018b/summary.json), [exportación](evidence/validation-018b/final-readonly.json) y [captura de decisión](evidence/validation-018b/validation-018b-decision.png). La duración procede del registro comunicado; los timestamps preservados no se corrigen retrospectivamente.

## Nueve escenarios controlados ya verificados

Mostrar la [matriz de cobertura](evidence/validation-018a/coverage-plan.md) y los resultados del [informe 018.A](validation-018a-review.md), sin provocar fallos durante la demo:

1. CP-01 API sin respuesta/rate limit: reintentos acotados, cooldown y pausa según error.
2. CP-02 datos atrasados: rechazo por frescura/coherencia, sin ejecución.
3. CP-03 Ollama detenido: sin propuesta válida ni orden.
4. CP-04 JSON inválido: rechazo sin reparación ni bypass.
5. CP-05 clave incorrecta: 401/403 antes de efectos.
6. CP-06 saldo insuficiente: rechazo y conservación contable.
7. CP-07 duplicado: idempotencia, sin doble movimiento.
8. CP-08 reinicio: recuperación conservadora, cartera preservada.
9. CP-09 STOP: fases mercado/inferencia/finanzas, generación inválida sin ejecución posterior indebida.

## Apagado seguro

Confirmar STOP en la interfaz, cerrar sesión, Ctrl+C en terminales frontend y backend. Desde raíz:

```powershell
& .\scripts\stop-ollama.ps1
```

Solo detiene el proceso propio validado por identidad; no matar procesos ajenos. Cerrar sesión/pestaña no sustituye STOP ni cierre del servidor. No borrar base, locks, eventos ni modelos para preparar otra demostración.

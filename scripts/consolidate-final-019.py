"""Write final presentation from local approved version evidence; no services."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
versions = json.loads((ROOT / "docs/evidence/final-019/versions.json").read_text("utf-8"))


def table(rows):
    return "\n| Tecnología | Versión exacta | Función dentro del proyecto |\n| --- | --- | --- |\n" + "\n".join(
        "| " + " | ".join(row) + " |" for row in rows
    ) + "\n"


def frontend(name):
    v = versions["frontend"][name]
    return f"{v['installed']} instalada y lock; rango {v['declared']}"


readme = """# BTCUSDT AI Trading Agent

Aplicación académica que observa **BTCUSDT Spot de MEXC**, pronostica el rendimiento diario con un ensemble LSTM y consulta Qwen3 local para proponer decisiones. Un motor determinista controla el riesgo y un broker simula exclusivamente con **dinero virtual**. Interfaz en español, ejecución local Windows y persistencia SQLite.

**018.C/D y 019 consolidadas, pendientes de auditoría final externa.** 018.A y 018.B aprobadas independientemente según comunicación de la responsable. La demostración de diez minutos ante el profesor permanece pendiente; sin calificación atribuida.

[Entregables](docs/final-delivery.md) · [Arquitectura](docs/final-architecture.md) · [Estrategia](docs/final-strategy.md) · [Modelo](docs/final-model-report.md) · [Demostración](docs/final-demo.md)

## Características implementadas

- Velas diarias UTC cerradas; validación de reloj, frescura y continuidad; SMA20, distancia y volatilidad20.
- LSTM congelado de tres semillas, CPU y escaladores originales sin reajuste.
- Qwen3 local con tres herramientas de lectura y propuesta estructurada. El LLM propone; riesgo autoriza cantidad; Paper Broker ejecuta.
- Riesgo 1%, SL 4%, TP 8%, exposición máxima 50%, pérdida diaria máxima 2%; long-only, sin apalancamiento.
- Cinco vistas responsivas, autenticación, START/PAUSE/STOP, trazabilidad y recuperación conservadora.
- Scheduler diario 00:05 UTC e idempotencia por vela; dashboard de lectura persistida mediante polling REST.

## Interfaz de la aplicación

Capturas existentes, sin nuevas imágenes ni inferencias. **018.B: Live Paper auténtico**, cartera virtual detenida. **016 y 018.A: pruebas controladas con datos sintéticos**, sus importes y predicciones no son resultados operativos.

![Dashboard principal y portafolio virtual](docs/evidence/validation-018b/validation-018b-resumen.png)
*018.B auténtica: 50000 USDT, STOPPED y controles del agente.*

![Mercado con gráfico OHLC, SMA20 y predicción LSTM](docs/evidence/dashboard-016-mercado.png)
*016 controlada: mercado, indicadores y predicción en una vista.*

![Decisión de IA y trazabilidad persistida](docs/evidence/validation-018b/validation-018b-decision.png)
*018.B auténtica: decisión registrada; consultar sus detalles y herramientas en la aplicación.*

![Operaciones y riesgo de la cartera virtual](docs/evidence/validation-018b/validation-018b-finanzas.png)
*018.B auténtica: cero órdenes; HOLD_CASH no es una compraventa.*

![Historial de operaciones en escenario controlado](docs/evidence/dashboard-016-operaciones.png)
*016 controlada: presentación del historial y riesgo con datos de prueba.*

![Estado del sistema y eventos del agente](docs/evidence/dashboard-016-sistema.png)
*016 controlada: dependencias y eventos; controles también visibles en Resumen.*

<img src="docs/evidence/validation-018a/validation-018a-resumen-mobile.png" alt="Resumen móvil del dashboard en prueba controlada 018.A" width="340">

*018.A controlada: diseño móvil. No se localizó captura existente del login; se omite.*

## Arquitectura

```mermaid
flowchart LR
  UI[React autenticado] --> API[FastAPI REST]
  API --> O[Orquestador]
  M[MEXC público: velas cerradas] --> L[LSTM CPU]
  L --> C[Contexto verificado]
  C --> Q[Qwen3 local y herramientas de lectura]
  Q --> P[Propuesta estructurada]
  P --> R[Riesgo determinista]
  R --> B[Paper Broker]
  B --> DB[(SQLite)]
  DB --> API
  O --> C
  O --> R
```

[Flujo completo, controles humanos y procedencias](docs/final-architecture.md).

## Tecnologías utilizadas

Fuentes: [requirements.txt](backend/requirements.txt), [requirements-dev.txt](backend/requirements-dev.txt), [package.json](frontend/package.json), [package-lock.json](frontend/package-lock.json), metadatos instalados y [registro de versiones](docs/evidence/final-019/versions.json). Se distinguen rangos de compatibilidad de versiones instaladas. Sin actualizaciones ni consultas de versiones recientes. Las versiones originales de entrenamiento no confirmadas se distinguen en el [contrato](docs/model-contract.md).

### Frontend
"""
readme += table([
    ("React / React DOM", frontend("react"), "Interfaz y renderizado"),
    ("TypeScript", frontend("typescript"), "Tipado y compilación"),
    ("Vite", frontend("vite"), "Servidor local y build"),
    ("Node.js", "24.22.1; entorno aprobado", "Runtime y pruebas nativas"),
    ("npm", "11.6.2; entorno aprobado", "Instalación con lockfile"),
    ("@vitejs/plugin-react", frontend("@vitejs/plugin-react"), "Integración React/Vite"),
    ("SVG / CSS", "Estándares web; sin paquete versionado", "Gráficas propias y responsive; sin biblioteca gráfica externa"),
])
readme += "\nNode/npm: [registro aprobado](docs/evidence/security-012.1-verification.json). Tipos y demás dependencias directas están desglosados en el registro de versiones.\n\n### Backend y base de datos\n"
readme += table([(name, versions['backend_installed'][key] + " instalada y fijada", purpose) for name,key,purpose in [
    ("Python","python","Runtime (3.12 explícito)"), ("FastAPI","fastapi","API REST"),
    ("Uvicorn","uvicorn","Servidor ASGI"), ("Pydantic","pydantic","Contratos y validación"),
    ("SQLAlchemy","sqlalchemy","Persistencia"), ("Alembic","alembic","Migraciones"),
    ("HTTPX","httpx","MEXC público y Ollama local")]] + [
    ("SQLite", versions['backend_installed']['sqlite'] + "; biblioteca del Python instalado", "Base local; puede variar en otra distribución Python")])
readme += "\n### Machine Learning y Deep Learning\n"
readme += table([(name,versions['backend_installed'][key]+" instalada y fijada",purpose) for name,key,purpose in [
    ("PyTorch","torch","LSTM congelado CPU; wheel Windows fijado"), ("NumPy","numpy","Transformaciones"),
    ("scikit-learn","scikit-learn","StandardScaler y referencia lineal"), ("Joblib","joblib","Carga de escaladores")]] + [
    ("pandas","No instalada ni declarada en runtime; versión académica no acreditada","No es dependencia de ejecución")])
readme += "\n### Inteligencia artificial\n"
readme += table([
    ("Ollama","0.40.19; entorno aprobado","Inferencia local CPU, nube deshabilitada"),
    ("Qwen3","qwen3:4b-instruct-2507-q4_K_M","Selección grounded; backend redacta los textos seleccionables"),
    ("Cuantización / contexto","Q4_K_M / 2048 tokens","Perfil grounded-v1; salida máxima 512 tokens; temperatura 0"),
])
readme += "\n[Perfil e identidad congelada](config/llm-qwen3-4b-2048-grounded-v1.json) y [configuración local](config/llm.json).\n\n### Testing y calidad\n"
readme += table([
    ("pytest","9.2.0 instalada y fijada","Pruebas backend"), ("Ruff","0.17.6 instalada y fijada","Lint/formato Python"),
    *[(n,frontend(n),p) for n,p in [('eslint','Lint frontend'),('typescript-eslint','Reglas TypeScript'),('@eslint/js','Configuración ESLint'),('eslint-plugin-react-hooks','Reglas hooks'),('eslint-plugin-react-refresh','Actualización React')]],
    ("node:test","Integrado en Node 24.22.1","47 pruebas frontend aprobadas; loader TypeScript propio"),
    ("Vitest","No instalado ni declarado","No utilizado"),
    ("Chrome / CDP","Versión no acreditada aquí","Navegador aprobado; sin Playwright añadido"),
])
readme += "\n### Infraestructura e integración\n"
readme += table([
    ("MEXC API","Spot REST v3","Cuatro GET públicos; sin claves de trading"),
    ("Git","2.52.0.windows.1 instalada","Versionado; sin escritura Git en esta consolidación"),
    ("GitHub Actions","Servicio sin versión semántica; checkout@v4, setup-python@v5, setup-node@v4","CI mínimo Windows configurado; pendiente de ejecución remota"),
])
readme += r"""
## Resultados financieros y predictivos

Evaluación histórica auténtica: 486 fechas (2025-07-09–2026-11-06), diez combinaciones, 4860 días-portafolio y 972 inferencias. Capital inicial virtual: 50000 USDT por cartera. Slippage adverso 0.05% por lado; comisión oficial 0%, sensibilidad 0.05% por lado.

| Estrategia | Retorno oficial | Retorno sensibilidad |
| --- | ---: | ---: |
| LLM Agent | +8.6181% | +4.2566% |
| LSTM Reference | +7.4984% | +6.2359% |
| Linear Reference | +0.0558% | −1.3081% |
| Cash | 0% | 0% |
| Buy & Hold | −30.4047% | −30.4395% |

**No se alcanzó +20% ni se demostró robustez del aporte de Qwen.** LSTM supera lineal en MAE, RMSE y retorno con costos en ambos escenarios; no supera Zero Return en MAE. [PnL, drawdown, win rate y costos](docs/final-strategy.md) · [Reporte predictivo](docs/final-model-report.md).

Dos ciclos Live Paper auténticos únicos; último objetivo 2026-12-02: COMPLETED / HOLD_CASH / NO_ORDER, 50000 USDT antes/después y STOPPED. Son distintos de los históricos. La responsable comunica aceptación de veinte ciclos mediante históricos auténticos más demostración Live Paper; la demo ante el profesor sigue pendiente.

## Instalación

Windows/PowerShell, Python 3.12.10, Node 24.22.1 y npm 11.6.2, CPU y al menos 4 GiB libres en C:. Mantener dependencias, temporales y cachés en D:. Los guards verifican además memoria de inferencia. Comandos para una **copia nueva**; no reinstalar el entorno aprobado durante esta consolidación:

```powershell
Set-Location D:\GitHub\btc-trading-agent
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --cache-dir D:\AI-Dev\cache\pip -r backend\requirements-dev.txt
Push-Location frontend
npm.cmd ci --cache D:\AI-Dev\cache\npm
Pop-Location
```

Pesos LSTM y escaladores incluidos. Ollama y pesos Qwen se preparan separadamente según el [procedimiento aprobado](docs/llm-integration.md); el ZIP no contiene el modelo completo Ollama. Los lanzadores esperan `D:\AI-Dev\ollama\app\ollama.exe` y modelos en `D:\AI-Dev\ollama\models`. Verificar identidad congelada; no sustituir el tag.

[.env.example](.env.example) documenta variables y no se carga automáticamente. Secretos solo en servidor: el lanzador pide ADMIN_AUTH_SECRET y LLM_GATEWAY_API_KEY independientes, formato token_urlsafe(32), en memoria. El login usa el secreto administrativo; la clave gateway es privada. Sin claves en React/VITE.

En una copia nueva sin base ni manifiesto, la factory aplica migraciones y crea una cartera de 50000 USDT virtuales, snapshot y STOPPED. Si ya existen, reabre y reconcilia sin restablecer capital. No borrar ni copiar parcialmente `data/runtime`; una creación incompleta requiere revisión. [Contrato de persistencia](docs/agent-live-paper.md).

## Arranque

Desde la raíz, PowerShell (backend ocupa su terminal y pide los secretos):

```powershell
& .\scripts\start-ollama.ps1
& .\scripts\start-live-paper-backend.ps1
```

En otra terminal:

```powershell
Set-Location D:\GitHub\btc-trading-agent\frontend
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Abrir `http://127.0.0.1:5173`; API `http://127.0.0.1:8000`, OpenAPI en `/docs`. Arrancar backend no pulsa START. Sin reload ni múltiples workers. No usar harness de auditoría para una demo ordinaria.

## Uso del dashboard

Login con el secreto administrativo introducido en backend. Resumen: cartera y controles; Mercado y predicción: velas/indicadores/pronóstico; Inteligencia y decisiones: propuesta/herramientas/riesgo; Operaciones y riesgo: historial/costos; Sistema y eventos: dependencias y errores. Las observaciones persistidas incluyen fecha y no equivalen a ticker en tiempo real.

START prepara y habilita la última vela elegible. PAUSE pausa nuevas decisiones y mantiene observación según contrato. STOP bloquea órdenes y conserva cartera, sin liquidar. Si la fecha ya está procesada, mostrar la decisión persistida sin forzar duplicados. Confirmar STOP; cerrar pestaña/sesión no detiene backend.

Apagado: confirmar STOP, cerrar sesión, Ctrl+C en frontend/backend y, desde la raíz, `& .\scripts\stop-ollama.ps1` para detener solo el proceso propio registrado. [Guion de diez minutos](docs/final-demo.md).

## Seguridad y Paper Trading

Solo USDT/BTC virtuales, Spot long-only; sin órdenes reales, cortos, apalancamiento ni claves MEXC privadas. Sesión HttpOnly/SameSite, CSRF, Host/Origin y gateway autenticado. Inferencia local CPU. Las herramientas solo leen contexto; sin comandos, secretos ni modificación de riesgo. Entradas externas tratadas como datos. [Seguridad y límites](docs/security.md).

## Entregables, validación y publicación

[Índice único de los cinco entregables](docs/final-delivery.md), matriz, evidencias, diagramas, informes, demo y publicación. CI: sintaxis Python y typecheck/lint/build frontend Windows, **pendiente de ejecución remota**; no prueba funcional backend. Build local aprobado de 018.A reutilizado. Sin nuevas suites ni builds en esta consolidación.

## Limitaciones

Sin garantía de beneficio; consulta académica previa de TE y posible conocimiento histórico de Qwen limitan generalización. Sin probabilidades calibradas/Brier, significancia estadística, Kelly, multiagentes ponderados, WebSocket, bracket/OCO o fills parciales. SL/TP no garantizan pérdida máxima ante gaps, bloqueos o indisponibilidad. [Matriz final](docs/final-compliance.md), [estado](docs/development-status.md) y [decisiones](docs/decisions.md).
"""
(ROOT / "README.md").write_text(readme, encoding="utf-8", newline="\n")

# Only the new consolidation paragraph is replaced; historical evidence stays intact.
lead = """## Consolidación final 018.C/D y 019 — pendiente de auditoría externa

La responsable comunica aprobación independiente de 018.A y 018.B en el prompt
final y autoriza consolidar 018.C/D y 019. Documentación, guion y entrega final
preparados sin cambios funcionales, nuevas pruebas, inferencias, servicios ni
Git de escritura. La demostración de diez minutos ante el profesor y publicación
por la responsable permanecen pendientes; CI configurado, pendiente ejecución
remota. No se asigna nota ni aprobación propia. Resolución académica: históricos
auténticos más demostración Live Paper para veinte ciclos, sin nuevos veinte
prospectivos. F01 cerrado y 017.C-R01 resuelto; límites preservados.
[Índice único](final-delivery.md), [matriz final](final-compliance.md) y
[nota nueva de preservación 018.B](final-consolidation-note.md).
Las entradas siguientes conservan antecedentes históricos y sus estados de etapa.

"""
for name in ("development-status.md", "decisions.md", "traceability.md",
             "academic-rubric.md", "requirements.md", "evaluation-protocol.md"):
    path = ROOT / "docs" / name
    content = path.read_text("utf-8")
    start = content.index("## Consolidaci")
    end = content.index("\n## ", start + 3)
    path.write_text(content[:start] + lead + content[end + 1:], encoding="utf-8", newline="\n")

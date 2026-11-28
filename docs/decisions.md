# Decisiones

Cada ADR distingue contexto, decisión, justificación, consecuencias y estado. Fuentes: instrucciones de la responsable, Prompt 003 y autorizaciones posteriores identificadas en cada decisión; no se atribuyen aprobaciones adicionales.

## ADR-001 — Arquitectura y alcance
**Estado: establecida.** Contexto: práctica final de Deep Learning para Finanzas. Decisión: monorepositorio React/TypeScript/Vite y backend modular Python 3.12/FastAPI, SQLite, PyTorch y Ollama local separado. Justificación: integración simple y auditable. Consecuencias: React solo accede al backend; no infraestructura distribuida ni DQN/DDQN obligatorio; ejecución exclusivamente Paper.

## ADR-002 — Contrato congelado
**Estado: establecida.** Contexto: avances académicos 7–11. Decisión: conservar ensemble, transformaciones y estrategia de referencia descritos en [contrato](model-contract.md). Justificación: continuidad académica y prevención de leakage. Consecuencias: no reentrenar ni ajustar sobre TE; originales y evidencia del Avance 5 pendientes de verificación.

## ADR-003 — Seguridad y responsabilidad
**Estado: establecida.** Contexto: propuestas de un LLM sobre datos externos. Decisión: inferencia local, gateway con API key privada y riesgo determinista separado. Justificación: proteger secretos y control humano. Consecuencias: LLM sin autoridad de ejecución ni modificación de configuración; controles autenticados.

## ADR-004 — Parámetros y autenticación
**Estado: propuesta.** Contexto: aún no existe implementación. Decisión propuesta: exposición 50%, pérdida diaria 2%, antigüedad 24 h desde cierre, deslizamiento 0.05% por ejecución, hasta tres reintentos, estado inicial detenido; cookie HttpOnly de administrador con CSRF cuando corresponda y clave independiente del gateway. Justificación: punto inicial para revisión. Consecuencias: requieren aprobación; no constituyen configuración operativa.

## ADR-005 — Ejecución y evaluación
**Estado: propuesta / pendiente de verificación.** Contexto: comparar estrategias sin anticipación temporal. Propuesta: replay decide al cierre de t, ejecuta en apertura de t+1 y valora al cierre de t+1. Justificación: evitar precios retrospectivos. Consecuencias: convención Live Paper, periodo independiente y reglas del par pendientes de aprobación/verificación; no elegir fechas por rentabilidad.

## ADR-006 — Umbral de almacenamiento actualizado

**Actualización vigente — Prompt 005.1 (2026-11-28): establecida por autorización expresa y permanente de la responsable.** Contexto: Prompt 005 permitió 4 GiB para inicializar el frontend; tras su revisión externa satisfactoria, la responsable generalizó ese mínimo. Decisión: fijar **4 GiB libres en C:** como umbral operativo general, sustituyendo los 5 GiB anteriores. Justificación: adaptar el margen al almacenamiento disponible con autorización explícita. Consecuencias: conservar mediciones históricas, medir antes y después de instalaciones o descargas importantes y detener nuevas instalaciones si el espacio es inferior a 4 GiB o no puede medirse fiablemente. Mantener las demás precauciones de almacenamiento. No autoriza nuevas etapas ni instalaciones en Prompt 005.1.

Antecedente histórico, conservado sin convertirlo en el umbral vigente:

**Estado: establecida por autorización expresa de la responsable en la sección 16.** Contexto: limitaciones de almacenamiento; auditoría anterior reportó 5.56 GiB libres en C:. Decisión: reducir el mínimo operativo de C: de 10 GiB a **5 GiB**. Esta autorización prevalece sobre cualquier referencia anterior a 10 GiB. Considerar Prompt 002 completado satisfactoriamente bajo el umbral actualizado. Justificación: adaptar el margen al equipo disponible. Consecuencias: mantener dependencias, modelos, cachés, temporales y archivos pesados en D: siempre que sea técnicamente posible; verificar espacio antes y después de instalaciones y descargas importantes; priorizar inferencia CPU y evitar CUDA innecesario. No eliminar archivos personales ni modificar configuraciones globales sin autorización. Algunas herramientas y procesos del sistema pueden seguir necesitando C:. Esta decisión no autoriza instalaciones durante Prompt 003, que sigue siendo exclusivamente documental. El espacio histórico no sustituye una medición nueva antes de futuras instalaciones.

## ADR-007 — Tecnologías complementarias
**Estado: propuesta.** Contexto: herramientas de soporte aún no instaladas. Propuesta: Recharts, Uvicorn, Pydantic, Pydantic Settings, HTTPX, Joblib, SQLAlchemy, Alembic, APScheduler, Pytest, Ruff, ESLint y GitHub Actions; Decimal para dinero. Justificación: validación, persistencia y pruebas. Consecuencias: validar compatibilidad posteriormente, sin fijar versiones ahora.

Actualización de alcance en Prompt 005.1: ESLint ya fue autorizado, instalado y verificado como parte de la plantilla base de Prompt 005. Las demás tecnologías de esta propuesta conservan su estado pendiente; la aprobación del frontend no las aprueba automáticamente.

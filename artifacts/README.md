# Artefactos originales verificados — Prompt 010

**Aprobados en Prompt 010.2:** integración 010/010.1 y ADR-011 aprobados tras revisión
externa satisfactoria. Los cinco originales, manifiesto y fixture se conservan intactos;
se incorporan en el único commit local autorizado, sin push. No se incluyen CSV
completo, históricos TE o checkpoints con indicadores. Ollama es la siguiente etapa,
sin autorización para iniciarla en esta consolidación.

Los cinco archivos de `lstm-v1/` proceden del paquete autorizado del Avance 5 y
coinciden con los SHA-256 aprobados. El [manifiesto](lstm-v1/manifest.json) conserva
nombres, tamaños, hashes, arquitectura, metadatos y versiones originales conocidas
frente a las seleccionadas. Fixture de paridad en `backend/tests/fixtures/`, sin CSV
completo. El manifiesto conserva sus bytes aprobados en 010/010.1.

Carga explícita: todos los hashes antes de deserializar, torch CPU weights_only=True
y Joblib solo sobre bytes conocidos con Scikit-learn 1.6.1. Procedencia confiable no
garantiza seguridad absoluta de pickle. No cambiar artefactos ni actualizar hashes
para aceptar otros. [Procedimiento y resultados](../docs/forecasting-integration.md).

## Antecedentes previos a Prompt 010

Se esperan en la futura carpeta `lstm-v1/` los originales `lstm1_seed_101.pt`, `lstm1_seed_202.pt`, `lstm1_seed_303.pt`, `scaler_X_TR.joblib` y `scaler_y_TR.joblib`, procedentes de los avances académicos previos.

No hay binarios definitivos verificados. Incorporar después procedencia, versiones, metadatos y SHA-256 calculados sobre los originales; comprobar compatibilidad con el [contrato](../docs/model-contract.md). No generar pesos, escaladores ni hashes ficticios. Solo cargar artefactos de procedencia confiable: los formatos de serialización pueden ejecutar código al cargar. Los archivos .pt y .joblib aprobados podrán versionarse; no se configura Git LFS en esta etapa.

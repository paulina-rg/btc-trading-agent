# Artefactos pendientes

Se esperan en la futura carpeta `lstm-v1/` los originales `lstm1_seed_101.pt`, `lstm1_seed_202.pt`, `lstm1_seed_303.pt`, `scaler_X_TR.joblib` y `scaler_y_TR.joblib`, procedentes de los avances académicos previos.

No hay binarios definitivos verificados. Incorporar después procedencia, versiones, metadatos y SHA-256 calculados sobre los originales; comprobar compatibilidad con el [contrato](../docs/model-contract.md). No generar pesos, escaladores ni hashes ficticios. Solo cargar artefactos de procedencia confiable: los formatos de serialización pueden ejecutar código al cargar. Los archivos .pt y .joblib aprobados podrán versionarse; no se configura Git LFS en esta etapa.

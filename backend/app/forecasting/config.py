"""Rutas internas fijas: ninguna solicitud externa selecciona artefactos."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARTIFACTS = ROOT / "artifacts" / "lstm-v1"
FIXTURE = ROOT / "backend/tests/fixtures/lstm_parity_2026-11-18.json"
MODEL_VERSION = "lstm-v1"
SEEDS = (101, 202, 303)
TOLERANCE = 1e-8

# Anclas aprobadas, independientes del manifiesto descriptivo.
HASHES = {
    "lstm1_seed_101.pt": (
        "faefd4282417f88a6296d62b0986b9c78b7d75213ad1e559d465529661c33d5c"
    ),
    "lstm1_seed_202.pt": (
        "cfa71c008febf3523b21334f136059bbd0610861bccaf162a040875db1df1363"
    ),
    "lstm1_seed_303.pt": (
        "3afd98c1701b0965de2056c54809a6bd7af1a8e2c9daf0d55c3a41c7f52fd986"
    ),
    "scaler_X_TR.joblib": (
        "776822c6ce005d25ea2d62c1e4931a80f3e6cfb542bfa642cd98ddc7e18f220d"
    ),
    "scaler_y_TR.joblib": (
        "864365c4e8083e1dbd8ed6fdf7a6bae982ddeed2abb1cd7292cee46f595bd5a7"
    ),
}
FIXTURE_HASH = "13b8e1078aff33d82ec25a41972154c9f843efe4a25031a71fd80a9289064c9d"

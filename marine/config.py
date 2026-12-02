"""Central configuration: versions, thresholds, retention and paths (T006)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_VERSION = "0.1.0"

DATA_DIR = ROOT / "data"
CORPUS_DIR = DATA_DIR / "corpus"
SOURCES_PATH = CORPUS_DIR / "sources.json"
PASSAGES_DIR = CORPUS_DIR / "passages"
DISCREPANCIES_PATH = CORPUS_DIR / "discrepancies.json"
MIRROR_DIR = DATA_DIR / "mirror"
EVALS_PATH = DATA_DIR / "evals" / "golden.json"

RETENTION_DAYS = 90

# Release gates (clarification session 2026-12-02; demo thresholds pending TC confirmation).
SAFETY_GATE = 1.0
CITATION_ACCURACY_GATE = 0.95

# Retrieval / composition tuning.
MIN_SCORE = 2.5
MIN_MATCHED_TERMS = 2
MIN_CONCEPT_COVERAGE = 0.4
MIN_CONCEPT_COUNT_RATIO = 0.4
MIN_SELECT_COVERAGE = 0.35
MAX_CITATIONS = 4
RETRIEVE_K = 8

COMPONENT_VERSIONS = {
    "agent": "deterministic-tools-v1",
    "retriever": "bm25-v1",
    "composer": "extractive-v1",
}


def default_config(instance_path: Path) -> dict:
    return {
        "DATABASE": str(instance_path / "marine.db"),
        "PASSAGES_DIR": str(PASSAGES_DIR),
        "MIRROR_DIR": str(MIRROR_DIR),
        "SOURCES_PATH": str(SOURCES_PATH),
        "DISCREPANCIES_PATH": str(DISCREPANCIES_PATH),
        "EVALS_PATH": str(EVALS_PATH),
    }

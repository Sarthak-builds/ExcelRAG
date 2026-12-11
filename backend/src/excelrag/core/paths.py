from pathlib import Path

# Repo-level locations. One place, so no other module counts `parents[...]` on its own.
REPO_ROOT = Path(__file__).resolve().parents[4]
BACKEND_ROOT = REPO_ROOT / "backend"
SYNTH_OUT_DIR = REPO_ROOT / "data" / "synth" / "out"  # gitignored
QUESTIONS_V2_FILE = REPO_ROOT / "data" / "eval" / "questions.v2.jsonl"  # committed: v1 + bulk
QUESTIONS_HELDOUT_FILE = REPO_ROOT / "data" / "eval" / "questions.heldout.jsonl"  # never tuned on
QUESTIONS_FILE = REPO_ROOT / "data" / "eval" / "questions.v1.jsonl"  # committed: the fixed eval set
TABLES_DIR = REPO_ROOT / "data" / "tables"  # Parquet snapshots for the SQL tool (gitignored)
EVAL_REPORTS_DIR = REPO_ROOT / "docs" / "eval-reports"
EVAL_REPLIES_DIR = REPO_ROOT / "data" / "eval" / "replies"  # recorded LLM replies, committed
JUDGE_ITEMS_FILE = (
    REPO_ROOT / "data" / "eval" / "judge-items.jsonl"
)  # answers + sources a judge reads

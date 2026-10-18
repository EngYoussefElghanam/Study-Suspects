"""Static guarantees about public/private demo separation (frontend build is checked in CI)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "frontend/src/mocks/seed_rounds.json"
PRIVATE = ROOT / "frontend/server/fixtures/private_seed_rounds.json"


def test_seed_json_has_no_hidden_answers():
    data = json.loads(PUBLIC.read_text())
    private = json.loads(PRIVATE.read_text())
    forbidden = {"flawed_suspect", "hidden_answer_key", "answer_key", "misconception_logic"}
    for key, round_data in data.items():
        assert key in private
        assert not forbidden.intersection(round_data)
        assert round_data["submission_result"] is None
    assert "answer_key" in private["demo-tcp-handshake"]


def test_types_filename_correct_and_old_name_absent():
    assert (ROOT / "frontend/src/types/contracts.ts").is_file()
    assert not (ROOT / "frontend/src/types/contract.ts").exists()

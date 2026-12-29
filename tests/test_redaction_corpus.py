import json
from pathlib import Path

import pytest

from errsnap.sanitizer import Sanitizer


CORPUS = Path(__file__).parent / "fixtures" / "redaction_corpus.json"
CASES = json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_redaction_corpus(case):
    output = Sanitizer().redact(case["input"])
    for sensitive in case["must_not_contain"]:
        assert sensitive not in output
    for diagnostic in case["must_preserve"]:
        assert diagnostic in output

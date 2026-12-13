"""Write a review page's verdicts into ``library/index.json``.

    python library/review/apply.py selection.json

``selection.json`` is what the page's "Save selection.json" button writes. Only
the ``review`` field of known ids changes; unknown ids are skipped
(``figo.library.store.Library.review``).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from figo.library.store import Library

LIBRARY = Path(__file__).resolve().parent.parent


def main() -> None:
    selection = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    verdicts = selection.get("verdicts") or {}
    print(Library(LIBRARY).review(verdicts))


if __name__ == "__main__":
    main()

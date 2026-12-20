"""CLI: python -m ai_assistant.cli "How does GeoVision validate data?" """

from __future__ import annotations

import json
import sys

from .assistant import DocumentAssistant


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print('Usage: python -m ai_assistant.cli "your question"', file=sys.stderr)
        return 2
    result = DocumentAssistant().answer(" ".join(argv))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

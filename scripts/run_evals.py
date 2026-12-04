"""Evaluate the AI suggestions on the made-up pairs in evals/ (AC40).

Run from the repo root:
    python scripts/run_evals.py            saved replies (fixtures), no network
    python scripts/run_evals.py --live     live replies; needs ANTHROPIC_API_KEY and
                                           requirements-ai.txt. Never run in CI or tests.

Writes evals/results.md (or --output) and prints the same text.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))  # lets the script run without installing the package

from jobs import ai, ai_eval
from jobs.skills import load_skills


def live_replies(pairs: list[dict]) -> dict:
    """One live call per pair with the current prompt version. A failed call counts as
    an invalid reply, and its message is printed."""
    system = ai.load_prompt(ai.PROMPT_VERSION)
    replies = {}
    for pair in pairs:
        try:
            replies[pair["id"]] = ai.call_model(
                system, ai.build_user_message(pair["resume"], pair["job"])
            )
        except ai.AIError as error:
            print(f"{pair['id']}: call failed: {error}")
            replies[pair["id"]] = ""
    return replies


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate the AI suggestions (AC40).")
    parser.add_argument("--live", action="store_true",
                        help="call the live model (needs your own API key)")
    parser.add_argument("--pairs", type=Path, default=ai_eval.PAIRS_PATH)
    parser.add_argument("--saved", type=Path, default=ai_eval.SAVED_DIR)
    parser.add_argument("--output", type=Path, default=ROOT / "evals" / "results.md")
    args = parser.parse_args(argv)

    skills = load_skills()
    pairs = ai_eval.load_pairs(args.pairs)
    if args.live:
        if not ai.has_api_key():
            print(f"--live needs {ai.KEY_NAME} in the environment or .env. Nothing was run.")
            return 1
        results = {ai.PROMPT_VERSION: ai_eval.evaluate(pairs, live_replies(pairs), skills)}
    else:
        results = {
            version: ai_eval.evaluate(
                pairs, ai_eval.load_saved_replies(version, pairs, args.saved), skills
            )
            for version in ai_eval.saved_versions(args.saved)
        }

    text = ai_eval.render_markdown(results, ai.MODEL, date.today().isoformat(), args.live)
    args.output.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

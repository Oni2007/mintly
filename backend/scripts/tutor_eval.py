"""Tutor evaluation: how good is retrieval at each similarity threshold?

    docker compose exec backend python -m scripts.tutor_eval

For every question in tests/tutor_eval.yaml this embeds the question, finds the
best-matching lesson chunk, and records the cosine similarity. It then prints:

  1. each question with its similarity and the lesson it matched;
  2. a table of results at different thresholds;
  3. the range of thresholds that separates in-scope from out-of-scope best.

Use the table to pick TUTOR_MIN_SIMILARITY. No LLM is involved: this measures
only the retrieval step, which is the step that decides answer vs "not covered".
"""

from dataclasses import dataclass
from pathlib import Path

import yaml

from app.config import get_settings
from app.database import SessionLocal
from app.services.tutor import guardrail
from app.services.tutor.embeddings import get_embedder
from app.services.tutor.retrieval import search_chunks

EVAL_FILE = Path(__file__).resolve().parent.parent / "tests" / "tutor_eval.yaml"
THRESHOLDS = [round(0.40 + 0.025 * step, 3) for step in range(17)]  # 0.40 ... 0.80


@dataclass
class Scored:
    question: str
    in_scope: bool
    similarity: float
    matched_lesson: str
    expected: list[str]      # acceptable lessons (empty for out-of-scope)
    refused: bool            # True if the guardrail would stop it first

    @property
    def right_lesson(self) -> bool:
        return self.matched_lesson in self.expected


def load_eval_set() -> dict:
    return yaml.safe_load(EVAL_FILE.read_text(encoding="utf-8"))


def score_questions() -> list[Scored]:
    """Run retrieval for every evaluation question against the lessons in the database."""
    data = load_eval_set()
    embedder = get_embedder()
    scored: list[Scored] = []

    with SessionLocal() as db:
        for in_scope, items in ((True, data["in_scope"]), (False, data["out_of_scope"])):
            for item in items:
                expected = item.get("lesson", [])
                expected = [expected] if isinstance(expected, str) else list(expected)
                best = search_chunks(db, embedder.embed_query(item["question"]), top_k=1)[0]
                scored.append(
                    Scored(
                        question=item["question"],
                        in_scope=in_scope,
                        similarity=best.similarity,
                        matched_lesson=best.lesson.slug,
                        expected=expected,
                        refused=guardrail.is_investment_advice_request(item["question"]),
                    )
                )
    return scored


def rates_at(scored: list[Scored], threshold: float) -> tuple[float, float, float]:
    """(in-scope hit rate, out-of-scope rejection rate, overall accuracy) at a threshold.

    An in-scope question is a HIT when it clears the threshold AND matched the
    expected lesson. An out-of-scope question is correctly REJECTED when it
    falls below the threshold.
    """
    in_scope = [s for s in scored if s.in_scope]
    out_scope = [s for s in scored if not s.in_scope]
    hits = sum(s.similarity >= threshold and s.right_lesson for s in in_scope)
    rejections = sum(s.similarity < threshold for s in out_scope)
    return hits / len(in_scope), rejections / len(out_scope), (hits + rejections) / len(scored)


def main() -> None:
    scored = score_questions()
    configured = get_settings().tutor_min_similarity

    print("\nPER-QUESTION SIMILARITY (best-matching chunk)\n")
    for label, group in (("IN SCOPE", True), ("OUT OF SCOPE", False)):
        print(f"  {label}")
        for s in sorted((s for s in scored if s.in_scope is group), key=lambda s: -s.similarity):
            note = ""
            if s.in_scope and not s.right_lesson:
                note = f"   <-- expected {' or '.join(s.expected)}"
            if s.refused:
                note += "   <-- guardrail would refuse this first"
            print(f"    {s.similarity:.3f}  {s.matched_lesson:<24} {s.question}{note}")
        print()

    print("RESULTS BY THRESHOLD\n")
    print("  threshold   in-scope hit rate   out-of-scope rejected   overall")
    for threshold in THRESHOLDS:
        hit, reject, overall = rates_at(scored, threshold)
        marker = "   <-- configured" if abs(threshold - configured) < 1e-9 else ""
        print(f"    {threshold:.3f}          {hit:6.0%}                {reject:6.0%}           {overall:6.0%}{marker}")

    lowest_in = min(s.similarity for s in scored if s.in_scope)
    highest_out = max(s.similarity for s in scored if not s.in_scope)
    print(f"\n  Lowest in-scope similarity:      {lowest_in:.3f}")
    print(f"  Highest out-of-scope similarity: {highest_out:.3f}")
    if highest_out < lowest_in:
        print(
            f"  Any threshold between {highest_out:.3f} and {lowest_in:.3f} separates the two groups perfectly.\n"
            f"  The midpoint is {(highest_out + lowest_in) / 2:.3f}."
        )
    else:
        print("  The groups overlap: no threshold is perfect. Pick the row with the best overall score.")
    hit, reject, overall = rates_at(scored, configured)
    print(
        f"\n  At the configured TUTOR_MIN_SIMILARITY={configured}: "
        f"hit rate {hit:.0%}, rejection rate {reject:.0%}, overall {overall:.0%}\n"
    )


if __name__ == "__main__":
    main()

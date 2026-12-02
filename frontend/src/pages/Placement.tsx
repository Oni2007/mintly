// Onboarding placement quiz: 8 questions across the five Level 1 topics.
// The result recommends a first lesson and lets the student skip known topics.

import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Answer, api, PlacementResult, Quiz } from "../api";
import { useAuth } from "../auth";
import QuizForm from "../components/QuizForm";
import { formatPct } from "../format";
import { useTitle } from "../hooks";

export default function Placement() {
  useTitle("Placement quiz");
  const { refreshUser } = useAuth();
  const navigate = useNavigate();
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [result, setResult] = useState<PlacementResult | null>(null);
  const [toSkip, setToSkip] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api.placementQuiz().then(setQuiz).catch(() => setError("The quiz could not be loaded. Reload the page to try again."));
  }, []);

  const submit = async (answers: Answer[]) => {
    const placement = await api.submitPlacement(answers);
    setResult(placement);
    // Topics the student already knows are ticked for skipping by default.
    setToSkip(placement.topics.filter((topic) => topic.known).map((topic) => topic.slug));
    await refreshUser();
    window.scrollTo({ top: 0, behavior: "smooth" });
    return placement.results;
  };

  const toggleSkip = (slug: string) =>
    setToSkip((current) => (current.includes(slug) ? current.filter((s) => s !== slug) : [...current, slug]));

  /** Save the skip choices, then open the first lesson that is NOT being skipped. */
  const start = async () => {
    if (!result) return;
    setSaving(true);
    try {
      if (toSkip.length > 0) await api.skipTopics(toSkip);
      const first = result.topics.find((topic) => !toSkip.includes(topic.slug));
      navigate(first ? `/lessons/${first.slug}` : "/quiz/level/1");
    } catch {
      setError("Your choices could not be saved. Try again.");
      setSaving(false);
    }
  };

  if (error && !quiz) return <p className="form-error">{error}</p>;
  if (!quiz) return <p className="page-loading">Loading…</p>;

  const knownCount = result?.topics.filter((topic) => topic.known).length ?? 0;
  const firstLesson = result?.topics.find((topic) => !toSkip.includes(topic.slug));

  return (
    <div className="page page-narrow">
      <div>
        <h1>{quiz.title}</h1>
        {!result && <p className="lead">{quiz.description}</p>}
      </div>

      {result && (
        <section className="result" data-testid="placement-result" style={{ display: "block" }}>
          <h2>
            You got {result.correct_count} of {result.total} ({formatPct(result.score_pct)})
          </h2>
          <p>
            {result.recommended_title ? (
              <>
                Start with <strong>{result.recommended_title}</strong>.
              </>
            ) : (
              <>You know all five topics. You can go straight to the Level 1 quiz.</>
            )}
            {knownCount > 0 && " Tick the topics you want to skip. A skipped lesson is marked as completed, and you can still open it."}
          </p>

          <ul className="topic-list">
            {result.topics.map((topic) => (
              <li key={topic.slug}>
                <div>
                  <strong>{topic.title}</strong>
                  <span className="muted">
                    {topic.correct} of {topic.total} correct
                  </span>
                </div>
                {topic.known ? (
                  <label className="skip-toggle">
                    <input type="checkbox" checked={toSkip.includes(topic.slug)} onChange={() => toggleSkip(topic.slug)} />
                    Skip, I know this
                  </label>
                ) : (
                  <span className="tag">To learn</span>
                )}
              </li>
            ))}
          </ul>

          {error && <p className="form-error" role="alert">{error}</p>}
          <div className="button-row">
            <button type="button" className="btn btn-primary" onClick={start} disabled={saving}>
              {firstLesson ? `Start: ${firstLesson.title}` : "Go to the Level 1 quiz"}
            </button>
            <Link to="/" className="btn btn-secondary">
              Go to dashboard
            </Link>
          </div>
        </section>
      )}

      <QuizForm name="placement" questions={quiz.questions} submitLabel="See my result" allowUnsure onSubmit={submit} />

      {!result && (
        <p className="muted">
          <Link to="/">Skip the quiz for now</Link>
        </p>
      )}
    </div>
  );
}

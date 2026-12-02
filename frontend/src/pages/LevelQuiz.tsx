// Level quiz. Scoring 70% or higher unlocks the next level, or completes the
// course when this is the last level.
//
// A failed attempt does not reveal the correct answers: the server withholds
// them, so the page shows which answers were wrong and which lessons to revise.

import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Answer, api, ApiError, LevelQuizResult, Quiz } from "../api";
import { useAuth } from "../auth";
import QuizForm from "../components/QuizForm";
import Stamp from "../components/Stamp";
import { formatPct } from "../format";
import { useTitle } from "../hooks";
import { useToast } from "../toast";

export default function LevelQuiz() {
  const { level: levelParam = "1" } = useParams();
  const level = Number(levelParam);
  useTitle(`Level ${level} quiz`);
  const { refreshUser } = useAuth();
  const toast = useToast();
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [result, setResult] = useState<LevelQuizResult | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setQuiz(null);
    setResult(null);
    setError("");
    api
      .levelQuiz(level)
      .then(setQuiz)
      .catch((caught) => setError(caught instanceof ApiError ? caught.message : "The quiz could not be loaded."));
  }, [level]);

  const submit = async (answers: Answer[]) => {
    const graded = await api.submitLevelQuiz(level, answers);
    setResult(graded);
    if (graded.passed) await refreshUser(); // the rest of the app now knows about the new level
    if (graded.newly_unlocked) toast(`Level ${graded.unlocked_level} unlocked`);
    window.scrollTo({ top: 0, behavior: "smooth" });
    return graded.results;
  };

  if (error) {
    return (
      <div className="notfound">
        <h1>This quiz is not available yet</h1>
        <p className="lead" style={{ margin: "0 auto 22px" }}>{error}</p>
        <Link to="/learn" className="btn btn-primary">
          See all lessons
        </Link>
      </div>
    );
  }
  if (!quiz) return <p className="page-loading">Loading…</p>;

  return (
    <div className="page page-narrow">
      <div>
        <p className="crumb">
          <Link to="/learn">Learn</Link> / Level {level}
        </p>
        <h1>{quiz.title}</h1>
        {!result && <p className="lead">{quiz.description}</p>}
      </div>

      {result && (
        <section className="result" data-testid="level-quiz-result">
          <div className="result-score">
            <span className="figure">
              {result.correct_count}/{result.total}
            </span>
            {result.passed ? (
              <Stamp large fresh>
                Passed
              </Stamp>
            ) : (
              <Stamp large tone="amber">
                Not yet
              </Stamp>
            )}
          </div>
          <div className="result-body">
            <h2>
              You scored {result.correct_count} of {result.total} ({formatPct(result.score_pct)})
            </h2>
            {result.course_completed ? (
              <p>
                <strong>You have completed the course.</strong> All three levels are done. The lessons and the tutor stay
                open for revision.
              </p>
            ) : result.passed ? (
              <p>
                <strong>
                  {result.newly_unlocked ? `Level ${result.unlocked_level} unlocked!` : `You passed. Level ${result.unlocked_level} is unlocked.`}
                </strong>{" "}
                Its lessons are open on the Learn page.
              </p>
            ) : (
              <p>
                You need {formatPct(result.pass_pct)} to pass. Correct answers are shown only after you pass, so revise
                the lessons below and try again. Every attempt is saved, and you can retry as often as you like.
              </p>
            )}

            {result.revise.length > 0 && (
              <>
                <p style={{ marginBottom: 4 }}>
                  <strong>Worth revising</strong>
                </p>
                <ul className="revise-list">
                  {result.revise.map((lesson) => (
                    <li key={lesson.slug}>
                      <Link to={`/lessons/${lesson.slug}`}>{lesson.title}</Link>
                    </li>
                  ))}
                </ul>
              </>
            )}

            <div className="button-row">
              <Link to="/learn" className="btn btn-primary">
                {result.passed && !result.course_completed ? `Open Level ${result.unlocked_level}` : "Back to Learn"}
              </Link>
              <Link to="/" className="btn btn-secondary">
                Dashboard
              </Link>
            </div>
          </div>
        </section>
      )}

      <QuizForm
        key={level}
        name={`level-${level}`}
        questions={quiz.questions}
        submitLabel="Submit quiz"
        onSubmit={submit}
        onRetry={() => setResult(null)}
      />
    </div>
  );
}

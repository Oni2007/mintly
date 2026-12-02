// One quiz component for all three quiz types (placement, lesson, level).
//
// Before submitting: radio buttons and a progress line. After submitting: the
// same questions, marked. The correct answers only arrive from the server after
// submit. On a failed LEVEL quiz the server withholds them (correct_answer is
// null), so the form then shows only which of your answers were right or wrong.

import { FormEvent, useState } from "react";
import { Answer, ApiError, PublicQuestion, QuestionResult } from "../api";

interface Props {
  name: string; // unique per quiz on the page, used for radio group names
  questions: PublicQuestion[];
  submitLabel: string;
  /** Adds an "I'm not sure" choice, so placement results are not skewed by guessing. */
  allowUnsure?: boolean;
  /** Sends the answers and returns the per-question results. */
  onSubmit: (answers: Answer[]) => Promise<QuestionResult[]>;
  onRetry?: () => void;
}

const UNSURE = -1;

export default function QuizForm({ name, questions, submitLabel, allowUnsure, onSubmit, onRetry }: Props) {
  const [choices, setChoices] = useState<Record<number, number>>({});
  const [results, setResults] = useState<QuestionResult[] | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const answeredCount = Object.keys(choices).length;
  const allAnswered = answeredCount === questions.length;

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!allAnswered) {
      setError(`Answer all ${questions.length} questions first. ${questions.length - answeredCount} to go.`);
      return;
    }
    setError("");
    setSubmitting(true);
    try {
      const answers = questions.map((q) => (choices[q.index] === UNSURE ? null : choices[q.index]));
      setResults(await onSubmit(answers));
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Could not check your answers. Try again.");
    } finally {
      setSubmitting(false);
    }
  };

  const retry = () => {
    setChoices({});
    setResults(null);
    onRetry?.();
  };

  return (
    <form className="quiz" onSubmit={handleSubmit}>
      {results === null && (
        <div className="quiz-progress" aria-live="polite">
          <span>
            {answeredCount} of {questions.length} answered
          </span>
          <div className="meter" aria-hidden="true">
            <span style={{ width: `${(100 * answeredCount) / questions.length}%` }} />
          </div>
        </div>
      )}

      {questions.map((question, position) => {
        const result = results?.find((r) => r.index === question.index);
        return (
          <fieldset key={question.index} className="question" disabled={results !== null}>
            <legend>
              <span className="question-number">{position + 1}</span>
              {question.question}
            </legend>

            {question.options.map((option, optionIndex) => {
              const isMine = result?.your_answer === optionIndex;
              let state = "";
              let tag = "";
              if (result) {
                if (result.correct_answer === optionIndex) {
                  state = "is-correct";
                  tag = isMine ? "Your answer, correct" : "Correct answer";
                } else if (isMine) {
                  // Either the key is shown and this is not it, or the key is
                  // withheld and the server only told us right or wrong.
                  state = result.is_correct ? "is-correct" : "is-wrong";
                  tag = result.is_correct ? "Your answer, correct" : "Your answer";
                }
              }
              return (
                <label key={optionIndex} className={`option ${state}`}>
                  <input
                    type="radio"
                    name={`${name}-${question.index}`}
                    checked={choices[question.index] === optionIndex}
                    onChange={() => setChoices({ ...choices, [question.index]: optionIndex })}
                  />
                  <span>{option}</span>
                  {tag && <span className="option-tag">{tag}</span>}
                </label>
              );
            })}

            {allowUnsure && (
              <label className="option option-unsure">
                <input
                  type="radio"
                  name={`${name}-${question.index}`}
                  checked={choices[question.index] === UNSURE}
                  onChange={() => setChoices({ ...choices, [question.index]: UNSURE })}
                />
                <span>I'm not sure</span>
              </label>
            )}

            {result && result.explanation && (
              <p className={`explanation ${result.is_correct ? "is-correct" : "is-wrong"}`}>
                <strong>{result.is_correct ? "Correct." : result.your_answer === null ? "Skipped." : "Not quite."}</strong>{" "}
                {result.explanation}
              </p>
            )}
          </fieldset>
        );
      })}

      {error && <p className="form-error" role="alert">{error}</p>}

      {results === null ? (
        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting ? "Checking…" : submitLabel}
        </button>
      ) : (
        onRetry && (
          <button type="button" className="btn btn-secondary" onClick={retry}>
            Try again
          </button>
        )
      )}
    </form>
  );
}

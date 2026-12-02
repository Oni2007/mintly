// The course map: three levels, each with its lessons and its quiz.
// A locked level still lists its lesson titles, so students can see what is
// ahead, but the rows are not links. (The server refuses locked lessons too.)

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, Level } from "../api";
import Icon from "../components/Icon";
import Stamp from "../components/Stamp";
import { formatPct } from "../format";
import { useTitle } from "../hooks";

function LevelSection({ level, isLast }: { level: Level; isLast: boolean }) {
  const done = level.lessons.filter((lesson) => lesson.completed).length;
  const quizGoal = isLast ? "complete the course" : `unlock Level ${level.level + 1}`;

  return (
    <section className={`level ${level.unlocked ? "" : "is-locked"}`} data-testid={`level-${level.level}`}>
      <div className="level-head">
        <span className="level-numeral" aria-hidden="true">{level.level}</span>
        <div>
          <h2>
            <span className="visually-hidden">Level {level.level}: </span>
            {level.title}
          </h2>
          <p className="muted">{level.description}</p>
        </div>
      </div>

      {level.unlocked ? (
        <div className="level-progress">
          <div className="meter" aria-hidden="true">
            <span style={{ width: `${(100 * done) / Math.max(level.lessons.length, 1)}%` }} />
          </div>
          <span className="muted">
            {done} of {level.lessons.length} lessons done
          </span>
        </div>
      ) : (
        <p className="locked-note">
          <Icon name="lock" size={18} />
          Locked. Score 70% or more on the Level {level.level - 1} quiz to unlock this level.
        </p>
      )}

      <ol className="lesson-list" style={{ marginTop: 14 }}>
        {level.lessons.map((lesson) => {
          const row = (
            <>
              <span className="lesson-order figure" aria-hidden="true">{lesson.order}</span>
              <span className="lesson-text">
                <strong>{lesson.title}</strong>
                <span className="muted">{lesson.summary}</span>
              </span>
              <span className="lesson-meta">
                <span className="minutes">{lesson.minutes} min</span>
                {!level.unlocked ? (
                  <Icon name="lock" size={18} />
                ) : lesson.completed ? (
                  <Stamp>Done</Stamp>
                ) : (
                  <Icon name="right" size={18} />
                )}
              </span>
            </>
          );
          return (
            <li key={lesson.slug}>
              {level.unlocked ? (
                <Link to={`/lessons/${lesson.slug}`} className="lesson-row">
                  {row}
                </Link>
              ) : (
                <div className="lesson-row is-locked">{row}</div>
              )}
            </li>
          );
        })}

        {level.quiz_available && level.unlocked && (
          <li>
            <div className="lesson-row is-quiz">
              <span className="lesson-text">
                <strong>Level {level.level} quiz</strong>
                <span className="muted">
                  Ten questions. Score 70% or more to {quizGoal}.
                  {level.quiz_best_score !== null && ` Your best score: ${formatPct(level.quiz_best_score)}.`}
                </span>
              </span>
              <span className="lesson-meta">
                {level.quiz_passed && <Stamp>Passed</Stamp>}
                <Link to={`/quiz/level/${level.level}`} className={`btn ${level.quiz_passed ? "btn-secondary" : "btn-primary"}`}>
                  {level.quiz_best_score === null ? "Take the quiz" : "Retake the quiz"}
                </Link>
              </span>
            </div>
          </li>
        )}
      </ol>

      {!level.built && level.planned_topics.length > 0 && (
        <p className="muted" style={{ marginTop: 12 }}>
          Coming soon: {level.planned_topics.join(", ")}.
        </p>
      )}
    </section>
  );
}

export default function Learn() {
  useTitle("Learn");
  const [levels, setLevels] = useState<Level[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.levels().then(setLevels).catch(() => setError("The lessons could not be loaded. Reload the page to try again."));
  }, []);

  if (error) return <p className="form-error">{error}</p>;
  if (!levels) return <p className="page-loading">Loading…</p>;

  return (
    <div className="page">
      <h1>Learn</h1>
      <p className="lead">
        {levels.reduce((count, level) => count + level.lessons.length, 0)} lessons in {levels.length} levels. Pass a
        level's quiz with 70% to open the next one.
      </p>
      <div>
        {levels.map((level, index) => (
          <LevelSection key={level.level} level={level} isLast={index === levels.length - 1} />
        ))}
      </div>
    </div>
  );
}

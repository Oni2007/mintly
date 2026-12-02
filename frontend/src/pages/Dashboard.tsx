// Dashboard: current level, last quiz score, learning streak, the next
// recommended lesson, and this month's spending with plain-language notes.
//
// The progress figures are set as passbook rows (label, dotted leader, value)
// in place of the usual grid of stat cards.

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, Dashboard as DashboardData } from "../api";
import { useAuth } from "../auth";
import Icon from "../components/Icon";
import SpendingChart from "../components/SpendingChart";
import { formatDateTime, formatINR, formatPct, monthLabel } from "../format";
import { useTitle } from "../hooks";

const WEEKDAY = ["S", "M", "T", "W", "T", "F", "S"];

/** "2026-11-13" -> the weekday initial, without time-zone surprises. */
function weekdayInitial(isoDate: string): string {
  const [year, month, day] = isoDate.split("-").map(Number);
  return WEEKDAY[new Date(year, month - 1, day).getDay()];
}

export default function Dashboard() {
  useTitle("Dashboard");
  const { user } = useAuth();
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.dashboard().then(setData).catch(() => setError("Your dashboard could not be loaded. Reload the page to try again."));
  }, []);

  if (error) return <p className="form-error">{error}</p>;
  if (!data) return <p className="page-loading">Loading…</p>;

  const streakNote =
    data.streak_days === 0
      ? "Open a lesson, take a quiz or ask the tutor to start one"
      : data.active_today
        ? "You have learned today"
        : "Learn something today to keep it going";

  const nextLabel =
    data.next_step.kind === "lesson" ? "Open lesson" : data.next_step.kind === "level_quiz" ? "Take the quiz" : "See all lessons";

  return (
    <div className="page">
      <h1>Hi, {data.name.split(" ")[0]}</h1>

      {user && !user.placement_done && (
        <div className="banner">
          <div>
            <strong>Take the two-minute placement quiz</strong>
            <p>Find the right first lesson and skip the topics you already know.</p>
          </div>
          <Link to="/placement" className="btn btn-primary">
            Start the quiz
          </Link>
        </div>
      )}

      <div className="dash-top">
        <section className="passbook" aria-label="Your progress">
          <div className="passbook-title">
            <h2>Passbook</h2>
            <span>{data.name}</span>
          </div>
          <dl className="passbook-rows">
            <div className="passbook-row" data-testid="stat-level">
              <dt>Current level</dt>
              <span className="leader" aria-hidden="true" />
              <dd>
                <span className="figure">Level {data.current_level}</span>
                <small>{data.level_title}</small>
              </dd>
            </div>
            <div className="passbook-row" data-testid="stat-lessons">
              <dt>Lessons in this level</dt>
              <span className="leader" aria-hidden="true" />
              <dd>
                <span className="figure">
                  {data.lessons_completed} of {data.lessons_total}
                </span>
              </dd>
            </div>
            <div className="passbook-row" data-testid="stat-quiz">
              <dt>Last quiz score</dt>
              <span className="leader" aria-hidden="true" />
              <dd>
                {data.last_quiz ? (
                  <>
                    <span className="figure">{formatPct(data.last_quiz.score_pct)}</span>
                    <small>{data.last_quiz.label}</small>
                  </>
                ) : (
                  <small>No quiz taken yet</small>
                )}
              </dd>
            </div>
            <div className="passbook-row" data-testid="stat-streak">
              <dt>Learning streak</dt>
              <span className="leader" aria-hidden="true" />
              <dd>
                <span className="figure">
                  {data.streak_days} {data.streak_days === 1 ? "day" : "days"}
                </span>
                <small>{streakNote}</small>
              </dd>
            </div>
          </dl>
          {/* The last seven days, oldest first. Today is the last dot. */}
          <div className="week" role="img" aria-label={`Active on ${data.week.filter((day) => day.active).length} of the last 7 days`}>
            {data.week.map((day, index) => (
              <span
                key={day.day}
                className={`week-day ${day.active ? "is-active" : ""} ${index === data.week.length - 1 ? "is-today" : ""}`}
                title={`${day.day}: ${day.active ? "active" : "no activity"}`}
              >
                <span className="week-dot">{day.active && <Icon name="check" size={13} />}</span>
                {weekdayInitial(day.day)}
              </span>
            ))}
          </div>
        </section>

        <section className="next-up" data-testid="next-step">
          <div>
            <p>{data.next_step.kind === "lesson" ? "Next recommended lesson" : "Next step"}</p>
            <h2>{data.next_step.title}</h2>
            <p>{data.next_step.reason}</p>
          </div>
          <div>
            <Link to={data.next_step.path} className="btn btn-on-green">
              {nextLabel}
            </Link>
          </div>
        </section>
      </div>

      <section aria-label="Your course">
        <div className="course">
          {data.levels.map((level) => {
            const body = (
              <>
                <span className="course-number">
                  Level {level.level}
                  {!level.unlocked && (
                    <span className="tag tag-locked">
                      <Icon name="lock" size={13} /> Locked
                    </span>
                  )}
                  {level.quiz_passed && <span className="tag tag-green">Quiz passed</span>}
                </span>
                <h3>{level.title}</h3>
                <div className="meter" aria-hidden="true">
                  <span style={{ width: `${(100 * level.completed) / Math.max(level.total, 1)}%` }} />
                </div>
                <span className="muted">
                  {level.completed} of {level.total} lessons done
                </span>
              </>
            );
            return level.unlocked ? (
              <Link key={level.level} to="/learn" className="course-level">
                {body}
              </Link>
            ) : (
              <div key={level.level} className="course-level is-locked">
                {body}
              </div>
            );
          })}
        </div>
      </section>

      <section className="panel" data-testid="spending">
        <div className="panel-head">
          <div>
            <h2>Spending in {monthLabel(data.spending.month)}</h2>
            <p className="figure spend-total">{formatINR(data.spending.total_paise)}</p>
            {data.spending.has_sample_data && <span className="tag tag-sample">Sample data (illustrative)</span>}
          </div>
          <Link to="/expenses" className="btn btn-secondary">
            <Icon name="plus" size={18} />
            Log an expense
          </Link>
        </div>

        {data.spending.total_paise === 0 ? (
          <div className="empty">
            <strong>Nothing logged this month</strong>
            Add your first expense and this chart fills in by category.
          </div>
        ) : (
          <div className="spend">
            <SpendingChart summary={data.spending} />
            <div data-testid="insights">
              <h3>What this month shows</h3>
              <ul className="insights">
                {data.insights.map((insight) => (
                  <li key={insight}>{insight}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </section>

      {data.recent_quizzes.length > 0 && (
        <section className="panel" data-testid="recent-quizzes">
          <h2>Recent quizzes</h2>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Quiz</th>
                  <th>When</th>
                  <th className="num">Score</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_quizzes.map((quiz) => (
                  <tr key={quiz.created_at + quiz.label}>
                    <td>{quiz.label}</td>
                    <td className="muted">{formatDateTime(quiz.created_at)}</td>
                    <td className="num">
                      <strong>{formatPct(quiz.score_pct)}</strong>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}

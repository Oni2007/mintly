// Admin page: what students asked the tutor. The default view lists the
// unanswered ("not covered") questions, so the team can see which lessons
// are missing.

import { useEffect, useState } from "react";
import { api, TutorLogPage, TutorOutcome } from "../api";
import { formatDateTime } from "../format";
import { useTitle } from "../hooks";

const FILTERS: { value: TutorOutcome | "all"; label: string }[] = [
  { value: "not_covered", label: "Unanswered" },
  { value: "locked", label: "Locked level" },
  { value: "refused", label: "Refused" },
  { value: "offline", label: "Offline" },
  { value: "answered", label: "Answered" },
  { value: "all", label: "All" },
];

const OUTCOME_LABEL: Record<TutorOutcome, string> = {
  not_covered: "Not covered",
  locked: "Locked level",
  refused: "Refused",
  offline: "Offline",
  answered: "Answered",
};

export default function AdminTutorLog() {
  useTitle("Tutor log");
  const [filter, setFilter] = useState<TutorOutcome | "all">("not_covered");
  const [page, setPage] = useState<TutorLogPage | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.tutorLog(filter).then(setPage).catch(() => setError("The tutor log could not be loaded. Reload the page to try again."));
  }, [filter]);

  if (error) return <p className="form-error">{error}</p>;
  if (!page) return <p className="page-loading">Loading…</p>;

  const total = Object.values(page.counts).reduce((sum, count) => sum + count, 0);

  return (
    <div className="page">
      <div>
        <p className="crumb">Admin</p>
        <h1>Tutor log</h1>
        <p className="lead">
          Every question a student asks is logged. The unanswered ones show which lessons are missing: each is a topic a
          student wanted that the lessons do not teach yet.
        </p>
      </div>

      <div className="filter-row" role="group" aria-label="Filter by outcome">
        {FILTERS.map((item) => (
          <button
            key={item.value}
            type="button"
            aria-pressed={filter === item.value}
            className={`chip ${filter === item.value ? "is-active" : ""}`}
            onClick={() => setFilter(item.value)}
          >
            {item.label} <strong>{item.value === "all" ? total : (page.counts[item.value] ?? 0)}</strong>
          </button>
        ))}
      </div>

      <section className="panel">
        {page.logs.length === 0 ? (
          <div className="empty">
            <strong>No questions with this outcome</strong>
            Pick another filter above.
          </div>
        ) : (
          <div className="table-wrap">
            <table className="table log-table">
              <thead>
                <tr>
                  <th>Question</th>
                  <th>Outcome</th>
                  <th className="num" title="Cosine similarity of the best-matching lesson chunk">Best match</th>
                  <th>Lesson</th>
                  <th>Student</th>
                  <th>When</th>
                </tr>
              </thead>
              <tbody>
                {page.logs.map((log) => (
                  <tr key={log.id}>
                    <td className="log-question">{log.question}</td>
                    <td>
                      <span className={`tag outcome-tag outcome-${log.outcome}`}>{OUTCOME_LABEL[log.outcome]}</span>
                    </td>
                    <td className="num">{log.top_similarity === null ? "–" : log.top_similarity.toFixed(2)}</td>
                    <td>{log.lesson_title ?? "–"}</td>
                    <td>{log.user_email}</td>
                    <td>{formatDateTime(log.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="muted" style={{ marginTop: 12 }}>
          A question is answered only when its best match is at least {page.min_similarity} (TUTOR_MIN_SIMILARITY).
        </p>
      </section>
    </div>
  );
}

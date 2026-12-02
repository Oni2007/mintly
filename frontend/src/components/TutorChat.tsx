// The AI tutor chat. Used beside every lesson and as the full Tutor page.
//
// Each tutor reply shows one of five outcomes from the backend:
//   answered     the answer, plus its source (lesson, section link, original links)
//   offline      the matching lesson text, labelled "Offline mode: showing the lesson text"
//   not_covered  "That isn't covered in our lessons yet…" + "No close lesson match"
//   locked       the answer is in a level this student has not unlocked yet
//   refused      the fixed education-only refusal

import { FormEvent, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api, ApiError, TutorAnswer } from "../api";
import Icon from "./Icon";

interface Message {
  id: number;
  question: string;
  reply?: TutorAnswer; // undefined while the tutor is working
  error?: string;
}

interface Props {
  suggestions: string[];
  compact?: boolean; // true in the lesson side panel
}

const OUTCOME_STATUS: Record<TutorAnswer["outcome"], string> = {
  answered: "From the lessons",
  offline: "Offline mode: showing the lesson text",
  not_covered: "No close lesson match",
  locked: "Covered in a level you have not unlocked yet",
  refused: "Education only",
};

export default function TutorChat({ suggestions, compact }: Props) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const listRef = useRef<HTMLDivElement>(null);

  // Keep the newest message in view.
  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const ask = async (question: string) => {
    const text = question.trim();
    if (text.length < 2 || busy) return;
    const id = Date.now();
    setMessages((current) => [...current, { id, question: text }]);
    setDraft("");
    setBusy(true);
    try {
      const reply = await api.askTutor(text);
      setMessages((current) => current.map((m) => (m.id === id ? { ...m, reply } : m)));
    } catch (caught) {
      const error = caught instanceof ApiError ? caught.message : "The tutor could not be reached. Try again.";
      setMessages((current) => current.map((m) => (m.id === id ? { ...m, error } : m)));
    } finally {
      setBusy(false);
    }
  };

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    void ask(draft);
  };

  return (
    <div className={`tutor ${compact ? "tutor-compact" : "tutor-page"}`}>
      <div className="tutor-messages" ref={listRef} aria-live="polite">
        {messages.length === 0 && (
          <div className="tutor-empty">
            <p>I answer only from the Mintly lessons, and I show you where each answer comes from.</p>
            <div className="chips">
              {suggestions.map((suggestion) => (
                <button key={suggestion} type="button" className="chip" onClick={() => void ask(suggestion)}>
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((message) => (
          <div key={message.id} className="exchange">
            <p className="bubble bubble-user">{message.question}</p>

            {!message.reply && !message.error && (
              <div className="bubble bubble-tutor" role="status" aria-label="The tutor is working on an answer">
                <span className="typing" aria-hidden="true">
                  <span />
                  <span />
                  <span />
                </span>
              </div>
            )}
            {message.error && <p className="bubble bubble-tutor is-error">{message.error}</p>}

            {message.reply && (
              <div className={`bubble bubble-tutor outcome-${message.reply.outcome}`} data-outcome={message.reply.outcome}>
                <p className="tutor-status">{message.reply.label ?? OUTCOME_STATUS[message.reply.outcome]}</p>
                <p className="tutor-answer">{message.reply.answer}</p>

                {message.reply.outcome === "locked" && (
                  <p style={{ margin: "8px 0 0" }}>
                    <Link to="/learn">See what unlocks Level {message.reply.locked_level}</Link>
                  </p>
                )}

                {message.reply.sources.length > 0 && (
                  <div className="tutor-sources">
                    <p>Source</p>
                    <ul>
                      {message.reply.sources.map((source) => (
                        <li key={source.lesson_path}>
                          <Link to={source.lesson_path}>
                            {source.lesson_title} › {source.section_title}
                          </Link>
                        </li>
                      ))}
                    </ul>
                    <p>Based on</p>
                    <ul>
                      {message.reply.sources[0].references.map((reference) => (
                        <li key={reference.url}>
                          <a href={reference.url} target="_blank" rel="noreferrer">
                            {reference.title}
                          </a>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>

      <form className="tutor-form" onSubmit={handleSubmit}>
        <input
          type="text"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Ask about money basics"
          aria-label="Your question for the tutor"
          maxLength={500}
        />
        <button type="submit" className="btn btn-primary" disabled={busy || draft.trim().length < 2}>
          <Icon name="right" size={18} />
          Ask
        </button>
      </form>
    </div>
  );
}

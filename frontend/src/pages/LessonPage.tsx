// A lesson page: explanation, key terms, worked example, end-of-lesson quiz and
// source links, with the AI tutor alongside.
//
// Each section is rendered as <section id="anchor">. The tutor links to
// /lessons/<slug>#<anchor>, and an effect below scrolls to that section.
//
// Reading aids: a progress bar under the header, an "On this page" list that
// follows your position (wide screens), and the tutor as a pull-up sheet on
// phones so it never pushes the lesson off screen.

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import { Link, useLocation, useParams } from "react-router-dom";
import { Answer, api, ApiError, LessonDetail, LessonQuizResult } from "../api";
import Icon from "../components/Icon";
import QuizForm from "../components/QuizForm";
import Stamp from "../components/Stamp";
import TutorChat from "../components/TutorChat";
import { formatPct } from "../format";
import { useTitle } from "../hooks";
import { useToast } from "../toast";

const WORKED_EXAMPLE = "worked-example";

export default function LessonPage() {
  const { slug = "" } = useParams();
  const location = useLocation();
  const toast = useToast();
  const [lesson, setLesson] = useState<LessonDetail | null>(null);
  const [quizResult, setQuizResult] = useState<LessonQuizResult | null>(null);
  const [error, setError] = useState<{ status: number; message: string } | null>(null);
  const [currentSection, setCurrentSection] = useState("");
  const [readFraction, setReadFraction] = useState(0);
  const [tutorOpen, setTutorOpen] = useState(false);
  const [justCompleted, setJustCompleted] = useState(false);
  useTitle(lesson?.title ?? "Lesson");

  useEffect(() => {
    setLesson(null);
    setQuizResult(null);
    setError(null);
    setTutorOpen(false);
    setJustCompleted(false);
    api
      .lesson(slug)
      .then(setLesson)
      .catch((caught) =>
        setError({
          status: caught instanceof ApiError ? caught.status : 0,
          message: caught instanceof ApiError ? caught.message : "The lesson could not be loaded.",
        }),
      );
  }, [slug]);

  // Scroll to the section named in the URL (#where-to-keep-it) and mark it briefly.
  // This depends on the loaded lesson's slug, not the lesson object, so that
  // marking the lesson completed after a quiz does not scroll the page.
  const loadedSlug = lesson?.slug;
  useEffect(() => {
    if (!loadedSlug) return;
    if (!location.hash) {
      window.scrollTo({ top: 0 });
      return;
    }
    const target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (!target) return;
    setTutorOpen(false); // on phones, close the tutor sheet so the section is visible
    target.scrollIntoView({ behavior: "smooth", block: "start" });
    target.classList.add("is-highlighted");
    const timer = window.setTimeout(() => target.classList.remove("is-highlighted"), 2500);
    return () => window.clearTimeout(timer);
  }, [loadedSlug, location.hash, location.key]);

  // Reading progress, and which section is on screen (for "On this page").
  useEffect(() => {
    if (!loadedSlug) return;
    const sections = Array.from(document.querySelectorAll<HTMLElement>(".lesson-section"));
    const onScroll = () => {
      const scrollable = document.documentElement.scrollHeight - window.innerHeight;
      setReadFraction(scrollable > 0 ? Math.min(1, window.scrollY / scrollable) : 1);
      // The current section is the last one whose top has passed the upper third of the screen.
      const line = window.innerHeight * 0.33;
      const passed = sections.filter((section) => section.getBoundingClientRect().top <= line);
      setCurrentSection(passed.length > 0 ? passed[passed.length - 1].id : (sections[0]?.id ?? ""));
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [loadedSlug]);

  // After the quiz is submitted, bring the score into view. The submit button
  // is below the questions, and the score is above them.
  const resultRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (quizResult) resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [quizResult]);

  if (error) {
    const locked = error.status === 403;
    return (
      <div className="notfound">
        <h1>{locked ? "This lesson is locked" : error.status === 404 ? "There is no lesson at this address" : "The lesson could not be loaded"}</h1>
        <p className="lead" style={{ margin: "0 auto 22px" }}>
          {locked ? error.message : "Go back to the course map and pick a lesson from there."}
        </p>
        <Link to="/learn" className="btn btn-primary">
          See all lessons
        </Link>
      </div>
    );
  }
  if (!lesson) return <p className="page-loading">Loading…</p>;

  const submitQuiz = async (answers: Answer[]) => {
    const result = await api.submitLessonQuiz(lesson.slug, answers);
    setQuizResult(result);
    if (result.lesson_completed && !lesson.completed) {
      setLesson({ ...lesson, completed: true });
      setJustCompleted(true);
      toast("Lesson completed");
    }
    return result.results;
  };

  // Page order: explanation -> key terms -> worked example -> the rest.
  const exampleAt = lesson.sections.findIndex((section) => section.anchor === WORKED_EXAMPLE);
  const explanation = exampleAt === -1 ? lesson.sections : lesson.sections.slice(0, exampleAt);
  const exampleOnwards = exampleAt === -1 ? [] : lesson.sections.slice(exampleAt);

  const contents = [
    ...explanation.map((section) => ({ id: section.anchor, title: section.title })),
    { id: "key-terms", title: "Key terms" },
    ...exampleOnwards.map((section) => ({ id: section.anchor, title: section.title })),
    { id: "quiz", title: "Check what you learned" },
    { id: "sources", title: "Sources" },
  ];

  // Starter questions for the tutor: this lesson's own question-style headings
  // ("What is an emergency fund?"), or its first key terms.
  const questionHeadings = lesson.sections.filter((section) => section.title.endsWith("?")).map((section) => section.title);
  const termQuestions = lesson.key_terms
    // Skip a term that a heading already asks about ("What is a budget?" covers "Budget").
    .filter((item) => !questionHeadings.some((heading) => heading.toLowerCase().includes(item.term.toLowerCase())))
    .map((item) => `What does "${item.term}" mean?`);
  const suggestions = [...questionHeadings, ...termQuestions].slice(0, 2);

  const renderSection = (section: LessonDetail["sections"][number]) => (
    <section key={section.anchor} id={section.anchor} className={`lesson-section ${section.anchor === WORKED_EXAMPLE ? "is-example" : ""}`}>
      <h2>{section.title}</h2>
      <ReactMarkdown>{section.markdown}</ReactMarkdown>
    </section>
  );

  return (
    <div className="page lesson-layout">
      <div className="read-progress" aria-hidden="true">
        <span style={{ transform: `scaleX(${readFraction})` }} />
      </div>

      <nav className="toc" aria-label="On this page">
        <p>On this page</p>
        <ol>
          {contents.map((item) => (
            <li key={item.id}>
              <a href={`#${item.id}`} className={currentSection === item.id ? "is-current" : ""}>
                {item.title}
              </a>
            </li>
          ))}
        </ol>
      </nav>

      <article className="lesson">
        <header className="lesson-header">
          <p className="crumb">
            <Link to="/learn">
              Level {lesson.level}, {lesson.level_title}
            </Link>{" "}
            / Lesson {lesson.order}
          </p>
          <h1>{lesson.title}</h1>
          <p className="lead">{lesson.summary}</p>
          <div className="lesson-facts">
            <span>
              <Icon name="clock" size={17} /> {lesson.minutes} minute read
            </span>
            <span>
              <Icon name="list" size={17} /> {lesson.quiz.length} quiz questions
            </span>
            {lesson.completed && (
              <Stamp fresh={justCompleted} testId="lesson-completed">
                Completed
              </Stamp>
            )}
          </div>
        </header>

        {explanation.map(renderSection)}

        <section id="key-terms" className="lesson-section">
          <h2>Key terms</h2>
          <dl className="terms">
            {lesson.key_terms.map((item) => (
              <div key={item.term}>
                <dt>{item.term}</dt>
                <dd>{item.meaning}</dd>
              </div>
            ))}
          </dl>
        </section>

        {exampleOnwards.map(renderSection)}

        <section id="quiz" className="lesson-section">
          <h2>Check what you learned</h2>
          <p className="muted">
            {lesson.quiz.length} questions. Score {formatPct(lesson.quiz_pass_pct)} or more to complete this lesson.
          </p>

          {quizResult && (
            <div ref={resultRef} className="result-banner" data-testid="lesson-quiz-result">
              <span className="figure" style={{ fontSize: "2.2rem", lineHeight: 1 }}>
                {quizResult.correct_count}/{quizResult.total}
              </span>
              <p>
                <strong>
                  You scored {quizResult.correct_count} of {quizResult.total} ({formatPct(quizResult.score_pct)}).
                </strong>{" "}
                {quizResult.passed ? "This lesson is complete." : "Read the explanations below, then try again."}
              </p>
              {quizResult.passed ? <Stamp fresh>Passed</Stamp> : <Stamp tone="amber">Try again</Stamp>}
            </div>
          )}

          {/* key={slug} resets the form when the student moves to another lesson */}
          <QuizForm
            key={lesson.slug}
            name={`lesson-${lesson.slug}`}
            questions={lesson.quiz}
            submitLabel="Check my answers"
            onSubmit={submitQuiz}
            onRetry={() => setQuizResult(null)}
          />
        </section>

        <section id="sources" className="lesson-section sources">
          <h2>Sources</h2>
          <p className="muted">This lesson is written in our own words. Its facts are based on these pages.</p>
          <ul>
            {lesson.sources.map((source) => (
              <li key={source.url}>
                <a href={source.url} target="_blank" rel="noreferrer">
                  {source.title}
                </a>
                {source.licence && <small>{source.licence}</small>}
              </li>
            ))}
          </ul>
        </section>

        <nav className="lesson-nav" aria-label="Lessons">
          {lesson.previous_slug ? (
            <Link to={`/lessons/${lesson.previous_slug}`} className="btn btn-secondary">
              <Icon name="left" size={18} />
              Previous lesson
            </Link>
          ) : (
            <span />
          )}
          {lesson.next_slug ? (
            <Link to={`/lessons/${lesson.next_slug}`} className="btn btn-primary">
              Next lesson
              <Icon name="right" size={18} />
            </Link>
          ) : (
            <Link to={`/quiz/level/${lesson.level}`} className="btn btn-primary">
              Take the Level {lesson.level} quiz
              <Icon name="right" size={18} />
            </Link>
          )}
        </nav>
      </article>

      {/* Phones: a button opens the tutor as a sheet. Wide screens: it is always beside the lesson. */}
      {!tutorOpen && (
        <button type="button" className="btn btn-primary tutor-fab" onClick={() => setTutorOpen(true)}>
          <Icon name="chat" size={20} />
          Ask the tutor
        </button>
      )}
      {tutorOpen && <button type="button" className="sheet-backdrop" aria-label="Close the tutor" onClick={() => setTutorOpen(false)} />}
      <aside className={`tutor-panel ${tutorOpen ? "is-open" : ""}`} aria-label="AI tutor">
        <div className="tutor-panel-head">
          <h2>Ask the tutor</h2>
          <button type="button" className="btn btn-quiet btn-icon tutor-panel-close" aria-label="Close the tutor" onClick={() => setTutorOpen(false)}>
            <Icon name="close" />
          </button>
        </div>
        <TutorChat key={lesson.slug} compact suggestions={suggestions} />
      </aside>
    </div>
  );
}

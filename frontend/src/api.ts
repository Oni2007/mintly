// One small API client for the whole app.
//
// Every request goes through `request()`, which adds the JWT from localStorage
// as an "Authorization: Bearer ..." header. If the backend answers 401 (token
// missing or expired) the stored token is cleared and the app returns to login.

// Local dev: the backend runs on its own port. A production build (Vercel) is served from
// the same address as the API, which lives under /api, so the default is a relative path.
const API_URL = import.meta.env.VITE_API_URL ?? (import.meta.env.PROD ? "/api" : "http://localhost:8000");
const TOKEN_KEY = "mintly_token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (token: string) => localStorage.setItem(TOKEN_KEY, token);
export const clearToken = () => localStorage.removeItem(TOKEN_KEY);

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

/** FastAPI sends errors as {detail: "text"} or {detail: [{msg: "..."}]}. */
function errorMessage(body: unknown, fallback: string): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    const first = detail[0] as { msg?: string };
    return (first.msg ?? fallback).replace(/^Value error, /, "");
  }
  return fallback;
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let response: Response;
  try {
    response = await fetch(API_URL + path, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Cannot reach the server. Is the backend running?");
  }

  if (response.status === 401 && token) {
    // Our token is no longer valid. Forget it and let the app show the login page.
    clearToken();
    window.dispatchEvent(new Event("mintly:logout"));
  }
  if (response.status === 204) return undefined as T;

  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, errorMessage(data, `Request failed (${response.status})`));
  }
  return data as T;
}

// --- Types (they mirror backend/app/schemas.py) ---------------------------

export interface User {
  id: number;
  name: string;
  email: string;
  is_admin: boolean;
  placement_done: boolean;
  current_level: number;
}

export interface AuthResponse {
  access_token: string;
  user: User;
}

export interface LessonSummary {
  slug: string;
  title: string;
  order: number;
  summary: string;
  completed: boolean;
  minutes: number;
}

export interface Level {
  level: number;
  title: string;
  description: string;
  built: boolean;
  unlocked: boolean;
  planned_topics: string[];
  lessons: LessonSummary[];
  quiz_available: boolean;
  quiz_best_score: number | null;
  quiz_passed: boolean;
}

export interface PublicQuestion {
  index: number;
  question: string;
  options: string[];
}

export interface SourceLink {
  title: string;
  url: string;
  licence?: string;
}

export interface LessonDetail {
  slug: string;
  title: string;
  level: number;
  level_title: string;
  order: number;
  summary: string;
  minutes: number;
  completed: boolean;
  key_terms: { term: string; meaning: string }[];
  sections: { anchor: string; title: string; markdown: string }[];
  sources: SourceLink[];
  quiz: PublicQuestion[];
  quiz_pass_pct: number;
  previous_slug: string | null;
  next_slug: string | null;
}

export interface Quiz {
  title: string;
  description: string;
  questions: PublicQuestion[];
  pass_pct: number | null;
}

export type Answer = number | null;

export interface QuestionResult {
  index: number;
  your_answer: Answer;
  correct_answer: number | null; // null when the answer key is withheld
  is_correct: boolean;
  explanation: string;
}

interface GradedQuiz {
  score_pct: number;
  correct_count: number;
  total: number;
  results: QuestionResult[];
}

export interface LessonQuizResult extends GradedQuiz {
  passed: boolean;
  pass_pct: number;
  lesson_completed: boolean;
}

export interface LevelQuizResult extends GradedQuiz {
  passed: boolean;
  pass_pct: number;
  unlocked_level: number | null;
  newly_unlocked: boolean;
  course_completed: boolean;
  answers_shown: boolean;
  revise: LessonSummary[];
}

export interface PlacementResult extends GradedQuiz {
  topics: { slug: string; title: string; correct: number; total: number; known: boolean }[];
  recommended_slug: string | null;
  recommended_title: string | null;
}

export interface Expense {
  id: number;
  amount_paise: number;
  category: string;
  spent_on: string; // YYYY-MM-DD
  note: string;
  is_sample: boolean;
}

export interface ExpenseInput {
  amount_paise: number;
  category: string;
  spent_on: string;
  note: string;
}

export interface SpendingSummary {
  month: string;
  total_paise: number;
  count: number;
  by_category: { category: string; total_paise: number }[];
  has_sample_data: boolean;
}

export type TutorOutcome = "answered" | "not_covered" | "refused" | "offline" | "locked";

export interface TutorSource {
  lesson_slug: string;
  lesson_title: string;
  section_anchor: string;
  section_title: string;
  lesson_path: string;
  similarity: number;
  references: SourceLink[];
}

export interface TutorAnswer {
  outcome: TutorOutcome;
  answer: string;
  label: string | null;
  top_similarity: number | null;
  sources: TutorSource[];
  locked_level: number | null;
}

export interface TutorLogPage {
  counts: Record<TutorOutcome, number>;
  min_similarity: number;
  logs: {
    id: number;
    question: string;
    outcome: TutorOutcome;
    top_similarity: number | null;
    lesson_title: string | null;
    user_email: string;
    created_at: string;
  }[];
}

export interface Dashboard {
  name: string;
  current_level: number;
  level_title: string;
  last_quiz: QuizScore | null;
  recent_quizzes: QuizScore[];
  streak_days: number;
  active_today: boolean;
  week: { day: string; active: boolean }[];
  lessons_completed: number;
  lessons_total: number;
  levels: LevelProgress[];
  next_step: { kind: "lesson" | "level_quiz" | "done"; title: string; path: string; reason: string };
  spending: SpendingSummary;
  insights: string[];
}

export interface QuizScore {
  label: string;
  score_pct: number;
  created_at: string;
}

export interface LevelProgress {
  level: number;
  title: string;
  unlocked: boolean;
  completed: number;
  total: number;
  quiz_passed: boolean;
}

// --- Endpoints ------------------------------------------------------------

export const api = {
  signup: (name: string, email: string, password: string) =>
    request<AuthResponse>("POST", "/auth/signup", { name, email, password }),
  login: (email: string, password: string) => request<AuthResponse>("POST", "/auth/login", { email, password }),
  me: () => request<User>("GET", "/auth/me"),

  dashboard: () => request<Dashboard>("GET", "/dashboard"),
  levels: () => request<Level[]>("GET", "/levels"),
  lesson: (slug: string) => request<LessonDetail>("GET", `/lessons/${slug}`),

  placementQuiz: () => request<Quiz>("GET", "/quiz/placement"),
  submitPlacement: (answers: Answer[]) => request<PlacementResult>("POST", "/quiz/placement", { answers }),
  skipTopics: (slugs: string[]) => request<string[]>("POST", "/quiz/placement/skip", { slugs }),
  submitLessonQuiz: (slug: string, answers: Answer[]) =>
    request<LessonQuizResult>("POST", `/quiz/lesson/${slug}`, { answers }),
  levelQuiz: (level: number) => request<Quiz>("GET", `/quiz/level/${level}`),
  submitLevelQuiz: (level: number, answers: Answer[]) =>
    request<LevelQuizResult>("POST", `/quiz/level/${level}`, { answers }),

  askTutor: (question: string) => request<TutorAnswer>("POST", "/tutor/ask", { question }),

  categories: () => request<string[]>("GET", "/expenses/categories"),
  expenses: (month: string) => request<Expense[]>("GET", `/expenses?month=${month}`),
  spendingSummary: (month: string) => request<SpendingSummary>("GET", `/expenses/summary?month=${month}`),
  addExpense: (expense: ExpenseInput) => request<Expense>("POST", "/expenses", expense),
  editExpense: (id: number, expense: ExpenseInput) => request<Expense>("PUT", `/expenses/${id}`, expense),
  deleteExpense: (id: number) => request<void>("DELETE", `/expenses/${id}`),

  tutorLog: (outcome: string) => request<TutorLogPage>("GET", `/admin/tutor-log?outcome=${outcome}`),
};

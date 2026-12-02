# Mintly: build plan

Goal: a finance-literacy app for Indian college students that runs locally with
`docker compose up --build` and supports the 8-step demo flow in `DEMO.md`.

Each phase ends with "run it, test it, fix it" before the next one starts.

## Phase 0: Decisions

| Decision | Choice | Why |
| --- | --- | --- |
| Lesson body storage | Markdown files are the source of truth; the DB holds lesson metadata and chunks | Matches the data model in the brief (no body column) and makes "add a lesson" a one-file change |
| DB driver | Sync SQLAlchemy 2 + psycopg 3 | Easier to explain in a viva than async |
| Embedding model | Baked into the backend image at build time | Retrieval must work with no network |
| Test database | A separate `mintly_test` database on the same pgvector container | Tests need real pgvector, but must never touch demo data |
| Money | Integer paise end to end (API and DB); only the UI formats rupees | No floating-point money anywhere |
| Streak "today" | Asia/Kolkata calendar day | The users are in India; the container clock is UTC |
| Styling | Plain CSS with variables | Small, readable, no build plugins |

## Phase 1: Content

- Five Level 1 lessons in `backend/content/level1/NN-slug.md` (frontmatter + sections + quiz)
- `backend/content/placement-quiz.yaml`, `backend/content/level1-quiz.yaml`, `backend/content/levels.yaml`
- `REVIEW_CHECKLIST.md` listing every key fact to verify

## Phase 2: Backend foundation

- FastAPI app, settings from `.env`, SQLAlchemy models, Alembic migration `0001`
- Auth: sign up, log in, bcrypt hashes, JWT, `get_current_user` dependency
- Startup: migrate, then sync lessons (hash check, chunk, embed, upsert)

## Phase 3: The four services

1. Lessons service: list levels, list lessons, lesson detail, progress
2. Quiz engine: placement, lesson quiz, level quiz, 70% unlock
3. Budget tracker: expense CRUD, monthly summary by category
4. AI tutor (RAG): guardrail, vector search, threshold, LLM, offline fallback, logging

Plus the dashboard endpoint (reads everything from PostgreSQL) and the admin tutor log.

## Phase 4: Seed and tests

- `python -m app.seed`: demo student, admin, completions, attempts, 5-day streak, ~15 expenses
- pytest: auth, quiz scoring and unlock, streak, tutor outcomes (LLM mocked)
- `tests/tutor_eval.yaml` + `scripts/tutor_eval.py` to justify `TUTOR_MIN_SIMILARITY`

## Phase 5: Frontend

- Vite + React 18 + TypeScript + React Router + Recharts
- Pages: sign up, log in, placement quiz, dashboard, learn, lesson (+ quiz + tutor panel),
  level quiz, tutor, expenses, admin tutor log
- Footer on every page: "Mintly · Education only, not financial advice"

## Phase 6: Docker, end-to-end check, docs

- `docker compose up --build` (db, backend, frontend)
- Run all tests in Docker; build the frontend with no TypeScript errors
- Walk the 8 demo steps in a real browser, with a real LLM and with `LLM_PROVIDER=none`
- `README.md`, `DEMO.md`, `REVIEW_CHECKLIST.md`

## Status (13 November 2026)

| Phase | Result |
| --- | --- |
| 1. Content | Done. 5 lessons, placement quiz, level quiz. Facts still need a human check: see `REVIEW_CHECKLIST.md` |
| 2. Backend foundation | Done |
| 3. The four services | Done |
| 4. Seed and tests | Done. 97 pytest tests pass in Docker |
| 5. Frontend | Done. `npm run build` has no TypeScript errors |
| 6. Docker, end-to-end, docs | Done. Clean rebuild from an empty database works. The Playwright smoke test of all 8 demo steps passes with a real LLM (local Ollama) and in offline mode |

Changes made along the way:

- `TUTOR_MIN_SIMILARITY` went from the starting value 0.55 to 0.725 after measuring (see "Choosing the tutor threshold" in `README.md`).
- Key terms are embedded as a sentence ("KYC means: ..."), which made definition questions match more reliably.
- The backend and frontend host ports can be changed in `.env`, because port 8000 was already in use on the build machine.
- The Anthropic provider was written from the current SDK documentation but could not be run, because there was no API key on the build machine. The Ollama provider and the offline fallback were both run end to end.

## Second round (16 November 2026)

| Work | Result |
| --- | --- |
| Levels 2 and 3 | 11 new lessons and two level quizzes. Every level-quiz question maps to a lesson of its level |
| Examiner-style review | 12 findings fixed, 10 listed as still open. See `docs/REVIEW.md` |
| UI and UX | New design (passbook, stamp, ledger, banknote colours, Anek Latin), phone tab bar, tutor sheet on phones, reading progress, toasts, 404 page, error boundary, page titles |
| Spending notes | Built as rules in `services/budget.py`, shown on the dashboard |
| Threshold | Measured again on 57 questions: 0.725 to 0.70 |
| Checks | 134 pytest tests pass; `npm run build` is clean; 3 Playwright tests pass in offline mode and with local Ollama |

## Not built (extension points only)

- Notes PDF upload with summary / flashcards / quiz

See "Extension points" in `README.md` for where each of these plugs in.

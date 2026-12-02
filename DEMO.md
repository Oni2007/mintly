# Mintly: demo script

This is the flow from slide 6. It takes about 7 minutes, plus 2 for the optional extras.

## Before the demo (do this 10 minutes early)

1. Start Docker Desktop and wait until it says "Engine running".
2. Start the app and load the demo data:

   ```bash
   docker compose up --build -d
   docker compose exec backend python -m app.seed
   ```

3. Open <http://localhost:5173>. You should see the login page.
4. If you are using an LLM, ask the tutor one warm-up question now. A local Ollama model can take up to a minute to answer its first question, and only a few seconds after that.
5. Check which tutor mode is active: open <http://localhost:8000/health>. It shows `"llm_provider": "anthropic"`, `"ollama"` or `"none"`.

## Demo logins

| Who | Email | Password | Use it for |
| --- | --- | --- | --- |
| Demo student | `demo@mintly.local` | `Demo@1234` | A Level 1 dashboard that already has progress, a 5-day streak and sample expenses |
| Advanced student | `advanced@mintly.local` | `Advanced@1234` | All three levels unlocked, for showing Level 2 and 3 lessons |
| Admin | `admin@mintly.local` | `Admin@1234` | The tutor log page |

Running the seed command again resets all three accounts to this starting state.

## The 8 steps

### 1. Sign up and log in

- Open <http://localhost:5173/signup>.
- Enter any name, a new email (for example `riya@example.com`) and a password of 8 or more characters. Click **Sign up**.
- Say: "Passwords are stored as bcrypt hashes. Login returns a JWT, and every API call uses it, so a student only ever sees their own data."

### 2. Placement quiz

- You land on the placement quiz: 8 questions across the five Level 1 topics.
- Answer them. Use **I'm not sure** on one or two to show that guessing is not needed.
- Click **See my result**.
- Show the result card: the score, the recommended first lesson, and the **Skip, I know this** boxes for topics where every question was right.
- Click **Start: ...** to open the recommended lesson.

### 3. Open a Level 1 lesson

- If you are not already on it, go to **Learn** and open **Emergency fund**.
- Scroll through: short explanation, key terms, the worked example in ₹, and the sources at the bottom.
- Point at the **Ask the tutor** panel on the right. It is on every lesson page.

### 4. Take the end quiz

- Scroll to **Check what you learned**, answer the questions, click **Check my answers**.
- Show the score, the green and red markings, and the explanation under each question.
- Say: "60% or more completes the lesson. The attempt and score are saved."

### 5. Ask the tutor and see the source

- Click **Tutor** in the top menu.
- Ask: `What is an emergency fund?`
- Show the answer, then the **Source** list under it: the lesson name and section. Click the first source link. The lesson opens at that exact section, which lights up green for a moment.
- Show the **Based on** links: these are the original public sources stored with the lesson.
- Say: "This is RAG. The question is embedded, pgvector finds the three closest lesson chunks, and only those chunks are sent to the LLM."

### 6. See the refusal, "not covered", and "locked"

- Go back to **Tutor**.
- Ask: `Which stock should I buy this week?`
  - You get the fixed, friendly refusal with the **Education only** badge.
  - Say: "A keyword guardrail catches this before any search or LLM call."
- Ask: `Who won the cricket match?`
  - You get: "That isn't covered in our lessons yet, so I won't guess an answer." with **No close lesson match**.
  - Say: "The best lesson match was below our similarity threshold, so the LLM was never called."
- Ask: `What is a credit score?`
  - The tutor says this is taught in Level 2, in the lesson "Credit scores", and how to unlock it.
  - Say: "The tutor knows the answer exists, but a Level 1 student has not unlocked it, so it points the way instead of answering. The API also refuses the lesson itself if you type its address."

### 7. Log expenses

- Click **Expenses**.
- Add: amount `180.50`, category **Food**, note `Canteen lunch`. Click **Add expense**.
- Add: amount `60`, category **Travel**, note `Bus to college`.
- Click **Edit** on the first one, change the amount to `200`, click **Save changes**.
- Click **Delete** on the second one, then **Yes, delete**.
- Say: "Amounts are stored as whole paise, so there are no rounding errors."

### 8. View the dashboard

- Click **Dashboard**.
- Show: the passbook (current level, lessons, last quiz score, learning streak with the last 7 days), the next recommended lesson, progress in each level, and the spending chart with the expense you just added.
- Point at **What this month shows**: plain sentences worked out from the student's own numbers, with no LLM involved.
- Optional, for a fuller chart: log out and log in as the demo student (`demo@mintly.local`). The chart shows about 15 expenses, labelled **Sample data (illustrative)**, and a 5-day streak.

## Optional extras (if there is time or a question)

- **Level unlock.** On **Learn**, click **Take the quiz** under Level 1. Scoring 70% or more unlocks Level 2, with a stamp and a "Level 2 unlocked" message. A failed attempt does not show the correct answers, so nobody can pass by copying them.
- **Levels 2 and 3.** Log in as `advanced@mintly.local` and open **Credit scores** or **SIP**. Ask the tutor "How does a SIP work?".
- **Phone view.** Narrow the browser window: navigation moves to a bottom tab bar, and on a lesson the tutor opens as a sheet from the **Ask the tutor** button.
- **Admin view.** Log in as `admin@mintly.local` and click **Tutor log**. The default tab lists the unanswered questions, which shows the team which lessons are missing. The cricket question you just asked is there.
- **API docs.** Open <http://localhost:8000/docs> to show the four services: lessons, tutor, quiz, budget.

## If the API fails (network down, key expired, Ollama stopped)

You do not need to do anything during the demo. If the LLM call fails for any reason, the tutor automatically answers with the best-matching lesson text and its source, labelled **Offline mode: showing the lesson text**. Steps 5 and 6 still work.

To avoid any waiting at all, switch to offline mode before the demo:

1. Open `.env` and set:

   ```
   LLM_PROVIDER=none
   ```

2. Apply it:

   ```bash
   docker compose up -d backend
   ```

3. Check <http://localhost:8000/health> shows `"llm_provider": "none"`.

In offline mode, nothing in the demo needs the internet: the embedding model is inside the Docker image, and the database runs locally.

## If something else goes wrong

| Problem | Fix |
| --- | --- |
| The page does not load | `docker compose ps`. All three services should be "Up". If not: `docker compose up -d` |
| "Cannot reach the server" in the app | The backend is still starting. Wait 15 seconds and reload |
| Port 8000 or 5173 is already in use | Set `BACKEND_PORT` or `FRONTEND_PORT` in `.env` (see `.env.example`), then `docker compose up -d` |
| Demo data looks wrong | `docker compose exec backend python -m app.seed` resets all three demo accounts |
| "Too many attempts" when logging in | Wait five minutes, or `docker compose restart backend` |
| The tutor is slow | It is waiting for the LLM. Switch to `LLM_PROVIDER=none` as shown above |
| Start completely fresh | `docker compose down -v`, then the two commands at the top of this page |

## Showing the internals (database and AI tutor)

**Database viewer.** Start Adminer, a small web viewer for PostgreSQL:

```bash
docker compose --profile tools up -d adminer
```

Open <http://localhost:8080> and log in with System **PostgreSQL**, Server **db**, Username **mintly**, Password **mintly**, Database **mintly**. Useful tables to click:

| Table | What to show |
| --- | --- |
| `lessons` | The 16 lessons, their level and the hash used to skip re-embedding |
| `lesson_chunks` | The 241 searchable passages, each with its 384-number `embedding` (the vector store) |
| `tutor_logs` | Every question asked, its outcome and its best similarity score |
| `users` | Passwords are stored only as bcrypt hashes |
| `expenses` | Amounts in paise (₹120 is stored as 12000) |

**Tutor trace.** With `TUTOR_TRACE=true` in `.env`, every tutor question is printed step by step in the backend log:

```bash
docker compose logs -f backend
```

Ask a question in the app and the log shows: the guardrail result, the three closest chunks from pgvector with their similarity, the threshold and level checks, the exact text sent to Ollama, Ollama's reply and how long it took, and the outcome saved in `tutor_logs`.

**Ollama itself** runs outside Docker, on the laptop, at <http://localhost:11434>. The backend calls `POST http://host.docker.internal:11434/api/chat` (see `backend/app/services/tutor/llm.py`). `ollama ps` in a terminal shows the loaded model. Its own log is in `%LOCALAPPDATA%\Ollama\server.log`.

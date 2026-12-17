# Salesforce Buddy

An onboarding assistant for people joining a Salesforce project team. One screen, four tabs:

| Tab | What it does |
| --- | --- |
| Chat | Answers Salesforce and testing questions in plain English and remembers the conversation. Suggested questions, copy, thumbs up/down feedback, regenerate, stop, and chat history kept in the browser |
| Daily Tips | One Salesforce tip per day. Browse previous/next tips, save favourites, or ask Buddy to explain more |
| Documents | Searchable, filterable list of project documents (placeholder list for now) |
| User Stories | Look up a Jira story, or paste one in, and get a plain-English explanation with what to test |

Light and dark mode are available from the header, which also shows whether the server and API key are set up.

## How it is built

```
React app (src/)  --->  FastAPI backend (backend/)  --->  Claude (Anthropic API)
   port 3000               port 8000                 --->  Jira REST API
```

The browser never sees an API key. All keys live in `backend/.env`, which is git-ignored.

## Run it locally

You need Node.js and Python 3.9 or newer. Use two terminals.

**Terminal 1: backend**

```
cd backend
python -m venv .venv
.venv\Scripts\activate          (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Check it: open http://localhost:8000/api/health. It shows whether the LLM and Jira are configured.
Interactive API documentation is at http://localhost:8000/docs.

**Terminal 2: front end**

```
npm install
npm start
```

The app opens at http://localhost:3000.

## Configuration (`backend/.env`)

Copy `backend/.env.example` to `backend/.env` and fill in:

| Setting | Purpose |
| --- | --- |
| `ANTHROPIC_API_KEY` | Key from the Claude Console (platform.claude.com) |
| `ANTHROPIC_WORKSPACE_ID` | Only needed if the key is not limited to one workspace |
| `CLAUDE_MODEL` | Default `claude-sonnet-5-5`. Use `claude-haiku-5-5` for lower cost |
| `CLAUDE_EFFORT` | `low` (default, fastest), `medium` or `high` (most thorough) |
| `JIRA_BASE_URL` | For example `https://yourcompany.atlassian.net` |
| `JIRA_EMAIL` + `JIRA_API_TOKEN` | Jira Cloud. For Jira Server / Data Center leave the e-mail blank and use a Personal Access Token |

## Tests

```
cd backend
python -m pytest        (API and evaluation-harness tests; the LLM and Jira are mocked, so no keys are needed)

npm test                (front-end tests)
```

## Hosting

- **Backend** on [Render](https://render.com): New > Blueprint > choose this repository (uses `render.yaml`).
  Enter `ANTHROPIC_API_KEY` and `ALLOWED_ORIGINS` (your GitHub Pages address) when asked.
- **Website** on GitHub Pages (Settings > Pages > Source: GitHub Actions): https://debdaipayansen.github.io/salesforce-buddy/
  Every push to `main` rebuilds the site (`.github/workflows/deploy-pages.yml`). It calls the backend at
  https://salesforce-buddy-api.onrender.com (set in the workflow; a repository variable `API_BASE_URL` overrides it).
- The API key lives only in `backend/.env` (your computer) and in Render's settings. Never commit it.

## Roadmap

1. **Foundation (done):** secure backend, chat with memory, daily tip, Jira endpoint, tests.
2. **Connect:** live Jira access; real Quick Links from a document folder.
3. **Project-aware answers (RAG):** index project documents; answers cite their source.
4. **Evaluation (harness started):** `backend/eval/` compares S0 (no retrieval) to S4 (hybrid + rerank + Jira expansion + abstention)
   on a benchmark of onboarding questions: Precision@K, Recall@K, MRR, nDCG, faithfulness, correctness and hallucination rate.
   See [backend/eval/README.md](backend/eval/README.md).
5. **Pilot:** feedback buttons, user study with new joiners.

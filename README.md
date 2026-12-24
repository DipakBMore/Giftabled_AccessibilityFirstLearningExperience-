# LearnAble — Accessible AI Learning Platform

Streamlit frontend + FastAPI backend + PostgreSQL (16 tables) + ChromaDB RAG.

## Architecture

- `frontend/` — existing Streamlit UI (preserved design, black/yellow high-contrast theme, speech, Braille, keyboard and voice helpers). All pages now call the backend through `frontend/api.py`.
- `backend/app/` — modular FastAPI application:
  - `core/` configuration, JWT security, auth dependencies
  - `database/` SQLAlchemy engine, declarative base, sessions
  - `models/` 16 SQLAlchemy ORM models
  - `schemas/` Pydantic request/response models
  - `api/v1/` REST routers (auth, users, accessibility, notebooks, sources, conversations, activities, submissions)
  - `services/` auth, accessibility, notebook, source, document extraction, embeddings, Chroma store, LLM teaching, RAG pipeline, evaluation
  - `utils/` file upload handling and validators
- `backend/migrations/` Alembic migration `0001_initial` creates all 16 tables and seeds `accessibility_features` from the frontend's own `services/preferences.py` catalog.
- `backend/storage/` uploaded documents and persistent ChromaDB data (gitignored local data).
- `services/` shared frontend/accessibility helpers (speech, Braille, document extraction, preferences, voice commands).
- `tests/` and `backend/tests/` pytest suites.

PostgreSQL stores metadata, conversations, preferences, activities and results. ChromaDB stores text chunks and embeddings, one collection per notebook (`nb_<notebook_uuid_hex>`). Embeddings are never stored in PostgreSQL.

## Setup

Requires Python 3.10+. Run all commands from this folder.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then edit .env
```

On Windows, `run.bat` creates the venv, installs packages, runs migrations, and starts both servers. On Linux/macOS use `bash run.sh`.

### Environment variables (`.env`, never commit)

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL connection URL (e.g. Neon pooler URL with `sslmode=require`) |
| `API_URL` | Backend URL used by the Streamlit client (default `http://localhost:8000`) |
| `JWT_SECRET`, `JWT_ALGORITHM`, `JWT_EXPIRE_MINUTES` | JWT signing and lifetime |
| `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` | `auto` uses OpenAI when a key is set; otherwise an offline chapter-wise teaching engine runs |
| `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL` | `local` (deterministic 384-dim hashed n-gram, no API key) or `openai` |
| `CHROMA_PERSIST_DIR` | ChromaDB persistence folder |
| `FILE_STORAGE_DIR` | Uploaded document folder |
| `MAX_UPLOAD_MB` | Upload size limit |
| `CORS_ORIGINS` | Allowed Streamlit origins |

### Database migrations

```bash
python -m alembic -c backend/alembic.ini upgrade head
python -m alembic -c backend/alembic.ini current
```

Migrations are additive and idempotent; they never drop existing tables or data. On startup the backend also seeds any missing accessibility master rows.

### Start servers

Terminal 1 (API docs at `http://localhost:8000/docs`):

```bash
python -m uvicorn backend.main:app --reload
```

Terminal 2:

```bash
python -m streamlit run frontend/app.py
```

## Database schema (16 tables)

| Module | Tables |
| --- | --- |
| User management | `users`, `user_profiles` |
| Accessibility | `accessibility_features`, `user_feature_preferences` |
| Notebooks & RAG | `notebooks`, `notebook_sources`, `source_processing_jobs`, `ai_conversations`, `ai_messages`, `ai_message_sources` |
| Activities | `activities`, `activity_questions`, `question_options` |
| Submissions | `activity_attempts`, `question_responses`, `response_selected_options` |

UUID primary keys, foreign keys with cascades, unique constraints, check constraints and indexes are defined in both SQLAlchemy models and the Alembic migration. `response_selected_options` uses composite foreign keys tying each selected option to the exact question in the response.

`accessibility_features` is seeded with the 25 options actually defined in `services/preferences.py` / `frontend/views/settings.py` (no disability tables or feature restrictions). Every user can enable or configure any feature independently; choice-based settings (speech speed, interface language, content language) are stored in `user_feature_preferences.configuration` JSONB.

## API endpoints (prefix `/api/v1`)

| Area | Endpoints |
| --- | --- |
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` |
| Users | `GET /users/me`, `GET /users/me/profile`, `PUT /users/me/profile` |
| Accessibility | `GET /accessibility/features`, `GET /accessibility/preferences`, `GET /accessibility/preferences/details`, `PUT /accessibility/preferences`, `PUT /accessibility/preferences/{feature_name}` |
| Notebooks | `GET /notebooks`, `POST /notebooks`, `GET /notebooks/{id}`, `PUT /notebooks/{id}`, `DELETE /notebooks/{id}` |
| Sources | `GET /sources/notebook/{notebook_id}`, `POST /sources/text`, `POST /sources/url`, `POST /sources/upload`, `GET /sources/{id}`, `POST /sources/{id}/reprocess`, `DELETE /sources/{id}` |
| Conversations | `GET /conversations?notebook_id=`, `POST /conversations`, `GET /conversations/{id}`, `POST /conversations/{id}/messages`, `GET /conversations/{id}/messages/{message_id}/sources` |
| Activities | `GET /activities`, `POST /activities`, `GET /activities/{id}`, `PUT /activities/{id}`, `DELETE /activities/{id}`, `POST /activities/{id}/publish`, `POST /activities/{id}/archive`, `POST /activities/{id}/questions`, `PUT /questions/{id}`, `DELETE /questions/{id}`, `POST /questions/{id}/options`, `PUT /options/{id}`, `DELETE /options/{id}` |
| Submissions | `POST /activities/{id}/attempts`, `GET /activities/{id}/attempts`, `GET /attempts/{id}`, `POST /attempts/{id}/responses`, `POST /attempts/{id}/submit`, `GET /attempts/{id}/result` |

Authentication uses Bearer JWT tokens; user identity always comes from the token. Ownership and visibility are enforced server-side. Students never receive `is_correct`, `expected_answer` or `explanation` until evaluation feedback.

## RAG processing workflow

1. Source added as text, website URL or uploaded PDF/DOCX/TXT (plus PPTX/XLSX/media supported by `services/extract.py`).
2. Text extracted (per-page for PDFs), cleaned and normalized.
3. Text split into overlapping chunks with stable `chunk_identifier` values (`<source_id>:chunk:<n>`).
4. Embeddings generated by the configured provider (`local` by default, or OpenAI) and stored with chunk metadata in the notebook's ChromaDB collection.
5. `source_processing_jobs` and `notebook_sources` record status, chunk count, embedding model and collection; sources become `completed` and the notebook `ready`.
6. Conversation turns retrieve chunks only from completed sources of an authorized notebook; the AI teacher builds progressive chapters, examples, summaries and practice questions, storing chapter info in `ai_messages.message_metadata` and citations in `ai_message_sources`.

## Testing

```bash
python -m pytest -q
```

The suite uses an isolated temporary SQLite database and local Chroma directory, covering registration, login, accessibility feature listing and preferences, notebooks and visibility, text/URL/document sources and ChromaDB processing, chapter-wise teaching and history, assignments and assessments, MCQ/descriptive questions, public publishing, attempts, evaluation, and private access restrictions.

## Development workflow (GitHub)

This folder is the Git repository. Do not keep numbered zip copies; each build is a commit, and each release is a tag.

First time only:

```bash
git clone https://github.com/<your-user>/learnable.git
cd learnable
```

Make a change:

```bash
git checkout -b feature/short-name
python -m pip install -r requirements-dev.txt
python -m pytest -q
git add -A
git commit -m "Describe the change"
git push -u origin feature/short-name
```

Merge into `main` on GitHub with a pull request, then tag a release:

```bash
git checkout main && git pull
git tag -a v0.1.8 -m "Release v0.1.8"
git push origin v0.1.8
```

Add the matching entry to `CHANGELOG.md` before tagging. Never commit `.env`, `*.db` or `.venv/`; `.gitignore` already excludes them.

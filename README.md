# LearnAble

Needs Python 3.10 or newer. Run all commands from this folder.

    python -m venv .venv
    source .venv/bin/activate        (Windows: .venv\Scripts\activate)
    pip install -r requirements.txt

Terminal 1 (back end, API docs at http://localhost:8000/docs):

    python -m uvicorn backend.main:app --reload

Terminal 2 (front end, after activating .venv):

    python -m streamlit run frontend/app.py

SQLite is used by default. For PostgreSQL set DATABASE_URL, for example
postgresql://user:password@localhost/learnable

## Structure

    backend/    FastAPI app, database models, login, routes
    frontend/   Streamlit app; one file per screen in views/
    services/   speech, Braille and file text extraction

## Not built yet

Link, image and scanned-page conversion, translation, voice navigation,
teacher role, and more than one quiz question. Before real use add HTTPS,
login rate limits and upload limits, and test with NVDA. Logins now last 7 days and each
device can be logged out separately.

## Development workflow (GitHub)

This folder is the Git repository. Do not keep numbered zip copies; each build is a commit, and each release is a tag.

First time only:

```bash
git clone https://github.com/<your-user>/learnable.git
cd learnable
```

Set up and run (Windows: `install.bat` then `run.bat`; Linux/macOS: `bash run.sh`). Copy `.env.example` to `.env` if you want to change the database or API address.

Make a change:

```bash
git checkout -b feature/short-name     # new branch for each change
# edit files, then run the tests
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

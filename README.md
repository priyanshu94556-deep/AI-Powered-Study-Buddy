# AI Study Buddy - Personalized Learning Assistant

A Streamlit web app powered by **NVIDIA NIM**. It explains concepts in plain
language, summarizes notes, generates quizzes and flashcards, and - after
login - adds tasks, a study plan, notes, analytics, an AI study coach and
history with date and time.

## Features

**As a guest:** Dashboard (Explain, Summarize, Quiz, Flashcards),
AI Flashcards, AI Quiz, AI Study Coach, About.

**After Login / Sign Up:** everything above, plus My Tasks, Study Plan,
Notes, Analytics (task completion, study time, study streak, quiz scores)
and History of past AI sessions.

## Run it (Windows)

```bat
cd ai-study-buddy
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Now open `.env` and paste your NVIDIA API key:

```
NVIDIA_API_KEY=your_nvidia_api_key_here
```

Then start the app - it opens in your browser:

```bat
streamlit run app.py
```

## Run it (macOS / Linux)

```bash
cd ai-study-buddy
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# edit .env and paste your NVIDIA API key
streamlit run app.py
```

## Check your API key first (optional)

```bash
python test_nvidia.py
```

It should print `Hello!`. The key is always read from `.env` - it is never
written in the code, so any key you generate on the NVIDIA platform works
as long as you paste it into `.env`. A **free** NVIDIA API key is enough;
no paid plan is needed. The default model is `openai/gpt-oss-120b` from
the free NVIDIA API Catalog (the older `openai/gpt-oss-20b` was retired by
NVIDIA). To use a different NVIDIA model, set `NVIDIA_MODEL` in `.env`.

## Login, Sign Up and Firebase

Authentication and the database are built for **Firebase Auth + Firestore**.
Add your Firebase values in `.streamlit/secrets.toml`
(copy `.streamlit/secrets.toml.example` and fill it in) and the app uses
Firebase automatically.

Until Firebase secrets are added, the app runs in **local mode** so nothing
is blocked: accounts and data are stored in `study_buddy.db` on your own
computer, and every feature works the same way.

Demo account for local mode:

- Email: `demo@studybuddy.local`
- Password: `study123`

You can also create your own account with Sign Up. Password reset by email
needs Firebase.

## Command-line version

The original terminal version is still here:

```bash
python main.py
```

## Project structure

```
ai-study-buddy/
|-- app.py                          Streamlit web app (UI)
|-- main.py                         Terminal version
|-- test_nvidia.py                  API key check
|-- requirements.txt
|-- .env.example                    Copy to .env, add NVIDIA_API_KEY
|-- .streamlit/
|   |-- config.toml                 App theme colours
|   `-- secrets.toml.example        Copy to secrets.toml for Firebase
`-- study_buddy/
    |-- ai_engine.py                NVIDIA NIM API wrapper
    |-- explainer.py                Concept explanations
    |-- summarizer.py               Notes summaries
    |-- quiz_generator.py           Quiz generation and parsing
    |-- flashcard_generator.py      Flashcard generation and parsing
    |-- auth.py                     Login / Sign Up (Firebase or local)
    |-- storage.py                  Tasks, notes, plan, history, analytics
    |-- firebase_setup.py           Firebase detection and clients
    `-- local_db.py                 Local fallback database (SQLite)
```

## Notes

- Python 3.10 or newer.
- Internet connection is required for AI responses.
- Never share your `.env` file or paste your API key into code files.

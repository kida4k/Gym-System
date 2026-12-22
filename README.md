# IRONCLAD Gym Management System

A desktop gym-management project built with Python, CustomTkinter and SQLite. It includes an administrator sign-in, member registration, membership expiry tracking, search, and an optional OpenAI-powered fitness Q&A assistant.

## Requirements

- Python 3.10+
- Internet connection for the optional AI assistant
- An OpenAI API key for AI features (API usage may incur charges)

## Setup

```bash
python -m pip install -r requirements.txt
python app.py
```

## Demo administrator

- Username: `admin`
- Password: `admin123`

Change the demo credentials and add stronger account-management controls before real-world deployment. The app creates `gym_management.db` locally on first run.

## AI assistant

Set the `OPENAI_API_KEY` environment variable before starting the app, or enter the key in the AI Assistant screen. The key entered in the screen is kept in memory for the current app session and is not written to the repository or database. Do not commit API keys or share them in screenshots.

The assistant uses the OpenAI Chat Completions API with `gpt-4o-mini`. It requires network access and a valid API key.

## Notes

This is an educational starter project, not a production-ready membership or payment platform. It does not process payments or provide medical advice.

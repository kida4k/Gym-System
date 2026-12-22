# IRONCLAD Gym Management System

A Python desktop gym-management app built with CustomTkinter and SQLite.

## Features

- Separate administrator and member sign-in experiences.
- Admin dashboard with member counts and membership status.
- Register members using a unique username (no email needed in the new registration form).
- Choose Monthly, Quarterly, Annual, or a custom membership duration in days.
- Admin can activate or deactivate member accounts.
- Member portal shows member ID, username, plan, expiry date and remaining days.
- Groq-powered AI fitness Q&A assistant using the Groq OpenAI-compatible API.
- Local SQLite database.

## Requirements

- Python 3.10+
- Internet connection and a valid Groq API key for AI features.

## Setup

```bash
python -m pip install -r requirements.txt
python app.py
```

## Demo administrator

- Username: `admin`
- Password: `admin123`

Change the demo credentials before using the app beyond a classroom demonstration.

## Groq AI setup

Set the `GROQ_API_KEY` environment variable before starting the app, or enter the key in the AI Coach screen. The app uses Groq's OpenAI-compatible endpoint and the `llama-3.3-70b-versatile` model. The key entered in the screen is held in memory for the current app session; it is not stored in the repository or database.

Windows Command Prompt (for the current terminal session):

```bat
set GROQ_API_KEY=your_groq_api_key_here
python app.py
```

Never paste your API key into GitHub, screenshots, or public messages. Groq usage is subject to your account limits and pricing.

## Existing database note

If you used an older version, the app adds username and activation fields to the existing SQLite database. Existing member usernames are initially generated from the part of their old email address before the @ sign; the admin can check them in Member management. Existing records retain their stored password hashes.

## Limitations

This is an educational project, not a production-ready membership or payment system. It does not process payments or provide medical advice. The demo administrator password should be changed and stronger account-management features added before real-world use.

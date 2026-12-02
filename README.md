# Quick Survey (HTML/JS form + Flask backend)

A short online questionnaire with its own backend. The form is plain HTML, CSS and JavaScript. Answers
are sent as JSON to a Flask API that validates them, stores them in SQLite and gives an admin page with
the results.

**Tech:** HTML, CSS, JavaScript, Python, Flask, SQLite, Matplotlib, Flask-HTTPAuth, Flask-Limiter

## Features

- Six questions: text fields, radio buttons and checkboxes
- Answers posted to the API with `fetch`; the form resets and thanks the user on success
- Server-side validation of every answer (the API rejects values that are not in the form)
- Rate limiting: at most 10 submissions a minute per IP
- Admin pages behind HTTP basic auth (password stored as a hash):
  - `/responses`: all answers in a table, with pie charts made with Matplotlib
  - `/download_csv`: all answers as a CSV file
- The backend ran on PythonAnywhere; `script.js` posts to that address

## Project structure

```
index.html, styles.css, script.js   the survey form
backend/app.py                      Flask API, validation, admin pages, charts
backend/templates/template.html     admin page template
backend/requirements.txt
backend/.env.example                admin username and password
```

## How to run the backend locally

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env        # then choose your own admin username and password
python -m flask --app app run
```

The database file `data.db` is created on the first request. To send the form to your local backend,
change the URL in `script.js` to `http://127.0.0.1:5000/submit`.

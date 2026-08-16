# URL Shortener — deploy-ready split

This is your project restructured for a real public deployment, matching the
plan: **Netlify (frontend) → Render (Flask API) → PostgreSQL**.

```
deploy-ready/
├── backend/            # Flask API — deploy this to Render
│   ├── app.py
│   ├── models.py
│   ├── requirements.txt
│   └── Procfile
└── frontend/            # Static site — deploy this to Netlify
    ├── index.html
    └── netlify.toml
```

## What changed from your original project

- **Database**: `app.py` now reads a `DATABASE_URL` environment variable. If
  it's set (Render sets this automatically once you add a PostgreSQL
  database), it uses PostgreSQL. If not, it falls back to the same local
  `database.db` SQLite file as before — so running it on your own machine
  still works with zero setup.
- **CORS**: added `Flask-CORS` so the Netlify frontend (a different domain)
  is allowed to call the Render backend (another different domain).
- **Frontend/backend split**: `templates/index.html` moved to
  `frontend/index.html` and no longer depends on Flask to serve it. Its
  `fetch()` calls now go through an `API_BASE_URL` constant near the top of
  the `<script>` block — set it to your Render URL after deploying the
  backend.
- **gunicorn + Procfile**: Flask's built-in dev server (`app.run()`) isn't
  meant for production; Render runs the app via `gunicorn` instead.

## Steps to go live

1. **Push `backend/` and `frontend/` to GitHub** (two folders in one repo is fine).
2. **Deploy the backend to Render**
   - New → Web Service → connect your repo, set root directory to `backend`.
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app` (already in the Procfile, Render should detect it)
   - Add a Render PostgreSQL database, then copy its connection string into
     the `DATABASE_URL` environment variable on the web service (Render can
     also do this automatically if you add the database from the same
     dashboard and link it).
   - Once deployed, note the URL, e.g. `https://url-shortener-api.onrender.com`.
3. **Deploy the frontend to Netlify**
   - New site → connect your repo, set base directory to `frontend`, no build command, publish directory `.`.
   - After deploying, open `frontend/index.html` (in GitHub or locally),
     set `API_BASE_URL` to your Render URL from step 2, commit, and Netlify
     will redeploy.
4. **Set `FRONTEND_ORIGIN` on Render** to your Netlify URL (e.g.
   `https://your-site-name.netlify.app`) so CORS only allows your real
   frontend rather than any site (`*` is the default, which works but is
   looser than it needs to be).
5. **Test from your phone** with your laptop off — open the Netlify URL and
   shorten a link.

## Running locally (unchanged)

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # or source venv/bin/activate on Mac/Linux
pip install -r requirements.txt
python app.py
```

Then open `frontend/index.html` directly in a browser, or serve it with
`python -m http.server` from inside `frontend/`. `API_BASE_URL` stays `''`
for local use, so it just calls `http://127.0.0.1:5000` relatively — for
that to work locally you'd point `API_BASE_URL` at `http://127.0.0.1:5000`
too, since the frontend is no longer served by Flask itself.

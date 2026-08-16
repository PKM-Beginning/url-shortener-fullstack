"""
app.py
-------
This is the main Flask application. It contains all the routes (API endpoints)
for the URL Shortener project.

This version is set up to deploy on Render as a standalone API, with the
frontend (in ../frontend) deployed separately on Netlify. Two things changed
from the original single-machine version:

  1. Database: uses PostgreSQL when a DATABASE_URL environment variable is
     present (which Render provides automatically), and falls back to a
     local SQLite file when it isn't (so it still "just works" if you run
     it on your own machine without any setup).
  2. CORS: since the frontend and backend now live on different domains
     (netlify.app vs onrender.com), the backend has to explicitly allow
     the frontend's origin to call it.

Endpoints:
  POST   /api/shorten            -> create a short URL
  GET    /<short_code>           -> redirect to the original URL
  GET    /api/stats/<short_code> -> get click stats for a short URL
  DELETE /api/urls/<short_code>  -> delete a short URL
  GET    /api/health             -> simple health check
"""

import os
import random
import string
from urllib.parse import urlparse

from flask import Flask, request, jsonify, redirect
from flask_cors import CORS

from models import db, URL

# ---------------------------------------------------------------------------
# App & Database configuration
# ---------------------------------------------------------------------------
app = Flask(__name__)

# --- Database URL ---
# Render (and most hosts) inject a DATABASE_URL env var for PostgreSQL.
# Locally, if that variable isn't set, we fall back to the same SQLite file
# the project used before, so nothing breaks for local development.
database_url = os.environ.get('DATABASE_URL', 'sqlite:///database.db')

# Render's DATABASE_URL sometimes starts with "postgres://", but SQLAlchemy
# (via psycopg) requires "postgresql://". This line fixes that automatically.
if database_url.startswith('postgres://'):
    database_url = database_url.replace('postgres://', 'postgresql://', 1)

app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # turns off a feature we don't need

# Connect the db object (from models.py) to this Flask app
db.init_app(app)

# Create the database table(s) if they don't already exist.
# This runs once when the app starts.
with app.app_context():
    db.create_all()

# --- CORS ---
# Allow the deployed Netlify frontend (and localhost, for local dev) to call
# this API from JavaScript. Set FRONTEND_ORIGIN in Render's environment
# variables once you know your Netlify URL, e.g.:
#   FRONTEND_ORIGIN=https://your-site-name.netlify.app
frontend_origin = os.environ.get('FRONTEND_ORIGIN', '*')
CORS(app, resources={r"/api/*": {"origins": frontend_origin}, r"/*": {"origins": frontend_origin}})


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------
SHORT_CODE_LENGTH = 6
CHARACTERS = string.ascii_letters + string.digits  # a-z, A-Z, 0-9


def generate_short_code():
    """
    Generates a random 6-character short code, e.g. 'aZ3kD9'.
    We check the database to make sure the code doesn't already exist
    (very unlikely with 62^6 = ~56 billion possible codes, but we check anyway
    to GUARANTEE uniqueness).
    """
    while True:
        code = ''.join(random.choices(CHARACTERS, k=SHORT_CODE_LENGTH))
        existing = URL.query.filter_by(short_code=code).first()
        if existing is None:
            return code


def is_valid_url(url):
    """
    A simple, beginner-friendly URL validator.
    We use Python's built-in urlparse to check that the URL has:
      - a scheme (http or https)
      - a netloc (the domain, e.g. www.example.com)
    """
    try:
        result = urlparse(url)
        return result.scheme in ('http', 'https') and bool(result.netloc)
    except ValueError:
        return False


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route('/api/health', methods=['GET'])
def health():
    """Simple endpoint to confirm the API is up — handy for checking a Render deploy."""
    return jsonify({"status": "ok"}), 200


@app.route('/api/shorten', methods=['POST'])
def shorten_url():
    """
    Create a new short URL.
    Expects JSON body: { "url": "https://example.com" }
    """
    data = request.get_json(silent=True)  # silent=True -> returns None instead of crashing on bad JSON

    if not data or 'url' not in data:
        return jsonify({"error": "Request body must be JSON with a 'url' field"}), 400

    original_url = str(data['url']).strip()

    if original_url == "":
        return jsonify({"error": "URL cannot be empty"}), 400

    if not is_valid_url(original_url):
        return jsonify({"error": "Invalid URL format. URL must start with http:// or https://"}), 400

    short_code = generate_short_code()

    new_entry = URL(original_url=original_url, short_code=short_code)
    db.session.add(new_entry)
    db.session.commit()

    return jsonify({
        "short_code": short_code,
        "short_url": request.host_url + short_code,
        "original_url": original_url
    }), 201


@app.route('/<short_code>', methods=['GET'])
def redirect_to_original(short_code):
    """
    Redirects a short code to its original URL and increments the click count.
    Returns 404 (JSON) if the short code doesn't exist.
    """
    url_entry = URL.query.filter_by(short_code=short_code).first()

    if url_entry is None:
        return jsonify({"error": f"Short code '{short_code}' not found"}), 404

    url_entry.click_count += 1
    db.session.commit()

    return redirect(url_entry.original_url)


@app.route('/api/stats/<short_code>', methods=['GET'])
def get_stats(short_code):
    """Returns click statistics for a given short code."""
    url_entry = URL.query.filter_by(short_code=short_code).first()

    if url_entry is None:
        return jsonify({"error": f"Short code '{short_code}' not found"}), 404

    return jsonify({
        "original_url": url_entry.original_url,
        "short_code": url_entry.short_code,
        "click_count": url_entry.click_count,
        "created_at": url_entry.created_at.isoformat()
    }), 200


@app.route('/api/urls/<short_code>', methods=['DELETE'])
def delete_url(short_code):
    """Deletes a shortened URL entry from the database."""
    url_entry = URL.query.filter_by(short_code=short_code).first()

    if url_entry is None:
        return jsonify({"error": f"Short code '{short_code}' not found"}), 404

    db.session.delete(url_entry)
    db.session.commit()

    return jsonify({"message": f"Short code '{short_code}' deleted successfully"}), 200


# ---------------------------------------------------------------------------
# Generic error handlers (extra safety net for meaningful JSON errors)
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def handle_404(e):
    return jsonify({"error": "Resource not found"}), 404


@app.errorhandler(405)
def handle_405(e):
    return jsonify({"error": "Method not allowed on this endpoint"}), 405


@app.errorhandler(500)
def handle_500(e):
    return jsonify({"error": "Internal server error"}), 500


# ---------------------------------------------------------------------------
# Run the app
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    # debug=True locally is fine; Render will run this via gunicorn instead
    # (see Procfile), which ignores this block entirely.
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)

"""
models.py
----------
This file defines the database table using SQLAlchemy.

We are using ONE table called 'urls' which stores every shortened link.
SQLAlchemy is an ORM (Object Relational Mapper) - it lets us work with
the database using normal Python classes instead of writing raw SQL.

This model works the same whether the underlying database is SQLite
(for local development) or PostgreSQL (for the deployed version on
Render) — SQLAlchemy handles the differences for us.
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

# db is the SQLAlchemy object. It gets connected to our Flask app in app.py
db = SQLAlchemy()


class URL(db.Model):
    """
    This class represents one row in the 'urls' table.

    Columns:
    - id            -> auto-incrementing primary key
    - original_url  -> the long URL the user submitted
    - short_code    -> the unique short code (e.g. 'aZ3kD9')
    - click_count   -> how many times the short link has been visited
    - created_at    -> timestamp of when the link was created
    """
    __tablename__ = 'urls'

    id = db.Column(db.Integer, primary_key=True)
    original_url = db.Column(db.String(2048), nullable=False)
    short_code = db.Column(db.String(10), unique=True, nullable=False, index=True)
    click_count = db.Column(db.Integer, default=0, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        """Helper method to convert a URL object into a JSON-friendly dictionary."""
        return {
            "id": self.id,
            "original_url": self.original_url,
            "short_code": self.short_code,
            "click_count": self.click_count,
            "created_at": self.created_at.isoformat()
        }

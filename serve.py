"""Single-process WSGI entrypoint. Bind locally unless configured by the host."""
import os

from waitress import serve

from app import app, seed_empty_database


if __name__ == "__main__":
    seed_empty_database()
    serve(app, host=os.getenv("CONTEST_BIND", "127.0.0.1"),
          port=int(os.getenv("PORT", "5000")), threads=4,
          max_request_body_size=20 * 1024 * 1024)

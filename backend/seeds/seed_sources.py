"""
Seed the job_sources table with the seven Approved Sources.

Usage:
    python backend/seeds/seed_sources.py

The script does not insert job listings. Live boards are not scraped, and
CareerPath does not invent openings when a source is unavailable.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from dotenv import load_dotenv

load_dotenv()

from backend.app import create_app
from backend.app.services.job_aggregator import ensure_sources


def main() -> None:
    app = create_app()
    with app.app_context():
        sources = ensure_sources()
        for source in sources:
            print(f"source ready: {source.source_name} ({source.base_url})")


if __name__ == "__main__":
    main()

"""
CareerPath development entry point.

Can be run from either the workspace root or the backend/ directory:
    python backend/run.py          (from workspace root)
    python run.py                  (from backend/)
"""
import os
import sys

# Ensure the workspace root is on sys.path so `backend` is importable
# regardless of which directory the script is invoked from.
_here = os.path.dirname(os.path.abspath(__file__))          # .../backend
_root = os.path.dirname(_here)                              # .../careerpath (workspace root)
if _root not in sys.path:
    sys.path.insert(0, _root)

from dotenv import load_dotenv

load_dotenv(os.path.join(_root, ".env"))  # load .env from workspace root

from backend.app import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

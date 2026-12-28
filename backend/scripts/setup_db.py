"""
One-time database setup script.
Creates the CaareerPath database, grants access to careerpath_user,
then creates all tables via SQLAlchemy.

Usage:
    python backend/scripts/setup_db.py
"""
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_root = os.path.dirname(os.path.dirname(_here))
if _root not in sys.path:
    sys.path.insert(0, _root)

import pymysql
from dotenv import load_dotenv

load_dotenv(os.path.join(_root, ".env"))

DB_HOST = "localhost"
DB_PORT = 3306
DB_NAME = "CaareerPath"
ADMIN_USER = "root"
ADMIN_PASS = "root"
APP_USER = "careerpath_user"
APP_PASS = "careerpath_pass"

print(f"Connecting to MySQL as {ADMIN_USER}...")
conn = pymysql.connect(
    host=DB_HOST, port=DB_PORT,
    user=ADMIN_USER, password=ADMIN_PASS,
    charset="utf8mb4"
)
cur = conn.cursor()

cur.execute(
    f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
    f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
)
print(f"Database '{DB_NAME}' ready.")

cur.execute(
    f"CREATE USER IF NOT EXISTS '{APP_USER}'@'localhost' "
    f"IDENTIFIED BY '{APP_PASS}'"
)
cur.execute(
    f"GRANT SELECT, INSERT, UPDATE, DELETE ON `{DB_NAME}`.* "
    f"TO '{APP_USER}'@'localhost'"
)
cur.execute("FLUSH PRIVILEGES")
print(f"User '{APP_USER}' created and granted access.")

conn.close()

# Update .env with correct DATABASE_URL
env_path = os.path.join(_root, ".env")
with open(env_path, "r") as f:
    content = f.read()

new_url = f"mysql+pymysql://{APP_USER}:{APP_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
# Replace the DATABASE_URL line
import re
content = re.sub(r"^DATABASE_URL=.*$", f"DATABASE_URL={new_url}", content, flags=re.MULTILINE)
with open(env_path, "w") as f:
    f.write(content)
print(f"Updated .env: DATABASE_URL={new_url}")

# Create all tables using SQLAlchemy as root (needs CREATE privilege)
ROOT_URL = f"mysql+pymysql://{ADMIN_USER}:{ADMIN_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
os.environ["DATABASE_URL"] = ROOT_URL

from backend.app import create_app, db

app = create_app({"SQLALCHEMY_DATABASE_URI": ROOT_URL})
with app.app_context():
    db.create_all()
    print("All database tables created successfully.")

# After tables are created, also grant CREATE/DROP to app user so SQLAlchemy
# index creation doesn't fail (optional — you can tighten this after setup)
conn2 = pymysql.connect(
    host=DB_HOST, port=DB_PORT,
    user=ADMIN_USER, password=ADMIN_PASS,
    charset="utf8mb4"
)
cur2 = conn2.cursor()
cur2.execute(
    f"GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER "
    f"ON `{DB_NAME}`.* TO '{APP_USER}'@'localhost'"
)
cur2.execute("FLUSH PRIVILEGES")
conn2.close()
print(f"Extended privileges granted to '{APP_USER}'.")

print("\nSetup complete! You can now run: python backend/run.py")

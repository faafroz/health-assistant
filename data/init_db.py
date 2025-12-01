# db_init.py
import sqlite3
import yaml
import os

os.makedirs("data", exist_ok=True)

with open("responses/health_responses.yaml", "r") as f:
    data = yaml.safe_load(f)
    responses = data["responses"]

conn = sqlite3.connect("data/health_responses.db")
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS responses (
    intent TEXT PRIMARY KEY,
    keywords TEXT,
    question TEXT,
    answer TEXT,
    disclaimer TEXT
)
""")

for r in responses:
    keywords = ",".join(r.get("keywords", []))
    c.execute("INSERT OR REPLACE INTO responses VALUES (?, ?, ?, ?, ?)",
              (r["intent"], keywords, r["question"], r["answer"], r["disclaimer"]))

conn.commit()
conn.close()
print("Database initialized at data/health_responses.db")


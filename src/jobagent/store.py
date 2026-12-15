import sqlite3
from pathlib import Path

from jobagent.config import DEFAULT_DB
from jobagent.models import Job

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    source TEXT NOT NULL,
    location TEXT DEFAULT '',
    description TEXT DEFAULT '',
    seniority TEXT DEFAULT '',
    posted_at TEXT DEFAULT '',
    score INTEGER DEFAULT 0,
    score_reason TEXT DEFAULT '',
    authenticity_score INTEGER DEFAULT 0,
    red_flags TEXT DEFAULT '',
    notified INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    UNIQUE(company, title, url)
);
"""


class JobStore:
    def __init__(self, db_path: Path = DEFAULT_DB):
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(SCHEMA)
        self.conn.commit()

    def add(self, job: Job) -> bool:
        try:
            self.conn.execute(
                """INSERT INTO jobs (company, title, url, source, location, description,
                   seniority, posted_at, score, score_reason, authenticity_score,
                   red_flags, notified, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    job.company, job.title, job.url, job.source, job.location,
                    job.description, job.seniority, job.posted_at, job.score,
                    job.score_reason, job.authenticity_score,
                    "|".join(job.red_flags), int(job.notified), job.created_at,
                ),
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def exists(self, company: str, title: str, url: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM jobs WHERE company=? AND title=? AND url=?",
            (company, title, url),
        ).fetchone()
        return row is not None

    def update_score(self, url: str, score: int, reason: str) -> None:
        self.conn.execute(
            "UPDATE jobs SET score=?, score_reason=? WHERE url=?",
            (score, reason, url),
        )
        self.conn.commit()

    def update_authenticity(self, url: str, auth_score: int, red_flags: list[str]) -> None:
        self.conn.execute(
            "UPDATE jobs SET authenticity_score=?, red_flags=? WHERE url=?",
            (auth_score, "|".join(red_flags), url),
        )
        self.conn.commit()

    def mark_notified(self, url: str) -> None:
        self.conn.execute("UPDATE jobs SET notified=1 WHERE url=?", (url,))
        self.conn.commit()

    def get_unnotified(self, min_score: int = 0) -> list[Job]:
        rows = self.conn.execute(
            "SELECT * FROM jobs WHERE notified=0 AND score>=? ORDER BY score DESC",
            (min_score,),
        ).fetchall()
        return [self._row_to_job(r) for r in rows]

    def get_all(self) -> list[Job]:
        rows = self.conn.execute("SELECT * FROM jobs ORDER BY score DESC").fetchall()
        return [self._row_to_job(r) for r in rows]

    @staticmethod
    def _row_to_job(row: sqlite3.Row) -> Job:
        flags = row["red_flags"].split("|") if row["red_flags"] else []
        return Job(
            company=row["company"],
            title=row["title"],
            url=row["url"],
            source=row["source"],
            location=row["location"],
            description=row["description"],
            seniority=row["seniority"],
            posted_at=row["posted_at"],
            score=row["score"],
            score_reason=row["score_reason"],
            authenticity_score=row["authenticity_score"],
            red_flags=flags,
            notified=bool(row["notified"]),
            created_at=row["created_at"],
        )

    def close(self) -> None:
        self.conn.close()

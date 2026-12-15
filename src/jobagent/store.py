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
    passed_filter INTEGER DEFAULT 0,
    eval_status TEXT DEFAULT 'pending',
    auth_status TEXT DEFAULT 'pending',
    created_at TEXT NOT NULL,
    UNIQUE(company, title, url)
);
"""

_MIGRATIONS = [
    "ALTER TABLE jobs ADD COLUMN passed_filter INTEGER DEFAULT 0;",
    "ALTER TABLE jobs ADD COLUMN eval_status TEXT DEFAULT 'pending';",
    "ALTER TABLE jobs ADD COLUMN auth_status TEXT DEFAULT 'pending';",
]


class JobStore:
    def __init__(self, db_path: Path = DEFAULT_DB):
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(SCHEMA)
        self.conn.commit()
        for sql in _MIGRATIONS:
            try:
                self.conn.execute(sql)
                self.conn.commit()
            except sqlite3.OperationalError:
                pass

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

    def mark_passed_filter(self, url: str) -> None:
        self.conn.execute("UPDATE jobs SET passed_filter=1 WHERE url=?", (url,))
        self.conn.commit()

    def clear_passed_filter(self) -> None:
        self.conn.execute("UPDATE jobs SET passed_filter=0")
        self.conn.commit()

    def set_eval_status(self, url: str, status: str) -> None:
        self.conn.execute("UPDATE jobs SET eval_status=? WHERE url=?", (status, url))
        self.conn.commit()

    def set_auth_status(self, url: str, status: str) -> None:
        self.conn.execute("UPDATE jobs SET auth_status=? WHERE url=?", (status, url))
        self.conn.commit()

    def reset_eval_status(self) -> None:
        """Reset all jobs to pending scoring (e.g. after profile change)."""
        self.conn.execute("UPDATE jobs SET eval_status='pending', score=0, score_reason='' WHERE passed_filter=1")
        self.conn.commit()

    def get_pending_scoring(self) -> list[Job]:
        rows = self.conn.execute(
            "SELECT * FROM jobs WHERE passed_filter=1 AND eval_status='pending'"
        ).fetchall()
        return [self._row_to_job(r) for r in rows]

    def get_pending_auth(self) -> list[Job]:
        rows = self.conn.execute(
            "SELECT * FROM jobs WHERE passed_filter=1 AND auth_status='pending'"
        ).fetchall()
        return [self._row_to_job(r) for r in rows]

    def get_completed_unnotified(self, min_score: int = 0) -> list[Job]:
        rows = self.conn.execute(
            "SELECT * FROM jobs WHERE passed_filter=1 AND eval_status='completed' "
            "AND notified=0 AND score>=? ORDER BY score DESC",
            (min_score,),
        ).fetchall()
        return [self._row_to_job(r) for r in rows]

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

    def query_jobs(
        self,
        source: str | None = None,
        min_score: int = 0,
        location: str | None = None,
        sort_by: str = "score",
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[Job], int]:
        conditions = ["passed_filter = 1", "score >= ?"]
        params: list = [min_score]
        if source:
            conditions.append("source = ?")
            params.append(source)
        if location:
            conditions.append("location LIKE ?")
            params.append(f"%{location}%")

        where = " AND ".join(conditions)
        sort_col = {"score": "score DESC", "date": "created_at DESC", "authenticity": "authenticity_score DESC"}.get(sort_by, "score DESC")

        count_row = self.conn.execute(f"SELECT COUNT(*) FROM jobs WHERE {where}", params).fetchone()
        total = count_row[0]

        offset = (page - 1) * per_page
        rows = self.conn.execute(
            f"SELECT * FROM jobs WHERE {where} ORDER BY {sort_col} LIMIT ? OFFSET ?",
            params + [per_page, offset],
        ).fetchall()
        return [self._row_to_job(r) for r in rows], total

    def get_stats(self) -> dict:
        total = self.conn.execute("SELECT COUNT(*) FROM jobs WHERE passed_filter = 1").fetchone()[0]
        today_count = self.conn.execute(
            "SELECT COUNT(*) FROM jobs WHERE passed_filter = 1 AND created_at >= date('now')"
        ).fetchone()[0]
        avg_score = self.conn.execute("SELECT AVG(score) FROM jobs WHERE passed_filter = 1 AND score > 0").fetchone()[0] or 0
        flagged = self.conn.execute("SELECT COUNT(*) FROM jobs WHERE passed_filter = 1 AND red_flags != ''").fetchone()[0]

        sources = {}
        for row in self.conn.execute("SELECT source, COUNT(*) FROM jobs WHERE passed_filter = 1 GROUP BY source").fetchall():
            sources[row[0]] = row[1]

        return {
            "total": total,
            "new_today": today_count,
            "avg_score": round(avg_score, 1),
            "flagged": flagged,
            "by_source": sources,
        }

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

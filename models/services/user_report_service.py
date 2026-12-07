import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path


class ReportError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


class UserReportService:
    COOLDOWN = 30 * 60
    REPORT_WINDOW = 30 * 60
    REVIEW_WINDOW = 60 * 60
    REVIEW_THRESHOLD = 3
    ANSWERS = {"shorter", "about_right", "longer"}

    def __init__(self, path=None, clock=time.time):
        self.path = Path(path) if path else (
            Path(__file__).resolve().parents[2] / "data" / "user_reports.sqlite3"
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock

        with closing(self.connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS visits (
                    visit_id TEXT PRIMARY KEY,
                    session_id TEXT UNIQUE NOT NULL,
                    establishment_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    location TEXT NOT NULL,
                    expected_wait REAL NOT NULL,
                    ready_at REAL NOT NULL,
                    expires_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reports (
                    visit_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    establishment_id TEXT NOT NULL,
                    expected_wait REAL NOT NULL,
                    answer TEXT NOT NULL,
                    reported_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS review_flags (
                    establishment_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    location TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    session_count INTEGER NOT NULL,
                    flagged_at REAL NOT NULL,
                    PRIMARY KEY (establishment_id, direction)
                );
                CREATE INDEX IF NOT EXISTS report_session_time
                    ON reports(session_id, reported_at);
                CREATE INDEX IF NOT EXISTS report_location_time
                    ON reports(establishment_id, answer, reported_at);
            """)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        return db

    def check_cooldown(self, db, sid, now):
        recent = db.execute("""
            SELECT 1 FROM reports
            WHERE session_id = ? AND reported_at > ?
            LIMIT 1
        """, (sid, now - self.COOLDOWN)).fetchone()
        if recent:
            raise ReportError("You recently submitted a report. Try again later.", 429)

    def public_visit(self, row):
        return {
            "visitID": row["visit_id"],
            "establishmentID": row["establishment_id"],
            "name": row["name"],
            "location": row["location"],
            "expectedWait": row["expected_wait"],
            "readyAt": row["ready_at"],
            "expiresAt": row["expires_at"]
        }

    def start(self, sid, option):
        # option comes from a server-signed search result, not raw user input.
        now = self.clock()
        ready = now + max(0, option["walkingTime"]) * 60
        visit_id = uuid.uuid4().hex

        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            self.check_cooldown(db, sid, now)
            db.execute("DELETE FROM visits WHERE expires_at <= ?", (now,))
            active = db.execute(
                "SELECT 1 FROM visits WHERE session_id = ?", (sid,)
            ).fetchone()
            if active:
                raise ReportError("Finish or skip your current visit first.", 409)

            db.execute("INSERT INTO visits VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                visit_id, sid, option["establishmentID"], option["name"],
                option["location"], option["estimatedWaitTime"], ready,
                ready + self.REPORT_WINDOW
            ))
            row = db.execute(
                "SELECT * FROM visits WHERE visit_id = ?", (visit_id,)
            ).fetchone()
            return self.public_visit(row)

    def pending(self, sid):
        with closing(self.connect()) as db:
            row = db.execute("""
                SELECT * FROM visits
                WHERE session_id = ? AND expires_at > ?
            """, (sid, self.clock())).fetchone()
            return self.public_visit(row) if row else None

    def cancel(self, sid, visit_id):
        with closing(self.connect()) as db, db:
            db.execute("""
                DELETE FROM visits WHERE session_id = ? AND visit_id = ?
            """, (sid, visit_id))

    def submit(self, sid, visit_id, answer):
        if not isinstance(answer, str) or answer not in self.ANSWERS:
            raise ReportError("Choose a valid queue comparison.")
        now = self.clock()

        with closing(self.connect()) as db, db:
            # Check and insert in one transaction to prevent concurrent duplicates.
            db.execute("BEGIN IMMEDIATE")
            visit = db.execute("""
                SELECT * FROM visits WHERE session_id = ? AND visit_id = ?
            """, (sid, visit_id)).fetchone()
            if not visit or now >= visit["expires_at"]:
                raise ReportError("This visit has expired or already been reported.", 409)
            if now < visit["ready_at"]:
                raise ReportError("Please wait until your estimated arrival.", 409)

            self.check_cooldown(db, sid, now)
            db.execute("INSERT INTO reports VALUES (?, ?, ?, ?, ?, ?)", (
                visit_id, sid, visit["establishment_id"],
                visit["expected_wait"], answer, now
            ))
            db.execute("DELETE FROM visits WHERE visit_id = ?", (visit_id,))

            # Agreement is useful evidence but does not create a discrepancy flag.
            if answer != "about_right":
                count = db.execute("""
                    SELECT COUNT(DISTINCT session_id) FROM reports
                    WHERE establishment_id = ? AND answer = ?
                    AND reported_at >= ?
                """, (visit["establishment_id"], answer,
                      now - self.REVIEW_WINDOW)).fetchone()[0]
                if count >= self.REVIEW_THRESHOLD:
                    db.execute("""
                        INSERT OR IGNORE INTO review_flags
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (visit["establishment_id"], visit["name"],
                          visit["location"], answer, count, now))

    def review_queue(self):
        with closing(self.connect()) as db:
            return [dict(row) for row in db.execute(
                "SELECT * FROM review_flags ORDER BY flagged_at DESC"
            )]


# Local administrator review queue (not a public web endpoint).
if __name__ == "__main__":
    from datetime import datetime, timezone

    flags = UserReportService().review_queue()
    print("DNTE - Locations requiring review")
    if not flags:
        print("No review flags.")
    for flag in flags:
        date = datetime.fromtimestamp(flag["flagged_at"], timezone.utc)
        print(f"{flag['name']} ({flag['location']}) | "
              f"{flag['direction']} | {flag['session_count']} sessions | "
              f"{date:%Y-%m-%d %H:%M UTC}")

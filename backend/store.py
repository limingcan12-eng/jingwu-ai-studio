import sqlite3
from contextlib import contextmanager

from .config import DATA


@contextmanager
def connect():
    db = sqlite3.connect(DATA / "jobs.sqlite3", timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        with db:
            yield db
    finally:
        db.close()


def initialize():
    DATA.mkdir(parents=True, exist_ok=True)
    for directory in ("uploads", "results"):
        (DATA / directory).mkdir(exist_ok=True)
    with connect() as db:
        db.executescript("""
            PRAGMA journal_mode = WAL;
            CREATE TABLE IF NOT EXISTS batches (
                id TEXT PRIMARY KEY,
                product TEXT NOT NULL,
                source TEXT NOT NULL,
                mime TEXT NOT NULL,
                created REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS items (
                id TEXT PRIMARY KEY,
                batch_id TEXT NOT NULL REFERENCES batches(id),
                position INTEGER NOT NULL,
                style TEXT NOT NULL,
                seed INTEGER NOT NULL,
                positive TEXT NOT NULL,
                negative TEXT NOT NULL,
                workflow_version TEXT NOT NULL,
                UNIQUE(batch_id, position)
            );
            CREATE TABLE IF NOT EXISTS attempts (
                prompt_id TEXT PRIMARY KEY,
                item_id TEXT NOT NULL REFERENCES items(id),
                number INTEGER NOT NULL,
                status TEXT NOT NULL,
                enqueued REAL NOT NULL,
                dispatched REAL,
                observed_running REAL,
                finished REAL,
                queue_seconds REAL,
                generation_seconds REAL,
                error TEXT,
                UNIQUE(item_id, number)
            );
            CREATE INDEX IF NOT EXISTS attempts_status ON attempts(status, enqueued);
            CREATE TABLE IF NOT EXISTS image_edit_jobs (
                batch_id TEXT PRIMARY KEY REFERENCES batches(id),
                shot TEXT NOT NULL,
                provenance TEXT NOT NULL,
                refs TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS image_reviews (
                prompt_id TEXT PRIMARY KEY REFERENCES attempts(prompt_id),
                root_id TEXT NOT NULL REFERENCES attempts(prompt_id),
                depth INTEGER NOT NULL,
                auto INTEGER NOT NULL,
                status TEXT NOT NULL,
                model TEXT,
                score REAL,
                passed INTEGER,
                report TEXT,
                error TEXT,
                elapsed REAL,
                input_tokens INTEGER,
                output_tokens INTEGER,
                estimated_micros INTEGER
            );
            CREATE TABLE IF NOT EXISTS ad_campaigns (
                id TEXT PRIMARY KEY,
                draft TEXT NOT NULL,
                updated REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS ad_exports (
                id TEXT PRIMARY KEY,
                campaign TEXT NOT NULL REFERENCES ad_campaigns(id),
                kind TEXT NOT NULL,
                status TEXT NOT NULL,
                error TEXT
            );
            CREATE TABLE IF NOT EXISTS ad_ai_calls (
                id TEXT PRIMARY KEY,
                usage TEXT
            );
            CREATE TABLE IF NOT EXISTS image_quality (
                prompt_id TEXT PRIMARY KEY REFERENCES attempts(prompt_id),
                file_size INTEGER NOT NULL,
                modified_ns INTEGER NOT NULL,
                report TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS attempt_billing (
                prompt_id TEXT PRIMARY KEY REFERENCES attempts(prompt_id),
                provider TEXT NOT NULL,
                currency TEXT,
                amount TEXT,
                evidence TEXT,
                CHECK ((amount IS NULL AND currency IS NULL AND evidence IS NULL)
                    OR (amount IS NOT NULL AND currency IS NOT NULL AND evidence IS NOT NULL
                        AND length(trim(evidence)) > 0 AND provider <> 'local_comfyui'))
            );
            CREATE VIEW IF NOT EXISTS latest_attempts AS
                SELECT a.* FROM attempts a
                WHERE a.number = (SELECT MAX(number) FROM attempts WHERE item_id = a.item_id);
        """)
        columns = {row["name"] for row in db.execute("PRAGMA table_info(batches)")}
        if "category" not in columns:
            db.execute("ALTER TABLE batches ADD COLUMN category TEXT")
        if "workflow" not in columns:
            db.execute("ALTER TABLE batches ADD COLUMN workflow TEXT NOT NULL DEFAULT 'legacy'")
        if "source_floor" not in columns:
            db.execute("ALTER TABLE batches ADD COLUMN source_floor INTEGER")
        db.execute("CREATE INDEX IF NOT EXISTS batches_category ON batches(category)")


def current_items(db, batch_id):
    return db.execute("""
        SELECT i.*, a.prompt_id, a.number AS attempt, a.status, a.enqueued,
               a.observed_running, a.finished, a.error, a.queue_seconds, a.generation_seconds
        FROM items i
        JOIN latest_attempts a ON a.item_id = i.id
        WHERE i.batch_id = ?
        ORDER BY i.position
    """, (batch_id,)).fetchall()

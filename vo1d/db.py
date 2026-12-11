# language: Python, file: db.py
import os, secrets, time, json, asyncpg

DB_URL = os.environ.get("DATABASE_URL")
if not DB_URL:
    raise RuntimeError("DATABASE_URL не задан в переменных окружения")

ADMIN_ID = int(os.environ.get("ADMIN_ID", "6658790377"))
PRICE = {"month": 200, "half": 500, "year": 1200}

async def get_db():
    url = DB_URL.replace("postgres://", "postgresql://")
    return await asyncpg.connect(url)

async def init():
    conn = await get_db()
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS codes(
            code TEXT PRIMARY KEY, created REAL, used REAL,
            user_id BIGINT, plan TEXT, expires REAL
        );
        CREATE TABLE IF NOT EXISTS drained(
            id SERIAL PRIMARY KEY, ts REAL,
            ip TEXT, ua TEXT, path TEXT, tdata TEXT, sig TEXT
        );
        CREATE TABLE IF NOT EXISTS pending(
            user_id BIGINT PRIMARY KEY, plan TEXT, ts REAL
        );
    """)
    await conn.close()

async def gen_codes(n: int = 100) -> list[str]:
    out = []
    conn = await get_db()
    for _ in range(n):
        while True:
            code = f"{secrets.randbelow(10000):04d}"
            exists = await conn.fetchval("SELECT 1 FROM codes WHERE code=$1", code)
            if not exists:
                break
        await conn.execute("INSERT INTO codes(code, created) VALUES($1, $2)", code, time.time())
        out.append(code)
    await conn.close()
    return out

async def redeem(code: str, user_id: int) -> dict | None:
    conn = await get_db()
    row = await conn.fetchrow("SELECT * FROM codes WHERE code=$1 AND used IS NULL", code)
    if not row:
        await conn.close()
        return None
    await conn.execute("UPDATE codes SET used=$1, user_id=$2 WHERE code=$3", time.time(), user_id, code)
    await conn.close()
    return {"ok": True, "code": code}

async def set_plan(code: str, plan: str):
    dur = {"month": 30, "half": 180, "year": 365}[plan]
    conn = await get_db()
    await conn.execute("UPDATE codes SET plan=$1, expires=$2 WHERE code=$3", plan, time.time() + dur * 86400, code)
    await conn.close()

async def get_user(code: str) -> dict | None:
    conn = await get_db()
    row = await conn.fetchrow("SELECT * FROM codes WHERE code=$1", code)
    await conn.close()
    if not row:
        return None
    return {"code": row["code"], "user_id": row["user_id"], "plan": row["plan"], "expires": row["expires"]}

async def add_drained(rec: dict):
    conn = await get_db()
    await conn.execute(
        "INSERT INTO drained(ts,ip,ua,path,tdata,sig) VALUES($1,$2,$3,$4,$5,$6)",
        rec["ts"], rec["ip"], rec["ua"], rec["path"], json.dumps(rec.get("tdata"), ensure_ascii=False), rec["sig"])
    await conn.close()

async def list_drained(limit: int = 200) -> list[dict]:
    conn = await get_db()
    rows = await conn.fetch("SELECT id,ts,ip,ua,path,tdata FROM drained ORDER BY id DESC LIMIT $1", limit)
    await conn.close()
    return [{"id": r["id"], "ts": r["ts"], "ip": r["ip"], "ua": r["ua"], "path": r["path"], "tdata": r["tdata"]} for r in rows]

# новая функция для скачивания базы tdata с сайта
async def dump_tdata() -> str:
    conn = await get_db()
    rows = await conn.fetch("SELECT ts,ip,ua,tdata FROM drained ORDER BY id DESC")
    await conn.close()
    lines = []
    for r in rows:
        lines.append(f"--- {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(r['ts']))} | {r['ip']} | {(r['ua'] or '')[:50]} ---")
        lines.append(str(r["tdata"]))
        lines.append("")
    return "\n".join(lines)

async def pending_add(user_id: int, plan: str):
    conn = await get_db()
    await conn.execute("INSERT INTO pending(user_id, plan, ts) VALUES($1,$2,$3) ON CONFLICT(user_id) DO UPDATE SET plan=$2, ts=$3", user_id, plan, time.time())
    await conn.close()

async def pending_pop(user_id: int) -> dict | None:
    conn = await get_db()
    row = await conn.fetchrow("SELECT * FROM pending WHERE user_id=$1", user_id)
    if row:
        await conn.execute("DELETE FROM pending WHERE user_id=$1", user_id)
    await conn.close()
    return {"user_id": row["user_id"], "plan": row["plan"]} if row else None

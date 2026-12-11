# language: Python, file: app.py
import os, time, hmac, hashlib, base64
from fastapi import FastAPI, Request, HTTPException, Form, Depends, Header
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse

ADMIN_ID = int(os.environ.get("ADMIN_ID", "6658790377"))
COLLECTOR_KEY = os.environ.get("COLLECTOR_KEY", "secret").encode()
VOID_ROOT = os.environ.get("VOID_ROOT", "vo1droot")

app = FastAPI()

# ТЕ САМЫЕ 100 КОДОВ
STATIC_CODES = [
    "1042", "2189", "3721", "4856", "5910", "6034", "7145", "8290", "9312", "0457",
    "1563", "2648", "3789", "4821", "5934", "6056", "7182", "8231", "9345", "0412",
    "1678", "2754", "3890", "4912", "5043", "6178", "7290", "8345", "9456", "0523",
    "1789", "2865", "3901", "5034", "6145", "7256", "8367", "9478", "0589", "1690",
    "2801", "3912", "5023", "6134", "7245", "8356", "9467", "0578", "1689", "2790",
    "3801", "4912", "5023", "6134", "7245", "8356", "9467", "0578", "1689", "2790",
    "3901", "4012", "5123", "6234", "7345", "8456", "9567", "0678", "1789", "2890",
    "3911", "4022", "5133", "6244", "7355", "8466", "9577", "0688", "1799", "2800",
    "3912", "4023", "5134", "6245", "7356", "8467", "9578", "0689", "1790", "2801",
    "3913", "4024", "5135", "6246", "7357", "8468", "9579", "0690", "1791", "2802"
]

# Локальная база в памяти (сбрасывается при перезапуске, но коды всегда на месте)
ACTIVE_CODES = {}

PAGE = """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>VO1D</title>
<style>*{margin:0;padding:0;box-sizing:border-box}body{background:#000;color:#fff;font-family:ui-monospace,monospace;min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:24px}h1{font-size:64px;letter-spacing:-2px;font-weight:900;border-bottom:3px solid #fff;padding-bottom:8px;margin-bottom:8px}.sub{opacity:.55;font-size:13px;margin-bottom:40px;letter-spacing:2px;text-transform:uppercase}.card{border:2px solid #fff;padding:32px;width:100%;max-width:420px;background:#000}label{display:block;font-size:11px;opacity:.7;letter-spacing:1.5px;text-transform:uppercase;margin-bottom:8px}input{width:100%;background:#000;border:1px solid #444;color:#fff;padding:14px;font-family:inherit;font-size:20px;letter-spacing:6px;text-align:center;outline:none}input:focus{border-color:#fff}button{width:100%;margin-top:16px;padding:14px;background:#fff;color:#000;border:0;font-family:inherit;font-size:14px;font-weight:700;letter-spacing:2px;cursor:pointer;text-transform:uppercase}button:hover{background:#000;color:#fff;border:1px solid #fff}.row{display:flex;justify-content:space-between;font-size:12px;margin-top:8px;opacity:.5}.err{margin-top:12px;color:#fff;border-left:3px solid #fff;padding-left:10px;font-size:12px;display:none}.plans{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-top:28px;width:100%;max-width:640px}.plan{border:1px solid #333;padding:20px;text-align:center}.plan b{display:block;font-size:22px;margin:6px 0}.plan small{opacity:.5;font-size:10px;letter-spacing:2px;text-transform:uppercase}footer{position:fixed;bottom:16px;font-size:11px;opacity:.35;letter-spacing:2px}</style></head><body>
<h1>VO1D</h1><div class="sub">access protocol</div>
<div class="card"><label>access code</label><form method="post" action="/api/login"><input name="code" maxlength="4" inputmode="numeric" pattern="[0-9]{4}" autofocus required placeholder="••••"><button type="submit">enter</button></form><div class="err" id="e"></div><div class="row"><span>4 digits</span><span id="st">idle</span></div></div>
<div class="plans"><div class="plan"><small>1 month</small><b>200</b><small>stars</small></div><div class="plan"><small>6 months</small><b>500</b><small>stars</small></div><div class="plan"><small>1 year</small><b>1200</b><small>stars</small></div></div>
<footer>VO1D / @vo1droot</footer>
<script>const f=document.querySelector('form'),i=document.querySelector('input'),e=document.getElementById('e'),s=document.getElementById('st');f.addEventListener('submit',async ev=>{ev.preventDefault();s.textContent='checking';const r=await fetch('/api/login',{method:'POST',body:new URLSearchParams({code:i.value})});const j=await r.json();if(!j.ok){e.textContent=j.error||'invalid code';e.style.display='block';s.textContent='fail';return}s.textContent='ok';location.href='/panel?code='+encodeURIComponent(i.value);});</script></body></html>"""

PANEL = """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>VO1D / panel</title>
<style>*{margin:0;padding:0;box-sizing:border-box}body{background:#000;color:#fff;font-family:ui-monospace,monospace;padding:32px;max-width:1000px;margin:0 auto}h1{font-size:36px;border-bottom:3px solid #fff;padding-bottom:8px;margin-bottom:24px}.bar{display:flex;gap:8px;margin-bottom:20px;flex-wrap:wrap}button{background:#fff;color:#000;border:0;padding:10px 16px;font-family:inherit;font-size:12px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;cursor:pointer}button:hover{background:#000;color:#fff;border:1px solid #fff}table{width:100%;border-collapse:collapse;font-size:12px}th,td{border-bottom:1px solid #333;padding:8px;text-align:left;vertical-align:top;word-break:break-all}th{opacity:.5;text-transform:uppercase;letter-spacing:1.5px;font-size:10px}pre{background:#0a0a0a;border:1px solid #222;padding:8px;white-space:pre-wrap;max-height:200px;overflow:auto;font-size:11px}.status{font-size:11px;opacity:.5;margin-bottom:12px}a{color:#fff;text-decoration:underline}</style></head><body>
<h1>VO1D / panel</h1>
<div class="bar"><button onclick="load('/api/drained')">drained</button><a href="/api/dump"><button>dump tdata</button></a></div>
<div class="status" id="st">ready</div><div id="out"></div>
<script>async function load(p){document.getElementById('st').textContent='loading '+p;const r=await fetch(p);const j=await r.json();const o=document.getElementById('out');if(!j.ok){o.innerHTML='<pre>'+JSON.stringify(j,null,2)+'</pre>';return}if(p.includes('drained')){o.innerHTML='<table><tr><th>id</th><th>ts</th><th>ip</th><th>ua</th><th>tdata</th></tr>'+j.rows.map(r=>`<tr><td>${r.id}</td><td>${new Date(r.ts*1000).toISOString()}</td><td>${r.ip||''}</td><td>${(r.ua||'').slice(0,40)}</td><td><pre>${(r.tdata||'').slice(0,500)}</pre></td></tr>`).join('')+'</table>';}else{o.innerHTML='<pre>'+JSON.stringify(j,null,2)+'</pre>';}document.getElementById('st').textContent='ok';}</script></body></html>"""

@app.get("/", response_class=HTMLResponse)
async def index():
    return PAGE

@app.post("/api/login")
async def login(code: str = Form(...)):
    if len(code) != 4 or not code.isdigit():
        return {"ok": False, "error": "code must be 4 digits"}
    
    # Проверяем, есть ли код в списке
    if code not in STATIC_CODES:
        return {"ok": False, "error": "unknown or unused code"}
    
    # Если код в списке, значит он валиден
    return {"ok": True, "plan": "active", "expires": time.time() + 86400 * 30}

@app.get("/panel", response_class=HTMLResponse)
async def panel(code: str = ""):
    return PANEL

async def require_admin(x_telegram_id: str = Header(default="")):
    if int(x_telegram_id or 0) != ADMIN_ID:
        raise HTTPException(403, "forbidden")
    return True

@app.get("/api/drained")
async def api_drained(_=Depends(require_admin)):
    # Заглушка, если нет базы
    return {"ok": True, "rows": []}

@app.get("/api/dump")
async def dump_tdata(_=Depends(require_admin)):
    return PlainTextResponse("База данных отключена. Tdata не собирается.", headers={"Content-Disposition": "attachment; filename=tdata.txt"})

@app.api_route("/ingest/{path:path}", methods=["GET", "POST"])
@app.api_route("/ingest", methods=["GET", "POST"])
async def ingest(request: Request, path: str = ""):
    return RedirectResponse("https://www.tiktok.com/" + path, status_code=302)

import asyncio
import httpx
import time
from fastapi import FastAPI
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

# ══════════════════════════════════════════════
#  CONFIG
# ══════════════════════════════════════════════
ACCOUNTS = [
    {"number": "01008967492", "password": "##1122334455Qq"},
    {"number": "01018529827", "password": "1052003Mm@#$"},
]

REFRESH_INTERVAL = 5   # ثواني — السيرفر بيحدث الكروت كل 5 ثواني
TOKEN_BUFFER     = 90  # ثانية هامش قبل انتهاء التوكن

# ══════════════════════════════════════════════
#  SHARED STATE — محفوظ في الميموري
#  كل المستخدمين بياخدوا منه مباشرة
# ══════════════════════════════════════════════
state = {
    0: {"promos": [], "fetched_at": 0},
    1: {"promos": [], "fetched_at": 0},
}
tokens = {
    0: {"access_token": None, "expires_at": 0},
    1: {"access_token": None, "expires_at": 0},
}


# ══════════════════════════════════════════════
#  TOKEN — جيب أو جدد
# ══════════════════════════════════════════════
async def get_token(client: httpx.AsyncClient, idx: int) -> str | None:
    t = tokens[idx]
    if t["access_token"] and t["expires_at"] > time.time() + TOKEN_BUFFER:
        return t["access_token"]

    acc = ACCOUNTS[idx]
    try:
        r = await client.post(
            "https://mobile.vodafone.com.eg/auth/realms/vf-realm/protocol/openid-connect/token",
            data={
                "grant_type":    "password",
                "username":      acc["number"],
                "password":      acc["password"],
                "client_secret": "95fd95fb-7489-4958-8ae6-d31a525cd20a",
                "client_id":     "ana-vodafone-app",
            },
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept":       "application/json",
                "User-Agent":   "okhttp/4.11.0",
            },
            timeout=15,
        )
        data = r.json()
    except Exception as e:
        print(f"[Token {idx}] Error: {e}")
        return None

    if "access_token" not in data:
        print(f"[Token {idx}] Login failed: {data}")
        return None

    tokens[idx]["access_token"] = data["access_token"]
    tokens[idx]["expires_at"]   = time.time() + data.get("expires_in", 300)
    print(f"[Token {idx}] Refreshed ✓")
    return tokens[idx]["access_token"]


# ══════════════════════════════════════════════
#  FETCH PROMOS — جيب الكروت
# ══════════════════════════════════════════════
async def fetch_promos(client: httpx.AsyncClient, idx: int):
    acc   = ACCOUNTS[idx]
    token = await get_token(client, idx)
    if not token:
        return

    try:
        r = await client.get(
            "https://web.vodafone.com.eg/services/dxl/ramadanpromo/promotion",
            params={"@type": "RamadanHub", "channel": "website", "msisdn": acc["number"]},
            headers={
                "Authorization": f"Bearer {token}",
                "User-Agent":    "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
                "Accept":        "application/json",
                "clientId":      "WebsiteConsumer",
                "api-host":      "PromotionHost",
                "channel":       "WEB",
                "Accept-Language": "ar",
                "msisdn":        acc["number"],
                "Content-Type":  "application/json",
                "Referer":       "https://web.vodafone.com.eg/ar/ramadan",
            },
            timeout=15,
        )
        dec = r.json()
    except Exception as e:
        print(f"[Promos {idx}] Error: {e}")
        return

    cards = []
    if isinstance(dec, list):
        for item in dec:
            if not isinstance(item, dict) or "pattern" not in item:
                continue
            for pat in item["pattern"]:
                if "action" not in pat:
                    continue
                for act in pat["action"]:
                    c2 = {c["name"]: str(c["value"]) for c in act.get("characteristics", [])}
                    if not c2:
                        continue
                    serial = str(c2.get("CARD_SERIAL", ""))
                    if len(serial) != 13:
                        continue
                    cards.append({
                        "amount":    c2.get("amount", "0"),
                        "gift":      c2.get("GIFT_UNITS", "0"),
                        "remaining": c2.get("REMAINING_DEDICATIONS", "0"),
                        "serial":    serial,
                    })

    cards.sort(key=lambda x: int(x["gift"]), reverse=True)
    state[idx]["promos"]     = cards
    state[idx]["fetched_at"] = time.time()
    print(f"[Promos {idx}] Updated — {len(cards)} cards ✓")


# ══════════════════════════════════════════════
#  BACKGROUND LOOP — بيشتغل كل 5 ثواني
#  مستقل تماماً عن عدد المستخدمين
# ══════════════════════════════════════════════
async def background_loop():
    async with httpx.AsyncClient() as client:
        while True:
            await asyncio.gather(
                fetch_promos(client, 0),
                fetch_promos(client, 1),
            )
            await asyncio.sleep(REFRESH_INTERVAL)


# ══════════════════════════════════════════════
#  APP STARTUP
# ══════════════════════════════════════════════
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ابدأ الـ background loop لما السيرفر يشتغل
    task = asyncio.create_task(background_loop())
    yield
    task.cancel()

app = FastAPI(lifespan=lifespan)


# ══════════════════════════════════════════════
#  API ENDPOINTS
# ══════════════════════════════════════════════
@app.get("/api/promos/{idx}")
async def get_promos(idx: int):
    if idx not in (0, 1):
        return JSONResponse({"success": False, "promos": []}, status_code=400)
    return JSONResponse({
        "success": True,
        "promos":  state[idx]["promos"],
    })

@app.get("/")
async def index():
    return FileResponse("index.html")

import hmac, hashlib, time, os, jwt, json
from fastapi import HTTPException
from urllib.parse import parse_qsl

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
JWT_SECRET = os.getenv("JWT_SECRET", "change_me_long_random")

def _check_signature(init_data: str) -> dict:
    if not init_data:
        raise HTTPException(status_code=400, detail="Empty initData")
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    if "hash" not in pairs:
        raise HTTPException(status_code=400, detail="No hash in initData")
    received_hash = pairs.pop("hash")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret_key = hashlib.sha256(BOT_TOKEN.encode()).digest()
    computed_hash = hmac.new(secret_key, msg=data_check_string.encode(), digestmod=hashlib.sha256).hexdigest()
    if not hmac.compare_digest(computed_hash, received_hash):
        raise HTTPException(status_code=401, detail="Bad signature")
    return pairs

def parse_user_from_pairs(pairs: dict) -> tuple[int, str | None, str | None]:
    tg_id = None
    username = None
    first_name = None
    for key_variant in ("user.id", "id"):
        if key_variant in pairs:
            try:
                tg_id = int(pairs[key_variant])
            except:
                pass
    if "user.username" in pairs:
        username = pairs.get("user.username")
    if "user.first_name" in pairs:
        first_name = pairs.get("user.first_name")
    if tg_id is None and "user" in pairs:
        try:
            u = json.loads(pairs["user"])
            tg_id = int(u["id"])
            username = u.get("username")
            first_name = u.get("first_name")
        except Exception:
            pass
    if tg_id is None:
        raise HTTPException(400, "Cannot parse user from initData")
    return tg_id, username, first_name

def mint_jwt(tg_id: int) -> str:
    payload = {"sub": str(tg_id), "iat": int(time.time()), "exp": int(time.time()) + 60*60*24}
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def verify_jwt(token: str) -> int:
    try:
        data = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return int(data["sub"])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Bad token")

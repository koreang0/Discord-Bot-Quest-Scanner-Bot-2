from datetime import datetime, timezone
from typing import Any
import aiohttp

COUNTRIES = {
    "US":"United States 🇺🇸","GB":"United Kingdom 🇬🇧","KR":"South Korea 🇰🇷",
    "JP":"Japan 🇯🇵","DE":"Germany 🇩🇪","FR":"France 🇫🇷","CA":"Canada 🇨🇦",
    "AU":"Australia 🇦🇺","BR":"Brazil 🇧🇷","ES":"Spain 🇪🇸","IT":"Italy 🇮🇹",
    "NL":"Netherlands 🇳🇱","SE":"Sweden 🇸🇪","NO":"Norway 🇳🇴","DK":"Denmark 🇩🇰",
    "PL":"Poland 🇵🇱","TR":"Türkiye 🇹🇷"
}

def pick(obj, *keys, default=None):
    for key in keys:
        value = obj.get(key)
        if value not in (None, ""):
            return value
    return default

def parse_datetime(value: Any):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        if value > 10_000_000_000:
            value /= 1000
        return datetime.fromtimestamp(value, tz=timezone.utc)
    if isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            return None
    return None

def normalize_country(value):
    if isinstance(value, str):
        code = value.strip().upper()
        if len(code) == 2 and code.isalpha():
            return code, COUNTRIES.get(code, code)
        return None, value
    if isinstance(value, dict):
        code = pick(value, "country_code","countryCode","iso2","iso","code","country")
        name = pick(value, "country_name","countryName","name","label")
        if isinstance(code, str):
            code = code.upper()
        return code, name or (COUNTRIES.get(code, code) if code else None)
    return None, None

def normalize(item):
    qid = str(pick(item, "id","quest_id","questId","uuid", default=""))
    name = str(pick(item, "name","title","quest_name","questName", default="Unnamed Quest"))
    game = pick(item, "game","game_name","gameName","brand")
    reward = pick(item, "reward","reward_text","rewardText","rewards")
    url = pick(item, "url","quest_url","questUrl","link")
    raw_country = pick(item, "country","country_code","countryCode","region","availability","available_in","availableIn")
    code, country = normalize_country(raw_country)
    starts = parse_datetime(pick(item, "starts_at","start_at","startAt","start_date","startsAt"))
    ends = parse_datetime(pick(item, "ends_at","end_at","endAt","end_date","expires_at","expiresAt"))
    now = datetime.now(timezone.utc)
    active = not ((starts and now < starts) or (ends and now >= ends))
    return {
        "id": qid or name, "name": name, "game": str(game) if game is not None else None,
        "reward": str(reward) if reward is not None else None, "country_code": code,
        "country_name": country, "starts_at": starts.isoformat() if starts else None,
        "ends_at": ends.isoformat() if ends else None, "url": str(url) if url else None,
        "active": active
    }

class QuestSource:
    def __init__(self, url):
        self.url = url

    async def fetch(self):
        if not self.url:
            raise RuntimeError("QUEST_SOURCE_URL is not configured.")
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(
                self.url, headers={"User-Agent":"DiscordQuestScanner/1.0"}
            ) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)

        if isinstance(payload, list):
            items = payload
        elif isinstance(payload, dict):
            items = pick(payload, "quests","data","results", default=[])
        else:
            items = []

        if not isinstance(items, list):
            raise ValueError("Unsupported Quest API response format.")
        return [normalize(x) for x in items if isinstance(x, dict)]

"""Tip of the Day: one tip per calendar date, generated once and then cached on disk."""
import json
from datetime import date

from . import llm
from .config import settings
from .prompts import TIP_PROMPT, TIP_TOPICS


def _cache_file():
    return settings.data_dir / "tips_cache.json"


def _load() -> dict:
    try:
        return json.loads(_cache_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def topic_for(day: date, offset: int = 0) -> str:
    return TIP_TOPICS[(day.toordinal() + offset) % len(TIP_TOPICS)]


def get_tip(day: date, offset: int = 0) -> dict:
    """offset=0 is the tip of the day; offset>0 gives 'another tip' on a different topic."""
    cache = _load()
    cache_key = f"{day.isoformat()}#{offset}"
    if cache_key in cache:
        return cache[cache_key]

    topic = topic_for(day, offset)
    text = llm.generate([{"role": "user", "text": TIP_PROMPT.format(topic=topic)}])
    tip = {"date": day.isoformat(), "topic": topic, "tip": text}

    # keep only today's entries so the cache stays small
    cache = {k: v for k, v in cache.items() if k.startswith(day.isoformat())}
    cache[cache_key] = tip
    try:
        _cache_file().write_text(json.dumps(cache, indent=2), encoding="utf-8")
    except OSError:
        pass
    return tip

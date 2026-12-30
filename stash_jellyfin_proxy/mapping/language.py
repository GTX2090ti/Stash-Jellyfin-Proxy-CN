"""Language for server-generated protocol strings.

Some Jellyfin payload fields cannot be translated by the Web UI's i18n
engine, because they are assembled in Python and arrive inside a JSON
body: the performer `Overview` (mapping/performer.py) and the media
library names (endpoints/views.py). They used to read `runtime.UI_LANGUAGE`
directly, which meant switching the dashboard language silently changed
what every media client sees.

Resolution order (first explicit value wins):

    1. the current request's player profile `protocol_language`
       (`[player.<name>] protocol_language = zh|en`) — per client;
    2. `runtime.PROTOCOL_LANGUAGE` (conf / env / Web UI) — instance switch,
       "auto" means "keep looking";
    3. `runtime.UI_LANGUAGE` (conf / env / Web UI) — the dashboard default;
    4. Chinese — this fork's historical default, so an untouched config
       behaves exactly as before.

`auto`, empty and unrecognised values fall through to the next level, so a
typo can never pin a client to the wrong language. Every level is
switchable at runtime: the Web UI writes PROTOCOL_LANGUAGE / UI_LANGUAGE
live, and per-client overrides come from the [player.*] sections.
"""
from stash_jellyfin_proxy import runtime


def _normalise(value) -> str:
    """`zh*` -> "zh", `en*` -> "en", anything else -> "" (fall through)."""
    raw = str(value or "").strip().lower()
    if raw.startswith("zh"):
        return "zh"
    if raw.startswith("en"):
        return "en"
    return ""


def protocol_language() -> str:
    """Language ("zh" | "en") for strings the proxy generates itself.

    Safe to call from anywhere: outside a request there is no profile, so
    it falls through to the instance settings and finally to the default.
    """
    try:
        from stash_jellyfin_proxy.players.matcher import current_profile
        profile_pref = _normalise(getattr(current_profile(), "protocol_language", ""))
    except Exception:  # pragma: no cover - matcher must never break mapping
        profile_pref = ""
    if profile_pref:
        return profile_pref

    for attr in ("PROTOCOL_LANGUAGE", "UI_LANGUAGE"):
        pref = _normalise(getattr(runtime, attr, "auto"))
        if pref:
            return pref

    return "zh"


def is_chinese() -> bool:
    """Convenience for call sites that only branch on the language."""
    return protocol_language() == "zh"

"""Language for server-generated protocol strings.

Some Jellyfin payload fields cannot be translated by the Web UI's i18n
engine, because they are assembled in Python and arrive inside a JSON
body: the performer `Overview` (mapping/performer.py) and the media
library names (endpoints/views.py). They used to read `runtime.UI_LANGUAGE`
directly, which had two problems:

1. `UI_LANGUAGE` is a *Web UI* setting. Tying protocol payloads to it
   means switching the dashboard language silently changes what every
   media client sees.
2. Its `auto` value resolved to Chinese, so the protocol layer emitted
   Chinese by default — contradicting MULTIFILE-AND-I18N.md §3.5.

Resolution order (first hit wins):

    1. the current request's player profile `protocol_language`
       (`[player.<name>] protocol_language = zh|en`), so one client can be
       served Chinese while another gets English;
    2. `runtime.UI_LANGUAGE` (conf / env), as the instance-wide default;
    3. English.

`auto` — and any unrecognised value — resolves to English: protocol
payloads stay language-neutral unless Chinese is asked for explicitly.
Set `UI_LANGUAGE = zh` (or a per-profile `protocol_language = zh`) to get
the previous Chinese behaviour back.
"""
from stash_jellyfin_proxy import runtime

_ZH = ("zh", "zh-cn", "zh-tw", "zh-hans", "zh-hant")


def _normalise(value) -> str:
    """`zh*` -> "zh", `en*` -> "en", anything else (incl. "auto") -> ""."""
    raw = str(value or "").strip().lower()
    if raw.startswith("zh") or raw in _ZH:
        return "zh"
    if raw.startswith("en"):
        return "en"
    return ""


def protocol_language() -> str:
    """Language ("zh" | "en") for strings the proxy generates itself.

    Safe to call from anywhere: outside a request there is no profile, so
    it falls back to the instance-wide setting, and finally to English.
    """
    try:
        from stash_jellyfin_proxy.players.matcher import current_profile
        profile_pref = _normalise(getattr(current_profile(), "protocol_language", ""))
    except Exception:  # pragma: no cover - matcher must never break mapping
        profile_pref = ""

    if profile_pref:
        return profile_pref

    instance_pref = _normalise(getattr(runtime, "UI_LANGUAGE", "auto"))
    return instance_pref or "en"


def is_chinese() -> bool:
    """Convenience for call sites that only branch on the language."""
    return protocol_language() == "zh"

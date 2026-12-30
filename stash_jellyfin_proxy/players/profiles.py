"""Player profiles — config-driven per-client rendering behavior.

Profiles come from [player.<name>] sections in the config. The migration
writes sensible defaults for swiftfin / infuse / senplayer / default.
Users edit via the Web UI; the file is the persistence format.

A Profile is the resolved view — immutable per-request, cached per-UA.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class Profile:
    name: str                       # section suffix, e.g. "swiftfin"
    user_agent_match: str           # substring matched against UA (empty for default)
    performer_type: str             # "Person" or "BoxSet"
    poster_format: str              # "portrait" or "landscape"
    # Playlist rendering mode. True = native shape (CollectionType=playlists,
    # Type=Playlist) — Infuse and the Jellyfin web client get full create/
    # edit/delete UI. False = compat shape (CollectionType=movies, Type=BoxSet)
    # — Swiftfin and SenPlayer can browse + play but not manage, since their
    # UI doesn't render the native Playlist types.
    playlist_native: bool = True
    # Type for studio items. "BoxSet" is the compat shape (a folder of
    # scenes); some clients route BoxSet into their Collections view instead
    # of listing the studio's scenes, so they get the semantically correct
    # "Studio" BaseItemKind. See _STUDIO_TYPE_PROFILES.
    studio_type: str = "BoxSet"
    # Issue #29 (experimental): present each playlist as a one-season Series
    # whose Episodes are the playlist scenes in stored order. SenPlayer only
    # offers Next/Previous for Episodes (it walks /Shows/{id}/Episodes), so
    # this is the shape that gives it a working queue. Off by default.
    playlist_as_series: bool = False
    # Issue #29: present Studio folders as a Series
    # (seasons = scene year) for the same reason. Default on for SenPlayer.
    folders_as_series: bool = False
    # Infuse shows a scene's studio and genres only as plain text, but it
    # passes Cast & Crew ids straight through to /Items?personIds=. With
    # these on, the studio and the scene's genres (per the global genre
    # settings) are appended to People so a tap opens their scenes. Off by
    # default: other clients would list them as people.
    cast_studio: bool = False
    cast_tags: bool = False
    # Infuse draws an Episode with its season's poster and its series'
    # backdrop, i.e. the studio image. With this on, episodes listed outside
    # their series show their own picture (mapping/episode_art.py). Default
    # on for Infuse only: each such episode gets its own series id, which a
    # client that indexes the library may list as separate shows.
    episode_own_artwork: bool = False
    # Language for strings the proxy generates itself (performer Overview,
    # media library names). "zh" / "en"; empty means "inherit the instance
    # setting" (runtime.UI_LANGUAGE, which itself defaults to English for
    # protocol payloads). See mapping/language.py.
    protocol_language: str = ""


# Profiles where a BoxSet-typed studio lands in the client's Collections
# ("集合") view instead of showing the studio's scenes. These get
# Type=Studio for /Items/{id} and studio list entries; the client then
# browses via ParentId=studio-N or StudioIds= queries, both supported.
#   SenPlayer / Yamby: tapping a studio fetched /Users/{u}/Items/studio-N,
#   saw Type=BoxSet and jumped to the Collections screen (user report
#   2026-09-16). Explicit `studio_type` in a [player.*] section overrides
#   the sentinel.
_STUDIO_TYPE_PROFILES: Dict[str, str] = {
    "senplayer": "Studio",
    "yamby": "Studio",
}


# Profiles whose UI doesn't render native Playlist items — exposed in compat
# mode (movies/BoxSet) so users can still browse and play. Used as a fallback
# when the config doesn't pin `playlist_native` explicitly.
#
#   Swiftfin:   CollectionType.supportedCases excludes .playlists,
#               BaseItemKind.supportedCases excludes .playlist
#               (jellyfin/Swiftfin main, 2026; tracking issue #609 still open).
#               Browses fine when shaped as movies/BoxSet.
#   SenPlayer:  closed-source; no Jellyfin-playlist UI per App Store / forum.
_PLAYLISTS_NON_NATIVE_PROFILES = frozenset({"swiftfin", "senplayer"})

# Profiles that get playlists shaped as Series → Season → Episodes when the
# config doesn't pin `playlist_as_series` explicitly (issue #29).
#
#   SenPlayer:  builds a Next/Previous queue only for Episodes (walks
#               /Shows/{id}/Episodes). For Movie items in a folder/playlist it
#               plays a queue of one — same on a real Jellyfin 10.10 server.
_PLAYLISTS_AS_SERIES_PROFILES = frozenset({"senplayer"})
# Same reasoning for Studio folders (folders_as_series). Tags stay as-is.
_FOLDERS_AS_SERIES_PROFILES = frozenset({"senplayer"})
# Infuse is the client known to draw episodes with the series artwork.
_EPISODE_OWN_ARTWORK_PROFILES = frozenset({"infuse"})


# Fallback if [player.default] is missing from config (migration failure, etc.).
_HARDCODED_DEFAULT = Profile(
    name="default",
    user_agent_match="",
    performer_type="BoxSet",
    poster_format="landscape",
    playlist_native=True,
    studio_type="BoxSet",
)


def _parse_bool(raw: str, default: bool) -> bool:
    """Same truthy parse the config helpers use, inlined to avoid a circular
    import (config.helpers imports nothing from players)."""
    if raw is None:
        return default
    return str(raw).strip().lower() in ("true", "yes", "1", "on")


def _parse_language(raw) -> str:
    """`protocol_language` from a [player.*] section: "zh" / "en" / "".

    Anything else (including "auto") means "inherit the instance setting",
    so a typo can never silently pin a client to the wrong language.
    """
    value = str(raw or "").strip().lower()
    if value.startswith("zh"):
        return "zh"
    if value.startswith("en"):
        return "en"
    return ""


def load_profiles(sections: Dict[str, Dict[str, str]]) -> List[Profile]:
    """Load profiles from a dict-of-dicts (as produced by the section-aware
    config loader). Returns a list with [player.default] last so matching
    iterates specific profiles first and falls through.

    Missing fields fall back to the default profile's values. Missing
    [player.default] is tolerated — we synthesize one — but logged by the
    caller."""
    default_cfg = sections.get("player.default", {})
    default = Profile(
        name="default",
        user_agent_match="",
        performer_type=default_cfg.get("performer_type", _HARDCODED_DEFAULT.performer_type),
        poster_format=default_cfg.get("poster_format", _HARDCODED_DEFAULT.poster_format),
        playlist_native=_parse_bool(
            default_cfg.get("playlist_native"), _HARDCODED_DEFAULT.playlist_native
        ),
        studio_type=default_cfg.get("studio_type", _HARDCODED_DEFAULT.studio_type),
        playlist_as_series=_parse_bool(default_cfg.get("playlist_as_series"), False),
        cast_studio=_parse_bool(default_cfg.get("cast_studio"), False),
        cast_tags=_parse_bool(default_cfg.get("cast_tags"), False),
        episode_own_artwork=_parse_bool(default_cfg.get("episode_own_artwork"), False),
        protocol_language=_parse_language(default_cfg.get("protocol_language")),
    )

    profiles: List[Profile] = []
    for section_name, body in sections.items():
        if not section_name.startswith("player.") or section_name == "player.default":
            continue
        name = section_name[len("player."):]
        # Default playlist_native from config if explicitly set; otherwise
        # compat-mode for known clients without playlist UI, native for the rest.
        if "playlist_native" in body:
            playlist_native = _parse_bool(body.get("playlist_native"), True)
        else:
            playlist_native = name not in _PLAYLISTS_NON_NATIVE_PROFILES
        # studio_type: explicit config wins; else per-client sentinel
        # (clients that misroute BoxSet studios); else the default.
        if "studio_type" in body:
            studio_type = body["studio_type"]
        else:
            studio_type = _STUDIO_TYPE_PROFILES.get(name, default.studio_type)
        profiles.append(Profile(
            name=name,
            user_agent_match=body.get("user_agent_match", ""),
            performer_type=body.get("performer_type", default.performer_type),
            poster_format=body.get("poster_format", default.poster_format),
            playlist_native=playlist_native,
            studio_type=studio_type,
            playlist_as_series=_parse_bool(
                body.get("playlist_as_series"), name in _PLAYLISTS_AS_SERIES_PROFILES
            ),
            folders_as_series=_parse_bool(
                body.get("folders_as_series"), name in _FOLDERS_AS_SERIES_PROFILES
            ),
            cast_studio=_parse_bool(body.get("cast_studio"), False),
            cast_tags=_parse_bool(body.get("cast_tags"), False),
            episode_own_artwork=_parse_bool(
                body.get("episode_own_artwork"), name in _EPISODE_OWN_ARTWORK_PROFILES
            ),
            protocol_language=(
                _parse_language(body.get("protocol_language"))
                or default.protocol_language
            ),
        ))
    profiles.append(default)
    return profiles


def hardcoded_default() -> Profile:
    """Accessor for the hardcoded fallback — used when config has no
    [player.default] and we need a last-resort profile."""
    return _HARDCODED_DEFAULT

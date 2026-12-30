"""Protocol-layer language resolution (mapping/language.py).

The proxy generates a few strings itself — the performer Overview and the
media library names — so they cannot be translated by the Web UI's i18n
engine. These tests pin the resolution order and the switchability:

    profile.protocol_language  >  PROTOCOL_LANGUAGE  >  UI_LANGUAGE  >  zh

Every level is switchable at runtime; "auto" / empty / unknown values fall
through to the next level, and an untouched config keeps this fork's
historical Chinese default.
"""
import pytest

from stash_jellyfin_proxy import runtime
from stash_jellyfin_proxy.endpoints import views as views_mod
from stash_jellyfin_proxy.mapping.language import is_chinese, protocol_language
from stash_jellyfin_proxy.players import matcher
from stash_jellyfin_proxy.players.profiles import Profile, load_profiles


@pytest.fixture(autouse=True)
def _clean_language(monkeypatch):
    """No request profile, both instance settings back to their defaults."""
    monkeypatch.setattr(runtime, "UI_LANGUAGE", "auto")
    monkeypatch.setattr(runtime, "PROTOCOL_LANGUAGE", "auto")
    token = matcher.set_current_profile(matcher.hardcoded_default())
    yield
    matcher.reset_current_profile(token)


def _profile(**over) -> Profile:
    base = dict(name="test", user_agent_match="Test", performer_type="BoxSet",
                poster_format="landscape")
    base.update(over)
    return Profile(**base)


def test_untouched_config_keeps_the_historical_chinese_default():
    assert protocol_language() == "zh"
    assert is_chinese() is True


@pytest.mark.parametrize("value,expected", [
    ("en", "en"), ("EN", "en"), ("en-US", "en"),
    ("zh", "zh"), ("zh-CN", "zh"), ("ZH", "zh"),
])
def test_protocol_language_switch(monkeypatch, value, expected):
    monkeypatch.setattr(runtime, "PROTOCOL_LANGUAGE", value)
    assert protocol_language() == expected


@pytest.mark.parametrize("value", ["auto", "", "nonsense"])
def test_unknown_protocol_language_falls_through(monkeypatch, value):
    monkeypatch.setattr(runtime, "PROTOCOL_LANGUAGE", value)
    monkeypatch.setattr(runtime, "UI_LANGUAGE", "en")
    assert protocol_language() == "en"

    monkeypatch.setattr(runtime, "UI_LANGUAGE", "auto")
    assert protocol_language() == "zh"


def test_protocol_language_beats_ui_language(monkeypatch):
    """The instance switch decouples client text from the dashboard."""
    monkeypatch.setattr(runtime, "UI_LANGUAGE", "zh")
    monkeypatch.setattr(runtime, "PROTOCOL_LANGUAGE", "en")
    assert protocol_language() == "en"

    monkeypatch.setattr(runtime, "UI_LANGUAGE", "en")
    monkeypatch.setattr(runtime, "PROTOCOL_LANGUAGE", "zh")
    assert protocol_language() == "zh"


def test_profile_beats_both_instance_settings(monkeypatch):
    """A per-client opt-in wins over everything."""
    monkeypatch.setattr(runtime, "UI_LANGUAGE", "zh")
    monkeypatch.setattr(runtime, "PROTOCOL_LANGUAGE", "zh")
    token = matcher.set_current_profile(_profile(protocol_language="en"))
    try:
        assert protocol_language() == "en"
    finally:
        matcher.reset_current_profile(token)


def test_empty_profile_language_inherits(monkeypatch):
    monkeypatch.setattr(runtime, "PROTOCOL_LANGUAGE", "en")
    token = matcher.set_current_profile(_profile(protocol_language=""))
    try:
        assert protocol_language() == "en"
    finally:
        matcher.reset_current_profile(token)


def test_library_names_follow_the_language(monkeypatch):
    assert views_mod._library_name("root-scenes") == "场景"
    assert views_mod._library_name("root-playlists") == "播放列表"

    monkeypatch.setattr(runtime, "PROTOCOL_LANGUAGE", "en")
    assert views_mod._library_name("root-scenes") == "Scenes"
    assert views_mod._library_name("root-playlists") == "Playlists"


def test_tag_group_libraries_keep_their_own_name(monkeypatch):
    """TAG_GROUPS folders are named after the user's Stash tags."""
    assert views_mod._library_name("tag-some-tag") == "tag-some-tag"
    monkeypatch.setattr(runtime, "PROTOCOL_LANGUAGE", "en")
    assert views_mod._library_name("tag-some-tag") == "tag-some-tag"


def test_profile_language_is_parsed_from_config_sections():
    profiles = {p.name: p for p in load_profiles({
        "player.senplayer": {"user_agent_match": "SenPlayer", "protocol_language": "zh"},
        "player.infuse": {"user_agent_match": "Infuse", "protocol_language": "en"},
        "player.other": {"user_agent_match": "Other"},
        "player.default": {"protocol_language": "zh"},
    })}
    assert profiles["senplayer"].protocol_language == "zh"
    assert profiles["infuse"].protocol_language == "en"
    # Not set on the section -> inherits [player.default].
    assert profiles["other"].protocol_language == "zh"
    assert profiles["default"].protocol_language == "zh"


def test_unknown_profile_language_falls_back_to_inherit():
    profiles = {p.name: p for p in load_profiles({
        "player.weird": {"user_agent_match": "Weird", "protocol_language": "klingon"},
        "player.default": {},
    })}
    assert profiles["weird"].protocol_language == ""

"""Performer → Jellyfin Person/BoxSet item shaping.

Extracted from `endpoints/items.py::_fetch_performer_packet` so the LIST
endpoint (`/Persons`) and the DETAIL endpoint (`/Items/performer-{id}`)
cannot drift apart.

Why this module exists
----------------------
The list endpoint used to emit a 6-key stub — Name, Id, Type, ImageTags,
ImageBlurHashes, BackdropImageTags (+ ChildCount) — while the detail
endpoint returned a full packet with Overview, SortName, UserData,
PremiereDate, ProductionYear, CommunityRating, Genres and Tags. Clients
render their People rail straight from the list response, so every one of
those fields was missing where it is actually displayed:

* no `UserData`     → the favourite heart never filled in on the rail
* no `SortName`     → name sorting used the raw display string, so
                      articles / prefixes sorted wrongly
* no `Overview`     → cards and rows had no subtitle text
* no `PremiereDate` / `ProductionYear` → no birth year anywhere in a list

Both paths now build items through `performer_fields`, so a field added
here shows up in both places at once.
"""
from typing import Any, Dict, List, Optional

from stash_jellyfin_proxy import runtime
from stash_jellyfin_proxy.util.dates import premiere_timestamp

# Fields the performer packet query must select. Kept as a constant so the
# list query and the detail query cannot ask for different shapes.
PACKET_FIELDS = (
    "id name disambiguation gender birthdate death_date "
    "ethnicity country hair_color eye_color "
    "height_cm weight measurements fake_tits "
    "career_start career_end tattoos piercings "
    "alias_list details rating100 favorite scene_count image_path "
    "tags { id name } "
    "stash_ids { endpoint stash_id }"
)

# Lighter field set for list views: enough for the fields a client renders
# in a grid (favourite state, sort key, birth year, rating, tags) without
# the body-measurement fields that only the About panel reads. Keeps the
# list query cheap across 261 performers.
LIST_FIELDS = (
    "id name disambiguation birthdate death_date "
    "rating100 favorite scene_count image_path alias_list details "
    "gender country career_start career_end "
    "tags { id name } "
    "stash_ids { endpoint stash_id }"
)


def _t(zh: str, en: str) -> str:
    """Pick the UI language for server-generated prose.

    This Overview is synthesised in Python, so the front-end translator in
    i18n.js can never see it — it rewrites DOM text nodes, and this string
    arrives already-assembled in a JSON payload. It therefore has to be
    localised here, or a Chinese user gets an English actor card.

    "auto" resolves to Chinese rather than falling back to English: this
    proxy is operated by a Chinese user, and the language switcher in the
    sidebar still overrides the choice at runtime for anyone who wants
    English.
    """
    from stash_jellyfin_proxy import runtime
    pref = str(getattr(runtime, "UI_LANGUAGE", "auto") or "auto").lower()
    return en if pref.startswith("en") else zh


def _age_from(birthdate: str) -> Optional[int]:
    try:
        import datetime as _dt
        today = _dt.date.today()
        birth = _dt.date.fromisoformat(birthdate)
        return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
    except Exception:
        return None


def build_overview(performer: Dict[str, Any]) -> str:
    """Synthesise a readable summary from the structured attributes.

    Stash rarely carries a hand-written bio, so a Person/BoxSet item with
    no Overview renders as a blank card. Builds one short sentence from
    gender/age/country/career/scene-count, then paragraphs for physical
    attributes, body mods and aliases.
    """
    bits: List[str] = []
    gender = (performer.get("gender") or "").lower()
    if gender == "female":
        bits.append(_t("女性演员", "Female performer"))
    elif gender == "male":
        bits.append(_t("男性演员", "Male performer"))
    elif gender:
        label = gender.replace("_", " ").capitalize()
        bits.append(_t(label + "演员", label + " performer"))
    else:
        bits.append(_t("演员", "Performer"))

    bd = performer.get("birthdate")
    if bd:
        if performer.get("death_date"):
            bits[-1] += _t(f"，生于 {bd}", f", born {bd}")
        else:
            age = _age_from(bd)
            bits[-1] += (_t(f"，生于 {bd}（{age} 岁）", f", born {bd} ({age})")
                     if age is not None else _t(f"，生于 {bd}", f", born {bd}"))

    if performer.get("country"):
        bits.append(_t(f"来自 {performer['country']}", f"from {performer['country']}"))

    c_start, c_end = performer.get("career_start"), performer.get("career_end")
    if c_start and c_end and c_start != c_end:
        bits.append(_t(f"活跃于 {c_start}–{c_end}", f"active {c_start}–{c_end}"))
    elif c_start:
        bits.append(_t(f"{c_start} 年起活跃", f"active since {c_start}"))

    scene_count = int(performer.get("scene_count") or 0)
    if scene_count:
        bits.append(_t(f"片库中有 {scene_count} 部作品",
                       f"{scene_count} scene{'s' if scene_count != 1 else ''} in library"))

    # Chinese joins with a full-width comma and no trailing space; English
    # keeps ", " and the full stop.
    zh = _t("z", "e") == "z"
    parts = ["，".join(bits) + "。" if zh else ", ".join(bits) + "."]

    phys: List[str] = []
    if performer.get("height_cm"):
        cm = int(performer["height_cm"])
        inches = round(cm / 2.54)
        phys.append(_t(f"身高：{cm} cm（{inches // 12} 尺 {inches % 12} 英寸）",
                       f"Height: {cm} cm ({inches // 12}'{inches % 12}\")"))
    if performer.get("weight"):
        phys.append(_t(f"体重：{performer['weight']} kg",
                       f"Weight: {performer['weight']} kg"))
    if performer.get("measurements"):
        phys.append(_t(f"三围：{performer['measurements']}",
                       f"Measurements: {performer['measurements']}"))
    if performer.get("fake_tits"):
        phys.append(_t(f"胸部：{performer['fake_tits']}",
                       f"Breasts: {performer['fake_tits']}"))
    if performer.get("ethnicity"):
        phys.append(_t(f"族裔：{performer['ethnicity']}",
                       f"Ethnicity: {performer['ethnicity']}"))
    if performer.get("hair_color"):
        phys.append(_t(f"发色：{performer['hair_color']}",
                       f"Hair: {performer['hair_color']}"))
    if performer.get("eye_color"):
        phys.append(_t(f"瞳色：{performer['eye_color']}",
                       f"Eyes: {performer['eye_color']}"))
    if phys:
        parts.append("\n".join(phys))

    mods: List[str] = []
    if performer.get("tattoos"):
        mods.append(_t(f"纹身：{performer['tattoos']}",
                        f"Tattoos: {performer['tattoos']}"))
    if performer.get("piercings"):
        mods.append(_t(f"穿孔：{performer['piercings']}",
                        f"Piercings: {performer['piercings']}"))
    if mods:
        parts.append("\n".join(mods))

    aliases = [a for a in (performer.get("alias_list") or []) if a]
    if aliases:
        parts.append(_t("又名：" + "、".join(aliases),
                          "Also known as: " + ", ".join(aliases)))

    if performer.get("details"):
        parts.insert(0, performer["details"].strip())

    return "\n\n".join(parts)


def performer_fields(performer: Dict[str, Any], item_id: str,
                     item_type: str) -> Dict[str, Any]:
    """Build the full Jellyfin item for one performer.

    `item_type` is "Person" for Swiftfin's native screen, "BoxSet" for
    Infuse/SenPlayer (which also need CollectionType for the grid
    renderer). Same signature and output for both callers so the list and
    the detail view can never disagree.
    """
    from stash_jellyfin_proxy.util.sort import sort_name_for

    name = performer.get("name") or f"Performer {performer.get('id', '')}"
    has_image = bool(performer.get("image_path"))
    scene_count = int(performer.get("scene_count") or 0)

    item: Dict[str, Any] = {
        "Name": name,
        "SortName": sort_name_for(name),
        "Id": item_id,
        "ServerId": runtime.SERVER_ID,
        "Type": item_type,
        "IsFolder": True,
        "ImageTags": {"Primary": runtime.IMAGE_TAG} if has_image else {},
        "ImageBlurHashes": ({"Primary": {runtime.IMAGE_TAG: "000000"}, "Backdrop": {runtime.IMAGE_TAG: "000000"}}
                            if has_image else {}),
        "PrimaryImageAspectRatio": 0.6667,
        # Swiftfin's performer page fires a backdrop request only when this
        # is non-empty.
        "BackdropImageTags": [runtime.IMAGE_TAG] if has_image else [],
        "ChildCount": scene_count,
        "RecursiveItemCount": scene_count,
        "Overview": build_overview(performer),
        "UserData": {
            "PlaybackPositionTicks": 0, "PlayCount": 0,
            "IsFavorite": bool(performer.get("favorite")),
            "Played": False, "Key": item_id,
        },
    }

    # BoxSet-typed performers (Infuse/SenPlayer) need CollectionType for the
    # grid renderer. Person-typed ones skip it — Swiftfin renders its native
    # Person screen, which ignores it.
    if item_type == "BoxSet":
        item["CollectionType"] = "movies"

    if performer.get("rating100") is not None:
        try:
            item["CommunityRating"] = round(float(performer["rating100"]) / 10.0, 1)
        except (TypeError, ValueError):
            pass

    # Birthday doubles as PremiereDate / ProductionYear so clients that
    # only understand item vocabulary still show the year. Stash may store
    # only YYYY or YYYY-MM, so the timestamp goes through premiere_timestamp
    # (clients reject an item over a malformed date).
    bd = performer.get("birthdate")
    if bd:
        try:
            item["PremiereDate"] = premiere_timestamp(bd)
            item["ProductionYear"] = int(bd[:4])
        except (ValueError, TypeError):
            pass
    if performer.get("death_date"):
        try:
            item["EndDate"] = premiere_timestamp(performer["death_date"])
        except (ValueError, TypeError):
            pass

    tag_names = [
        (t.get("name") or "").strip()
        for t in (performer.get("tags") or [])
        if t.get("name")
    ]
    if tag_names:
        item["Genres"] = tag_names
        item["Tags"] = tag_names

    stash_ids = performer.get("stash_ids") or []
    if stash_ids and stash_ids[0].get("stash_id"):
        item["ProviderIds"] = {"StashDb": stash_ids[0]["stash_id"]}

    return item

"""Route-order guards for the proxy route table.

Starlette matches routes in registration order, so a route registered in
the wrong place is silently shadowed: the request still returns 200, just
from the wrong handler. `app.py` carries several "must stay above/below"
comments for exactly this reason, and nothing enforced them.

Two subtleties the checks below account for:

* Method matters. Starlette records a *partial* match when the path
  matches but the method doesn't, and keeps scanning, so a DELETE-only
  `/Items/{item_id}` registered early cannot shadow a GET to
  `/Items/Suggestions`. Ordering is therefore compared per method.
* Segment count matters. A bare `/Users/{uid}/Items/{id}` can never
  shadow `/Users/{uid}/Items/{id}/Similar`, so that family is not
  checked — only shapes that can actually collide.

Known cosmetic finding, deliberately not asserted as a failure:
`/Users/{user_id}/Items/{item_id}/LocalTrailers` is registered twice with
the same endpoint and method. The second registration is dead but
harmless; the duplicate check below only fails when two routes claim the
same (path, method) with *different* endpoints, which is the case that
actually changes behaviour.
"""
from starlette.routing import Route

from stash_jellyfin_proxy import app as app_mod


def _routes():
    """(index, path, methods, endpoint) for every Route, in order."""
    return [
        (i, r.path, set(r.methods or {"GET"}), r.endpoint)
        for i, r in enumerate(app_mod.routes)
        if isinstance(r, Route)
    ]


def _first_match_index(path: str, method: str = "GET") -> int:
    """Index of the first route that fully matches (path, method)."""
    for i, p, methods, _endpoint in _routes():
        if p == path and method in methods:
            return i
    raise AssertionError(f"no route matches {method} {path}")


def _segments(path: str):
    return [s for s in path.split("/") if s]


def test_catch_all_is_last():
    routes = _routes()
    assert routes[-1][1] == "/{path:path}", (
        f"last route is {routes[-1][1]} — the catch-all must stay last or "
        "it will swallow every route registered after it"
    )


def test_literal_items_routes_precede_bare_item_id():
    """`/Items/Suggestions` & co must win over `/Items/{item_id}` on GET.

    Otherwise "Suggestions" is treated as an item id and shipped to Stash
    GraphQL as a numeric id.
    """
    bare = _first_match_index("/Items/{item_id}", "GET")
    offenders = []
    for i, path, methods, _endpoint in _routes():
        segs = _segments(path)
        if len(segs) == 2 and segs[0] == "Items" and "{" not in segs[1]:
            if "GET" in methods and i > bare:
                offenders.append(path)
    assert not offenders, (
        f"{offenders} match GET and are registered after /Items/{{item_id}} "
        "— they would be resolved as an item id instead of their handler"
    )


def test_videos_subpaths_precede_bare_video_document():
    bare = _first_match_index("/Videos/{item_id}", "GET")
    offenders = [
        path for i, path, methods, _endpoint in _routes()
        if path.startswith("/Videos/")
        and len(_segments(path)) > 2
        and "GET" in methods
        and i > bare
    ]
    assert not offenders, (
        f"{offenders} registered after the bare /Videos/{{item_id}} route "
        "and would be captured by it"
    )


def test_no_conflicting_duplicate_path_method_pairs():
    """Two routes claiming the same (path, method) with different
    endpoints means the later one is unreachable — a real shadowing bug."""
    seen = {}
    conflicts = []
    for _i, path, methods, endpoint in _routes():
        for method in methods:
            key = (path, method)
            previous = seen.get(key)
            if previous is not None and previous is not endpoint:
                conflicts.append((path, method, previous.__name__, endpoint.__name__))
            seen[key] = endpoint
    assert not conflicts, (
        f"conflicting duplicate routes {conflicts} — the later registration "
        "can never be reached"
    )


def test_remote_search_image_is_not_shadowed_by_item_type_route():
    """`/Items/RemoteSearch/{item_type}` sits above `/Items/RemoteSearch/Image`.

    That is only safe because the former is POST-only while the image
    route answers GET/HEAD. If someone widens the former to GET, the
    literal image route becomes unreachable — pin the method split.
    """
    by_path = {path: methods for _i, path, methods, _endpoint in _routes()}
    assert "/Items/RemoteSearch/Image" in by_path
    assert "GET" in by_path["/Items/RemoteSearch/Image"]
    assert "GET" not in by_path["/Items/RemoteSearch/{item_type}"], (
        "widening /Items/RemoteSearch/{item_type} to GET would shadow the "
        "literal /Items/RemoteSearch/Image route registered below it"
    )

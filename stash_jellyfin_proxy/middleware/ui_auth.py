"""HTTP Basic auth for the configuration UI (port 8097).

The UI app has no authentication of its own. Everything it exposes is
sensitive: `/api/config` writes the config file, `/api/config/reveal`
returns STASH_API_KEY and SJS_PASSWORD in the clear, `/api/status` returns
the player credentials, `/api/restart` stops the process, and
`/api/config/download` hands out the whole config. Until now the only
protection was "the port happens not to be reachable from outside".

This middleware closes that when `REQUIRE_AUTH_FOR_CONFIG` is true.

Design notes:

* HTTP Basic, not a token: the browser's own credential prompt is enough,
  so `app.js` needs no change and there is no secret for the front end to
  store. Credentials are re-sent automatically on every request.
* Gated by `REQUIRE_AUTH_FOR_CONFIG` (default false) so enabling it is an
  explicit operator decision — this is a behaviour change for anything
  that scripts the UI.
* Inert when `SJS_PASSWORD` is empty: with no password to check against,
  challenging every request would lock the operator out of the very UI
  they need to set one. It logs a warning instead of failing open
  silently.
* Password-only on purpose. The username is not compared, so an operator
  who types a different user name (or leaves it blank) still gets in as
  long as the password matches.
"""
import base64
import binascii
import logging

from stash_jellyfin_proxy import runtime

logger = logging.getLogger("stash-jellyfin-proxy")

_REALM = 'Basic realm="Stash-Jellyfin-Proxy config"'


class UIConfigAuthMiddleware:
    """ASGI middleware guarding every route of the config UI app."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        if not getattr(runtime, "REQUIRE_AUTH_FOR_CONFIG", False):
            await self.app(scope, receive, send)
            return

        expected = (getattr(runtime, "SJS_PASSWORD", "") or "").strip()
        if not expected:
            logger.warning(
                "REQUIRE_AUTH_FOR_CONFIG is on but SJS_PASSWORD is empty — "
                "the config UI stays unauthenticated. Set SJS_PASSWORD to "
                "enable the gate."
            )
            await self.app(scope, receive, send)
            return

        if self._authorized(scope, expected):
            await self.app(scope, receive, send)
            return

        await self._challenge(send)

    @staticmethod
    def _authorized(scope, expected: str) -> bool:
        for key, value in scope.get("headers", []):
            if key.decode().lower() != "authorization":
                continue
            raw = value.decode(errors="replace")
            if not raw[:6].lower() == "basic ":
                continue
            try:
                decoded = base64.b64decode(raw[6:].strip(), validate=True).decode("utf-8", "replace")
            except (binascii.Error, ValueError):
                return False
            _user, _sep, password = decoded.partition(":")
            return password.strip() == expected
        return False

    @staticmethod
    async def _challenge(send):
        body = b'{"error": "Unauthorized"}'
        await send({
            "type": "http.response.start",
            "status": 401,
            "headers": [
                [b"content-type", b"application/json"],
                [b"content-length", str(len(body)).encode()],
                [b"www-authenticate", _REALM.encode("latin-1")],
            ],
        })
        await send({
            "type": "http.response.body",
            "body": body,
        })

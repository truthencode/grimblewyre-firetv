import asyncio
import contextlib
import json
import re
import ssl
from typing import Any

import aiohttp

from .const import (
    ALLOWED_KEYS,
    API_KEY,
    DEFAULT_TIMEOUT,
    DIAL_PORT,
    DIAL_SCHEME,
    FIRETV_PORT,
    MAX_TEXT_LENGTH,
    USER_AGENT,
)
from .errors import AuthenticationError, DeviceError, TVError, ValidationError


class FireTV:
    """Async client for the Fire TV local remote API."""

    def __init__(self, cfg: dict[str, Any]):
        self._cfg = cfg
        if not cfg.get("ip"):
            raise TVError("No Fire TV IP set.", status=400)

    @property
    def ip(self) -> str:
        return self._cfg.get("ip", "")

    @property
    def token(self) -> str:
        return self._cfg.get("token", "")

    @property
    def port(self) -> int:
        return self._cfg.get("port", FIRETV_PORT)

    @property
    def dial_port(self) -> int:
        return self._cfg.get("dial_port", DIAL_PORT)

    @property
    def ssl_context(self) -> ssl.SSLContext:
        ctx = self._cfg.get("ssl_context")
        if ctx is not None:
            return ctx
        return ssl.create_default_context()

    def _base(self) -> str:
        return f"https://{self.ip}:{self.port}"

    async def _request(
        self,
        method: str,
        url: str,
        body: Any = None,
        auth: bool = True,
        timeout: float = DEFAULT_TIMEOUT,
        content_type: str = "application/json; charset=utf-8",
    ) -> tuple[int, str]:
        headers = {
            "X-Api-Key": API_KEY,
            "User-Agent": USER_AGENT,
            "Content-Type": content_type,
        }
        if auth and self.token:
            headers["X-Client-Token"] = self.token
        data = None
        if method in ("POST", "PUT") and body is not None:
            data = json.dumps(body).encode() if body is not None else b""
        ssl_ctx = self.ssl_context
        timeout_obj = aiohttp.ClientTimeout(total=timeout)
        async with aiohttp.ClientSession() as session:
            async with session.request(
                method,
                url,
                headers=headers,
                data=data,
                ssl=ssl_ctx,
                timeout=timeout_obj,
            ) as resp:
                return resp.status, await resp.text()

    async def _call(self, fn):
        if not self.ip:
            raise TVError("No Fire TV IP set.", status=400)
        try:
            return await fn()
        except aiohttp.ClientError, asyncio.TimeoutError:
            with contextlib.suppress(Exception):
                await self.wake()
                await asyncio.sleep(2)
            try:
                return await fn()
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                raise TVError(
                    f"Could not reach Fire TV at {self.ip}", 502, str(e)
                ) from e

    def _require_ip(self):
        if not self.ip:
            raise TVError("No Fire TV IP set.", status=400)

    @staticmethod
    def _parse(text: str) -> dict[str, Any]:
        try:
            return json.loads(text) if text else {}
        except ValueError, json.JSONDecodeError:
            return {"raw": text}

    async def key(self, key: str, action: str = "tap") -> dict:
        """Send a key press to the Fire TV."""
        if key not in ALLOWED_KEYS:
            raise ValidationError(f"Unknown key '{key}'.", status=400)
        if not self.token:
            raise AuthenticationError(
                "Not paired yet. Pair with the TV first.", status=401
            )
        url = self._base() + "/v1/FireTV?action=" + key
        body = None
        if action == "down":
            body = {"keyActionType": "keyDown"}
        elif action == "up":
            body = {"keyActionType": "keyUp"}
        status, text = await self._call(lambda: self._request("POST", url, body))
        if status in (401, 403):
            raise AuthenticationError(
                "The TV no longer accepts this remote. Pair again.", status=status
            )
        if status not in (200, 500):
            raise DeviceError("TV returned HTTP %s." % status, status=status)
        return {"ok": True, "response": self._parse(text)}

    async def media(self, action: str, direction: str | None = None) -> dict:
        """Send a media control command."""
        from .const import ALLOWED_MEDIA as _AM

        if action not in _AM:
            raise ValidationError(f"Unknown media action '{action}'.", status=400)
        if action == "scan" and direction not in ("forward", "back"):
            raise ValidationError(
                "scan needs direction 'forward' or 'back'.", status=400
            )
        if not self.token:
            raise AuthenticationError(
                "Not paired yet. Pair with the TV first.", status=401
            )
        url = self._base() + "/v1/media?action=" + action
        body = None
        if action == "scan":
            body = {"direction": direction, "keyAction": {"keyActionType": "keyDownUp"}}
        status, text = await self._call(lambda: self._request("POST", url, body))
        if status in (401, 403):
            raise AuthenticationError(
                "The TV no longer accepts this remote. Pair again.", status=status
            )
        if status not in (200, 500):
            raise DeviceError("TV returned HTTP %s." % status, status=status)
        return {"ok": True, "response": self._parse(text)}

    async def launch_app(self, package: str) -> dict:
        """Launch an app by package name."""
        if not re.fullmatch(r"[A-Za-z0-9_.]{3,120}", package or ""):
            raise ValidationError(
                "That does not look like an app package name.", status=400
            )
        if not self.token:
            raise AuthenticationError(
                "Not paired yet. Pair with the TV first.", status=401
            )
        url = self._base() + "/v1/FireTV/app/" + package
        status, text = await self._call(
            lambda: self._request("POST", url, None, timeout=10)
        )
        if status in (401, 403):
            raise AuthenticationError(
                "The TV no longer accepts this remote. Pair again.", status=status
            )
        if status not in (200, 500):
            raise DeviceError("TV returned HTTP %s." % status, status=status)
        return {"ok": True, "response": self._parse(text)}

    async def apps(self) -> dict:
        """List installed apps."""
        if not self.token:
            raise AuthenticationError(
                "Not paired yet. Pair with the TV first.", status=401
            )
        url = self._base() + "/v1/FireTV/appsV2"
        status, text = await self._call(lambda: self._request("GET", url, timeout=10))
        if status in (401, 403):
            raise AuthenticationError(
                "The TV no longer accepts this remote. Pair again.", status=status
            )
        if status not in (200, 500):
            raise DeviceError("TV returned HTTP %s." % status, status=status)
        return {"ok": True, "apps": self._parse(text)}

    async def send_text(self, text: str) -> dict:
        """Send text input to the Fire TV."""
        if not isinstance(text, str) or not text:
            raise ValidationError("No text given.", status=400)
        if not self.token:
            raise AuthenticationError(
                "Not paired yet. Pair with the TV first.", status=401
            )
        url = self._base() + "/v1/FireTV/keyboard"
        status, body = await self._call(
            lambda: self._request("POST", url, {"text": text[:MAX_TEXT_LENGTH]})
        )
        if status in (401, 403):
            raise AuthenticationError(
                "The TV no longer accepts this remote. Pair again.", status=status
            )
        if status not in (200, 500):
            raise DeviceError("TV returned HTTP %s." % status, status=status)
        return {"ok": True, "response": self._parse(body)}

    async def wake(self) -> bool:
        """Wake the Fire TV via DIAL on port 8009."""
        self._require_ip()
        url = f"{DIAL_SCHEME}://{self.ip}:{self.dial_port}/apps/FireTVRemote"
        try:
            status, _ = await self._request(
                "POST",
                url,
                body=None,
                auth=False,
                timeout=5,
                content_type="text/plain; charset=utf-8",
            )
            return status in (200, 201, 204)
        except aiohttp.ClientError, asyncio.TimeoutError:
            return False

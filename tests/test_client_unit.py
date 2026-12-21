"""Unit tests for FireTV error handling, branching, and retry logic.

These tests replace :meth:`FireTV._request` with an async mock so that
validation, authentication, status-code branching, and the wake/retry path in
:meth:`FireTV._call` can be exercised deterministically without a live device.
"""

import asyncio
import ssl

import aiohttp
import pytest

from firetv_client import FireTV
from firetv_client.errors import (
    AuthenticationError,
    DeviceError,
    TVError,
    ValidationError,
)

IP = "192.0.2.1"
TOKEN = "TOKEN123"


def make_tv(**cfg) -> FireTV:
    """Build a FireTV client with a valid IP and token by default."""
    defaults: dict = {"ip": IP, "port": 8080, "token": TOKEN}
    defaults.update(cfg)
    return FireTV(defaults)


# --- Construction and configuration -----------------------------------------


def test_init_requires_ip():
    with pytest.raises(TVError) as exc:
        FireTV({})
    assert exc.value.status == 400


def test_init_empty_ip_rejected():
    with pytest.raises(TVError):
        FireTV({"ip": ""})


def test_config_defaults():
    tv = FireTV({"ip": IP})
    assert tv.token == ""
    assert tv.port == 8080
    assert tv.dial_port == 8009


def test_config_custom_ports():
    tv = FireTV({"ip": IP, "port": 9999, "dial_port": 8888, "token": TOKEN})
    assert tv.port == 9999
    assert tv.dial_port == 8888


def test_ssl_context_fallback():
    tv = FireTV({"ip": IP})
    assert isinstance(tv.ssl_context, ssl.SSLContext)


def test_ssl_context_explicit():
    provided = ssl.create_default_context()
    tv = FireTV({"ip": IP, "ssl_context": provided})
    assert tv.ssl_context is provided


# --- Response parsing --------------------------------------------------------


def test_parse_json():
    assert FireTV._parse('{"a": 1}') == {"a": 1}


def test_parse_empty_string():
    assert FireTV._parse("") == {}


def test_parse_invalid_json():
    assert FireTV._parse("not-json") == {"raw": "not-json"}


# --- key() ---


@pytest.mark.asyncio
async def test_key_unknown():
    with pytest.raises(ValidationError):
        await make_tv().key("bogus")


@pytest.mark.asyncio
async def test_key_requires_token():
    with pytest.raises(AuthenticationError) as exc:
        await make_tv(token="").key("select")
    assert exc.value.status == 401


@pytest.mark.asyncio
async def test_key_tap_body(mocker):
    tv = make_tv()
    req = mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(200, "{}"))
    )
    assert await tv.key("select") == {"ok": True, "response": {}}
    assert req.call_args.args[0] == "POST"
    assert req.call_args.args[2] is None


@pytest.mark.asyncio
async def test_key_down_body(mocker):
    tv = make_tv()
    req = mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(200, "{}"))
    )
    await tv.key("select", "down")
    assert req.call_args.args[2] == {"keyActionType": "keyDown"}


@pytest.mark.asyncio
async def test_key_up_body(mocker):
    tv = make_tv()
    req = mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(200, "{}"))
    )
    await tv.key("select", "up")
    assert req.call_args.args[2] == {"keyActionType": "keyUp"}


@pytest.mark.asyncio
async def test_key_http_error(mocker):
    tv = make_tv()
    mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(404, "nope"))
    )
    with pytest.raises(DeviceError) as exc:
        await tv.key("select")
    assert exc.value.status == 404


@pytest.mark.asyncio
async def test_key_server_error_is_ok(mocker):
    tv = make_tv()
    mocker.patch.object(tv, "_request", new=mocker.AsyncMock(return_value=(500, "{}")))
    assert (await tv.key("select"))["ok"] is True


# --- media() ---


@pytest.mark.asyncio
async def test_media_unknown_action():
    with pytest.raises(ValidationError):
        await make_tv().media("rewind")


@pytest.mark.asyncio
async def test_media_scan_requires_direction():
    with pytest.raises(ValidationError):
        await make_tv().media("scan")


@pytest.mark.asyncio
async def test_media_scan_bad_direction():
    with pytest.raises(ValidationError):
        await make_tv().media("scan", "left")


@pytest.mark.asyncio
async def test_media_requires_token():
    with pytest.raises(AuthenticationError):
        await make_tv(token="").media("play")


@pytest.mark.asyncio
async def test_media_scan_body(mocker):
    tv = make_tv()
    req = mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(200, "{}"))
    )
    await tv.media("scan", "forward")
    assert req.call_args.args[1].endswith("?action=scan")
    assert req.call_args.args[2] == {
        "direction": "forward",
        "keyAction": {"keyActionType": "keyDownUp"},
    }


@pytest.mark.asyncio
async def test_media_play_no_body(mocker):
    tv = make_tv()
    req = mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(200, "{}"))
    )
    await tv.media("play")
    assert req.call_args.args[2] is None


@pytest.mark.asyncio
async def test_media_auth_error(mocker):
    tv = make_tv()
    mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(403, "forbidden"))
    )
    with pytest.raises(AuthenticationError) as exc:
        await tv.media("play")
    assert exc.value.status == 403


@pytest.mark.asyncio
async def test_media_device_error(mocker):
    tv = make_tv()
    mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(404, "nope"))
    )
    with pytest.raises(DeviceError) as exc:
        await tv.media("pause")
    assert exc.value.status == 404


# --- launch_app() ---


@pytest.mark.asyncio
async def test_launch_app_invalid_package():
    tv = make_tv()
    for bad in ("", "ab", "bad package!", "a" * 121):
        with pytest.raises(ValidationError):
            await tv.launch_app(bad)


@pytest.mark.asyncio
async def test_launch_app_requires_token():
    with pytest.raises(AuthenticationError):
        await make_tv(token="").launch_app("com.example.app")


@pytest.mark.asyncio
async def test_launch_app_success(mocker):
    tv = make_tv()
    req = mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(200, "{}"))
    )
    assert await tv.launch_app("com.example.app") == {"ok": True, "response": {}}
    assert req.call_args.args[0] == "POST"
    assert req.call_args.args[1].endswith("/v1/FireTV/app/com.example.app")
    assert req.call_args.kwargs.get("timeout") == 10


@pytest.mark.asyncio
async def test_launch_app_auth_error(mocker):
    tv = make_tv()
    mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(401, "denied"))
    )
    with pytest.raises(AuthenticationError):
        await tv.launch_app("com.example.app")


@pytest.mark.asyncio
async def test_launch_app_device_error(mocker):
    tv = make_tv()
    mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(404, "nope"))
    )
    with pytest.raises(DeviceError) as exc:
        await tv.launch_app("com.example.app")
    assert exc.value.status == 404


# --- apps() ---


@pytest.mark.asyncio
async def test_apps_requires_token():
    with pytest.raises(AuthenticationError):
        await make_tv(token="").apps()


@pytest.mark.asyncio
async def test_apps_success(mocker):
    tv = make_tv()
    req = mocker.patch.object(
        tv,
        "_request",
        new=mocker.AsyncMock(
            return_value=(200, '[{"packageName": "com.example.app"}]')
        ),
    )
    assert await tv.apps() == {
        "ok": True,
        "apps": [{"packageName": "com.example.app"}],
    }
    assert req.call_args.args[0] == "GET"
    assert req.call_args.args[1].endswith("/v1/FireTV/appsV2")
    assert req.call_args.kwargs.get("timeout") == 10


@pytest.mark.asyncio
async def test_apps_auth_error(mocker):
    tv = make_tv()
    mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(403, "denied"))
    )
    with pytest.raises(AuthenticationError):
        await tv.apps()


@pytest.mark.asyncio
async def test_apps_device_error(mocker):
    tv = make_tv()
    mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(404, "nope"))
    )
    with pytest.raises(DeviceError):
        await tv.apps()


# --- send_text() ---


@pytest.mark.asyncio
async def test_send_text_empty():
    with pytest.raises(ValidationError):
        await make_tv().send_text("")


@pytest.mark.asyncio
async def test_send_text_non_string():
    with pytest.raises(ValidationError):
        await make_tv().send_text(123)


@pytest.mark.asyncio
async def test_send_text_requires_token():
    with pytest.raises(AuthenticationError):
        await make_tv(token="").send_text("hello")


@pytest.mark.asyncio
async def test_send_text_truncates(mocker):
    tv = make_tv()
    req = mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(200, "{}"))
    )
    await tv.send_text("x" * 1000)
    assert req.call_args.args[2] == {"text": "x" * 500}


@pytest.mark.asyncio
async def test_send_text_auth_error(mocker):
    tv = make_tv()
    mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(401, "denied"))
    )
    with pytest.raises(AuthenticationError):
        await tv.send_text("hello")


@pytest.mark.asyncio
async def test_send_text_device_error(mocker):
    tv = make_tv()
    mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(404, "nope"))
    )
    with pytest.raises(DeviceError):
        await tv.send_text("hello")


# --- wake() ---


@pytest.mark.asyncio
async def test_wake_requires_ip():
    tv = make_tv()
    tv._cfg["ip"] = ""
    with pytest.raises(TVError):
        await tv.wake()


@pytest.mark.asyncio
async def test_wake_success(mocker):
    tv = make_tv()
    req = mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(return_value=(201, ""))
    )
    assert await tv.wake() is True
    assert req.call_args.args[0] == "POST"
    assert req.call_args.kwargs["auth"] is False
    assert req.call_args.kwargs["content_type"] == "text/plain; charset=utf-8"


@pytest.mark.asyncio
async def test_wake_non_success_status(mocker):
    tv = make_tv()
    mocker.patch.object(tv, "_request", new=mocker.AsyncMock(return_value=(500, "")))
    assert await tv.wake() is False


@pytest.mark.asyncio
async def test_wake_connection_error(mocker):
    tv = make_tv()
    mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(side_effect=aiohttp.ClientError("down"))
    )
    assert await tv.wake() is False


@pytest.mark.asyncio
async def test_wake_timeout(mocker):
    tv = make_tv()
    mocker.patch.object(
        tv, "_request", new=mocker.AsyncMock(side_effect=asyncio.TimeoutError())
    )
    assert await tv.wake() is False


# --- _call() retry ---


@pytest.mark.asyncio
async def test_call_requires_ip(mocker):
    tv = make_tv()
    tv._cfg["ip"] = ""
    with pytest.raises(TVError) as exc:
        await tv._call(mocker.AsyncMock())
    assert exc.value.status == 400


@pytest.mark.asyncio
async def test_call_retries_after_network_error(mocker):
    tv = make_tv()
    mocker.patch("firetv_client.client.asyncio.sleep", new=mocker.AsyncMock())
    mocker.patch.object(tv, "wake", new=mocker.AsyncMock(return_value=True))

    calls = 0

    async def flaky():
        nonlocal calls
        calls += 1
        if calls == 1:
            raise aiohttp.ClientError("transient")
        return (200, "{}")

    assert await tv._call(flaky) == (200, "{}")
    assert calls == 2


@pytest.mark.asyncio
async def test_call_retry_then_fails(mocker):
    tv = make_tv()
    mocker.patch("firetv_client.client.asyncio.sleep", new=mocker.AsyncMock())
    mocker.patch.object(tv, "wake", new=mocker.AsyncMock(return_value=True))

    async def always_fail():
        raise aiohttp.ClientError("still down")

    with pytest.raises(TVError) as exc:
        await tv._call(always_fail)
    assert exc.value.status == 502

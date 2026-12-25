"""Windows settings and website shortcuts. Only allowlisted settings and http/https links open."""
from __future__ import annotations

import os
import urllib.parse
import webbrowser
from typing import Dict

from pydantic import Field

from app.security.permissions import PermissionLevel
from app.tools.base import StrictModel, Tool, ToolContext, ToolResult

SETTINGS_URIS: Dict[str, str] = {
    "": "ms-settings:",
    "home": "ms-settings:",
    "display": "ms-settings:display",
    "night light": "ms-settings:nightlight",
    "sound": "ms-settings:sound",
    "volume": "ms-settings:sound",
    "bluetooth": "ms-settings:bluetooth",
    "wifi": "ms-settings:network-wifi",
    "wi-fi": "ms-settings:network-wifi",
    "wireless": "ms-settings:network-wifi",
    "network": "ms-settings:network",
    "airplane mode": "ms-settings:network-airplanemode",
    "hotspot": "ms-settings:network-mobilehotspot",
    "vpn": "ms-settings:network-vpn",
    "battery": "ms-settings:batterysaver",
    "power": "ms-settings:powersleep",
    "battery saver": "ms-settings:batterysaver",
    "privacy": "ms-settings:privacy",
    "camera": "ms-settings:privacy-webcam",
    "microphone": "ms-settings:privacy-microphone",
    "location": "ms-settings:privacy-location",
    "update": "ms-settings:windowsupdate",
    "windows update": "ms-settings:windowsupdate",
    "default apps": "ms-settings:defaultapps",
    "apps": "ms-settings:appsfeatures",
    "installed apps": "ms-settings:appsfeatures",
    "optional features": "ms-settings:optionalfeatures",
    "notifications": "ms-settings:notifications",
    "storage": "ms-settings:storagesense",
    "mouse": "ms-settings:mousetouchpad",
    "touchpad": "ms-settings:mousetouchpad",
    "keyboard": "ms-settings:typing",
    "typing": "ms-settings:typing",
    "about": "ms-settings:about",
    "system": "ms-settings:about",
    "taskbar": "ms-settings:taskbar",
    "background": "ms-settings:personalization-background",
    "theme": "ms-settings:personalization",
    "colors": "ms-settings:personalization-colors",
    "personalization": "ms-settings:personalization",
    "date and time": "ms-settings:dateandtime",
    "date": "ms-settings:dateandtime",
    "time": "ms-settings:dateandtime",
    "language": "ms-settings:regionlanguage",
    "region": "ms-settings:regionlanguage",
    "accessibility": "ms-settings:easeofaccess",
    "startup": "ms-settings:startupapps",
    "multitasking": "ms-settings:multitasking",
    "gaming": "ms-settings:gaming-gamebar",
    "xbox game bar": "ms-settings:gaming-gamebar",
    "captures": "ms-settings:gaming-gamemode",
}
SETTING_ALIASES = {
    "screen": "display", "monitor": "display", "brightness": "display",
    "speaker": "sound", "speakers": "sound", "audio": "sound", "sound settings": "sound",
    "wi fi": "wifi", "wlan": "wifi", "wireless network": "wifi",
    "energy": "battery", "battery saver settings": "battery",
    "webcam": "camera", "windows privacy": "privacy",
    "windows updates": "update", "default applications": "default apps",
    "applications": "apps", "programs": "apps",
    "time and language": "date and time", "clock": "date and time",
    "ease of access": "accessibility", "pen": "mouse", "ink": "mouse",
    "personalisation": "personalization", "wallpaper": "background",
}


class OpenSettingArgs(StrictModel):
    setting: str = Field(min_length=1, max_length=64)


class OpenWebsiteArgs(StrictModel):
    url: str = Field(min_length=1, max_length=2048)


def _open_uri(uri: str) -> None:
    if os.name == "nt":
        os.startfile(uri)  # type: ignore[attr-defined]
    else:
        webbrowser.open(uri)


def _normalise_setting(raw: str) -> str:
    key = " ".join(raw.lower().replace("_", " ").replace("-", " ").split())
    for suffix in (" settings", " setting", " options"):
        if key.endswith(suffix):
            key = key[: -len(suffix)].strip()
    key = SETTING_ALIASES.get(key, key)
    return key


def open_windows_setting(args: OpenSettingArgs, _ctx: ToolContext) -> ToolResult:
    if os.name != "nt":
        return ToolResult(False, "Windows settings are only available on Windows.")
    key = _normalise_setting(args.setting)
    if key not in SETTINGS_URIS:
        options = ", ".join(sorted(k for k in SETTINGS_URIS if k and k != "home"))
        return ToolResult(False, f"I don't have a Windows setting called '{args.setting}'. I can open: {options}.")
    uri = SETTINGS_URIS[key]
    try:
        _open_uri(uri)
    except OSError as exc:
        return ToolResult(False, f"I couldn't open Windows settings ({exc.__class__.__name__}).")
    label = key or "Windows settings"
    return ToolResult(True, f"Opened {label} settings.", {"setting": key, "uri": uri})


def normalise_web_url(raw: str) -> str:
    text = str(raw or "").strip()
    if not text or len(text) > 2048 or any(ord(ch) < 32 or ch.isspace() for ch in text):
        raise ValueError("That web address is not valid.")
    if "://" not in text:
        # Without a scheme only an optional numeric port may follow a colon; anything else
        # (javascript:, mailto:, file:) is a different kind of link and must not be prefixed.
        head = text.split("/", 1)[0]
        if ":" in head and not head.startswith("["):
            _host, _, port = head.rpartition(":")
            if not port.isdigit():
                raise ValueError("I only open http and https web addresses.")
        text = "https://" + text
    parts = urllib.parse.urlsplit(text)
    if parts.scheme not in ("http", "https"):
        raise ValueError("I only open http and https web addresses.")
    if parts.username or parts.password:
        raise ValueError("Web addresses containing login details are not allowed.")
    if not parts.hostname:
        raise ValueError("That web address has no host name.")
    try:
        port = parts.port
    except ValueError as exc:
        raise ValueError("That web address has an invalid port.") from exc
    if port is not None and not 1 <= port <= 65535:
        raise ValueError("That web address has an invalid port.")
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path or "/", parts.query, ""))


def open_website(args: OpenWebsiteArgs, _ctx: ToolContext) -> ToolResult:
    try:
        url = normalise_web_url(args.url)
    except ValueError as exc:
        return ToolResult(False, str(exc))
    try:
        _open_uri(url)
    except OSError as exc:
        return ToolResult(False, f"I couldn't open the browser ({exc.__class__.__name__}).")
    return ToolResult(True, f"Opened {url} in the browser.", {"url": url})


def build_windows_tools() -> Dict[str, Tool]:
    L = PermissionLevel
    tools = [
        Tool("open_windows_setting", "Open a supported Windows Settings page (display, sound, bluetooth, wifi, battery, privacy, update, default apps and more).", L.LOW, OpenSettingArgs, open_windows_setting),
        Tool("open_website", "Open an http or https web address in the default browser.", L.LOW, OpenWebsiteArgs, open_website),
    ]
    return {t.name: t for t in tools}

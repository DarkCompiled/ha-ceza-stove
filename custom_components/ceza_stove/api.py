"""Blocking client for the Ceza cloud API. Has no Home Assistant imports."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import threading
from typing import TypedDict

import requests

BASE_URL = "https://my-ceza.azurewebsites.net/api/user"
TIMEOUT = 30


class CezaStove(TypedDict):
    """Stove details needed during setup."""

    macaddress: str
    name: str
    online: bool


class CezaError(Exception):
    """The API could not be reached or returned an error."""


class CezaAuthError(CezaError):
    """The credentials were rejected."""


def password_hash(password: str) -> str:
    """Return the password in the form the API expects."""
    return hashlib.md5(password.encode()).hexdigest()


def parse_utc(text: str) -> datetime:
    value = datetime.fromisoformat(str(text))
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


class CezaClient:
    """One account session. Safe to call from several threads."""

    def __init__(self, username: str, password_md5: str, device_id: str) -> None:
        self._username = username
        self._password_md5 = password_md5
        self._device_id = device_id
        self.user_agent = (
            f"My Stove Remote 3.5.2.0 (Android Pie 9.0, One X {device_id})"
        )
        self._session = requests.Session()
        self._session.headers.update(
            {"User-Agent": self.user_agent, "Accept": "application/json"}
        )
        self._expires: datetime | None = None
        self._lock = threading.RLock()

    def _send(self, method: str, path: str, **kwargs) -> requests.Response:
        try:
            return self._session.request(
                method, f"{BASE_URL}/{path}", timeout=TIMEOUT, **kwargs
            )
        except requests.RequestException as err:
            raise CezaError(f"Cannot reach the Ceza API: {err}") from err

    def _store_token(self, response: requests.Response) -> None:
        data = response.json()
        self._session.headers["Authorization"] = f"Bearer {data['token']}"
        self._expires = parse_utc(data["validUntil"])

    def login(self) -> None:
        with self._lock:
            self._session.headers.pop("Authorization", None)
            self._expires = None
            response = self._send(
                "POST",
                "login",
                json={
                    "username": self._username,
                    "passwordMd5": self._password_md5,
                },
            )
            if response.status_code in (400, 401, 403):
                raise CezaAuthError("Invalid username or password")
            if response.status_code != 200:
                raise CezaError(f"Login failed (HTTP {response.status_code})")
            self._store_token(response)

    def _ensure_login(self) -> None:
        now = datetime.now(timezone.utc)
        if self._expires is None or self._expires <= now:
            self.login()
        elif self._expires - now < timedelta(hours=1):
            response = self._send("POST", "login/refresh")
            if response.status_code == 200:
                self._store_token(response)
            else:
                self.login()

    def _request(
        self, method: str, path: str, expected: int = 200, **kwargs
    ) -> requests.Response:
        with self._lock:
            self._ensure_login()
            response = self._send(method, path, **kwargs)
            if response.status_code == 401:
                self.login()
                response = self._send(method, path, **kwargs)
            if response.status_code != expected:
                raise CezaError(f"{method} failed (HTTP {response.status_code})")
            return response

    def get_stoves(self) -> list[CezaStove]:
        """Return the account's stove names, connection states and MAC addresses."""
        response = self._request("GET", "stoves")
        try:
            data = response.json()
        except ValueError as err:
            raise CezaError("Invalid stove list response") from err
        if not isinstance(data, dict) or not isinstance(data.get("stoves"), list):
            raise CezaError("Invalid stove list response")

        stoves: list[CezaStove] = []
        for stove in data["stoves"]:
            if not isinstance(stove, dict):
                raise CezaError("Invalid stove details in response")
            mac = stove.get("macaddress")
            name = stove.get("name")
            online = stove.get("online")
            if (
                not isinstance(mac, str)
                or not mac.strip()
                or not isinstance(name, str)
                or not isinstance(online, bool)
            ):
                raise CezaError("Invalid stove details in response")
            stoves.append({"macaddress": mac, "name": name, "online": online})
        return stoves

    def get_statuses(self, mac: str) -> dict[str, str]:
        data = self._request("GET", f"stoves/{mac}/statuses").json()
        return clean(data.get("statuses") or {})

    def send_command(self, mac: str, code: str, value: str) -> None:
        self._request(
            "POST",
            f"stoves/{mac}/commands",
            expected=202,
            json={"commands": {code: value}},
        )

    def register(self) -> tuple[dict, datetime]:
        """Get temporary MQTT credentials."""
        data = self._request(
            "POST",
            "phone",
            json={"deviceId": self._device_id, "description": self.user_agent},
        ).json()
        return data["mqttConnection"], parse_utc(data["validUntil"])


def clean(statuses: dict) -> dict[str, str]:
    return {code: str(value).strip() for code, value in statuses.items()}

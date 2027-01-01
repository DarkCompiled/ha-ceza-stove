"""Background thread receiving live updates over MQTT."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone
import json
import logging
import ssl
import threading
import time

import paho.mqtt.client as mqtt

from .api import TIMEOUT, CezaAuthError, CezaClient, clean

_LOGGER = logging.getLogger(__name__)
PING_INTERVAL = 1700
RETRY_DELAY = 30


class CezaListener(threading.Thread):
    def __init__(
        self,
        client: CezaClient,
        mac: str,
        verify_ssl: bool,
        on_statuses: Callable[[dict[str, str]], None],
        on_auth_error: Callable[[], None],
    ) -> None:
        super().__init__(name="ceza_stove_mqtt", daemon=True)
        self._api = client
        self._mac = mac.strip().casefold()
        self._verify_ssl = verify_ssl
        self._on_statuses = on_statuses
        self._on_auth_error = on_auth_error
        self._stopping = threading.Event()

    def stop(self) -> None:
        self._stopping.set()

    def run(self) -> None:
        while not self._stopping.is_set():
            try:
                self._listen_once()
            except CezaAuthError:
                self._on_auth_error()
                return
            except Exception as err:  # keep the thread alive
                _LOGGER.warning("Live updates interrupted: %s", err)
            self._stopping.wait(RETRY_DELAY)

    def _listen_once(self) -> None:
        info, valid_until = self._api.register()
        connected = threading.Event()
        lost = threading.Event()

        def ping() -> None:
            client.publish(info["pubTopic"], '{"type":"Ping"}', qos=1)

        def on_connect(client, userdata, flags, reason_code, properties):
            if reason_code.is_failure:
                _LOGGER.warning("MQTT connection refused: %s", reason_code)
                lost.set()
                return
            client.subscribe(info["subTopic"], qos=1)
            connected.set()
            ping()

        def on_disconnect(client, userdata, flags, reason_code, properties):
            lost.set()

        def on_message(client, userdata, msg):
            try:
                stove_status = json.loads(msg.payload)["stoveStatus"]
                mac = stove_status.get("macaddr")
                if not isinstance(mac, str) or not mac.strip():
                    _LOGGER.warning("Ignored stove status without a valid MAC address")
                    return
                if mac.strip().casefold() != self._mac:
                    return
                values = stove_status["values"]
                statuses = clean(values)
            except (ValueError, KeyError, TypeError, AttributeError):
                _LOGGER.debug("Ignored MQTT message")
                return
            self._on_statuses(statuses)

        client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=info["clientId"],
            clean_session=False,
            protocol=mqtt.MQTTv311,
        )
        client.on_connect = on_connect
        client.on_disconnect = on_disconnect
        client.on_message = on_message
        client.username_pw_set(info["username"], info["password"])
        client.will_set(info["pubTopic"], '{"type":"Disconnect"}', qos=1)
        if info["tls"]:
            if self._verify_ssl:
                client.tls_set()
            else:
                client.tls_set(cert_reqs=ssl.CERT_NONE)
                client.tls_insecure_set(True)

        try:
            client.connect(info["host"], info["port"], keepalive=120)
            client.loop_start()
            deadline = time.monotonic() + TIMEOUT
            while not connected.is_set() and not lost.is_set():
                if self._stopping.wait(0.2):
                    return
                if time.monotonic() > deadline:
                    raise TimeoutError("Timed out connecting to MQTT")

            next_ping = time.monotonic() + PING_INTERVAL
            renew_at = max(
                valid_until - timedelta(minutes=5),
                datetime.now(timezone.utc) + timedelta(minutes=5),
            )
            while not lost.is_set() and datetime.now(timezone.utc) < renew_at:
                if self._stopping.wait(1):
                    return
                if time.monotonic() >= next_ping:
                    ping()
                    next_ping = time.monotonic() + PING_INTERVAL
        finally:
            client.disconnect()
            client.loop_stop()

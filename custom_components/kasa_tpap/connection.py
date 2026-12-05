"""Connect to a switch, whichever protocol its firmware speaks."""

from __future__ import annotations

import logging
from dataclasses import replace
from typing import Any

from ._kasa import (
    AuthenticationError,
    Credentials,
    Device,
    DeviceConfig,
    DeviceEncryptionType,
    DeviceError,
    Discover,
    KasaException,
    TimeoutError as KasaTimeoutError,
)
from ._kasa.exceptions import SmartErrorCode
from .const import DEVICE_TIMEOUT, DISCOVERY_TIMEOUT

_LOGGER = logging.getLogger(__name__)


class LoginRefused(Exception):
    """The login must not be retried automatically.

    `reason` is a key in the translation file.
    """

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason


def refusal(err: KasaException, device: Device | None) -> LoginRefused | None:
    """Classify an error; return None if retrying is harmless."""
    if isinstance(err, AuthenticationError):
        encryption = device and device.config.connection_type.encryption_type
        # 1.4.0 with Third-Party Compatibility on advertises AES but rejects it.
        if (
            encryption is DeviceEncryptionType.Aes
            and err.error_code is SmartErrorCode.TRANSPORT_UNKNOWN_CREDENTIALS_ERROR
        ):
            return LoginRefused("third_party_compat", str(err))
        return LoginRefused("invalid_auth", str(err))
    if isinstance(err, DeviceError):
        if err.error_code is SmartErrorCode.DEVICE_BLOCKED:
            return LoginRefused("device_blocked", str(err))
        # Every rejected pake_share counts toward the device's lockout.
        if "TPAP pake_share failed" in str(err):
            return LoginRefused("login_rejected", str(err))
    return None


async def async_connect(
    host: str,
    username: str,
    password: str,
    saved_config: dict[str, Any] | None = None,
) -> Device:
    """Return a connected and updated device.

    Discovery runs on every (re)connect so a firmware upgrade that changes the
    protocol is picked up. The saved config is only used if discovery gets no
    reply.
    """
    credentials = Credentials(username, password)
    device: Device | None = None
    try:
        try:
            device = await Discover.discover_single(
                host,
                credentials=credentials,
                discovery_timeout=DISCOVERY_TIMEOUT,
                timeout=DEVICE_TIMEOUT,
            )
        except KasaTimeoutError:
            if not saved_config:
                raise
            _LOGGER.debug("No discovery reply from %s; using saved settings", host)
            config = replace(
                DeviceConfig.from_dict(saved_config),
                host=host,
                credentials=credentials,
            )
            device = await Device.connect(config=config)
        if device is None:
            raise KasaException(f"No supported device at {host}")
        await device.update()
    except BaseException as err:
        if device is not None:
            await device.disconnect()
        if isinstance(err, KasaException) and (refused := refusal(err, device)):
            raise refused from err
        raise
    return device


def config_to_save(device: Device) -> dict[str, Any]:
    """Serialize connection settings without the account credentials."""
    return device.config.to_dict_control_credentials(
        credentials_hash="", exclude_credentials=True
    )

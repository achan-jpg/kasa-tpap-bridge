"""Constants for the Kasa TPAP bridge."""

from datetime import timedelta

DOMAIN = "kasa_tpap"
CONF_DEVICE_CONFIG = "device_config"
SCAN_INTERVAL = timedelta(seconds=10)
DEVICE_TIMEOUT = 10
DISCOVERY_TIMEOUT = 5

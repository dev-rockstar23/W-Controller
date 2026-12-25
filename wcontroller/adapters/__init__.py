"""Protocol adapters for W-Controller device communication."""

from .base import BaseAdapter, Control, Control as AdapterControl
from .upnp import UPnPAdapter
from .tuya import TuyaAdapter, create_adapter_with_key
from .bluetooth import BLEAdapter, is_ble_address
from .base import get_adapter_class, get_available_adapters, register_adapter

__all__ = [
    "BaseAdapter",
    "Control",
    "AdapterControl",
    "UPnPAdapter",
    "TuyaAdapter",
    "create_adapter_with_key",
    "BLEAdapter",
    "is_ble_address",
    "get_adapter_class",
    "get_available_adapters",
    "register_adapter",
]
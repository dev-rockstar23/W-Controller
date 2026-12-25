"""Abstract base class for protocol adapters."""

from abc import ABC, abstractmethod
from typing import List, Optional
from dataclasses import dataclass


@dataclass
class Control:
    """Represents a controllable action on a device."""
    id: str
    name: str
    description: str = ""
    parameters: dict = None

    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Control":
        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", ""),
            parameters=data.get("parameters", {}),
        )


class BaseAdapter(ABC):
    """Abstract base class for device protocol adapters."""

    protocol_name: str = "base"
    supports_multiple_controls: bool = False

    def __init__(self, device_ip: str, device_mac: Optional[str] = None):
        """Initialize adapter with device connection info."""
        self.device_ip = device_ip
        self.device_mac = device_mac
        self._controls_cache: Optional[List[Control]] = None

    @abstractmethod
    def get_controls(self) -> List[Control]:
        """Get list of available controls for this device.

        Returns:
            List of Control objects that can be executed on this device.
        """
        pass

    @abstractmethod
    def execute(self, control_id: str, **kwargs) -> bool:
        """Execute a control on the device.

        Args:
            control_id: The ID of the control to execute
            **kwargs: Additional parameters for the control

        Returns:
            True if successful, False otherwise
        """
        pass

    def discover_controls(self) -> List[Control]:
        """Discover and cache controls, similar to get_controls but caches result."""
        if self._controls_cache is None:
            self._controls_cache = self.get_controls()
        return self._controls_cache

    def refresh_controls(self) -> List[Control]:
        """Force refresh of controls cache."""
        self._controls_cache = None
        return self.discover_controls()

    def is_available(self) -> bool:
        """Check if the device is reachable via this protocol."""
        try:
            # Basic connectivity check using ping
            import subprocess
            result = subprocess.run(
                ["ping", "-c", "1", "-W", "1", self.device_ip],
                capture_output=True,
                timeout=3
            )
            return result.returncode == 0
        except Exception:
            return False

    def get_device_info(self) -> dict:
        """Get general device information. Override in subclasses."""
        return {
            "protocol": self.protocol_name,
            "ip": self.device_ip,
            "mac": self.device_mac,
            "available": self.is_available(),
        }

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(ip={self.device_ip}, mac={self.device_mac})"


# Adapter registry for automatic selection
_ADAPTER_REGISTRY: dict = {}


def register_adapter(adapter_class):
    """Decorator to register an adapter class."""
    _ADAPTER_REGISTRY[adapter_class.protocol_name] = adapter_class
    return adapter_class


def get_adapter_class(protocol: str) -> Optional[type]:
    """Get adapter class by protocol name."""
    return _ADAPTER_REGISTRY.get(protocol)


def get_available_adapters() -> List[str]:
    """Get list of available protocol names."""
    return list(_ADAPTER_REGISTRY.keys())
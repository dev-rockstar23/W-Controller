"""Data models for W-Controller device discovery."""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any

@dataclass
class DiscoveredDevice:
    """Represents a device discovered on the network."""
    ip: str
    mac: str
    hostname: Optional[str] = None
    protocol: Optional[str] = None
    vendor: Optional[str] = None
    online: bool = True
    controls: list = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "ip": self.ip,
            "mac": self.mac,
            "hostname": self.hostname,
            "protocol": self.protocol,
            "vendor": self.vendor,
            "online": self.online,
            "controls": self.controls,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DiscoveredDevice":
        """Create from dictionary."""
        return cls(
            ip=data.get("ip", ""),
            mac=data.get("mac", ""),
            hostname=data.get("hostname"),
            protocol=data.get("protocol"),
            vendor=data.get("vendor"),
            online=data.get("online", True),
            controls=data.get("controls", []),
        )
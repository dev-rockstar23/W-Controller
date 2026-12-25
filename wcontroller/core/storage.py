"""Device Cache and Persistence module for Rockstar W-Controller."""

import json
import os
from typing import Dict, List, Optional

class DeviceCache:
    """Manages persistent caching of discovered devices."""

    def __init__(self, cache_file: Optional[str] = None):
        """Initialize the cache with a file path."""
        if cache_file:
            self.cache_file = cache_file
        else:
            # Default to ~/.wcontroller/devices.json or current dir
            home_dir = os.path.expanduser("~")
            app_dir = os.path.join(home_dir, ".wcontroller")
            os.makedirs(app_dir, exist_ok=True)
            self.cache_file = os.path.join(app_dir, "devices.json")

        self.devices: Dict[str, dict] = {}
        self._load()

    def _load(self):
        """Load devices from JSON file."""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    # Convert list or dict to dict keyed by MAC
                    if isinstance(data, list):
                        self.devices = {d.get("mac", ""): d for d in data if "mac" in d}
                    elif isinstance(data, dict):
                        self.devices = data
            except Exception as e:
                # Handle corrupted cache gracefully
                print(f"[!] Warning: Failed to load cache: {e}. Starting fresh.")
                self.devices = {}
        else:
            self.devices = {}

    def _save(self):
        """Save devices to JSON file."""
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(os.path.abspath(self.cache_file)), exist_ok=True)
            with open(self.cache_file, "w", encoding="utf-8") as f:
                json.dump(list(self.devices.values()), f, indent=4)
        except Exception as e:
            print(f"[!] Warning: Failed to save cache: {e}")

    def save_device(self, device_data: dict) -> None:
        """Save or update a device in the cache."""
        mac = device_data.get("mac")
        if not mac:
            raise ValueError("Device data must contain a 'mac' field")

        # Merge or replace
        if mac in self.devices:
            self.devices[mac].update(device_data)
        else:
            self.devices[mac] = device_data

        self._save()

    def get_all_devices(self) -> List[dict]:
        """Return all saved devices as a list."""
        return list(self.devices.values())

    def update_device_status(self, mac: str, online: bool) -> bool:
        """Update the online status of a device."""
        if mac in self.devices:
            self.devices[mac]["online"] = online
            self._save()
            return True
        return False

    def get_device_by_mac(self, mac: str) -> Optional[dict]:
        """Get a device by its MAC address."""
        return self.devices.get(mac.lower())

    def update_device_field(self, mac: str, field: str, value) -> bool:
        """Update a specific field of a device."""
        if mac in self.devices:
            self.devices[mac][field] = value
            self._save()
            return True
        return False

    def update_local_key(self, mac: str, local_key: str) -> bool:
        """Update the local_key for Tuya devices."""
        return self.update_device_field(mac, "local_key", local_key)

    def clear(self) -> None:
        """Clear all cached devices."""
        self.devices = {}
        self._save()

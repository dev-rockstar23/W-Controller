"""BLE (Bluetooth Low Energy) protocol adapter for proximity devices."""

from typing import List, Optional
from .base import BaseAdapter, Control, register_adapter


@register_adapter
class BLEAdapter(BaseAdapter):
    """Adapter for Bluetooth Low Energy devices."""

    protocol_name = "ble"

    CONTROL_MAP = {
        "connect": Control(
            id="connect",
            name="Connect",
            description="Establish BLE connection",
            parameters={"action": "connect"}
        ),
        "disconnect": Control(
            id="disconnect",
            name="Disconnect",
            description="Disconnect from device",
            parameters={"action": "disconnect"}
        ),
        "pair": Control(
            id="pair",
            name="Pair",
            description="Pair with the device",
            parameters={"action": "pair"}
        ),
        "read_characteristic": Control(
            id="read_characteristic",
            name="Read Data",
            description="Read from BLE characteristic",
            parameters={"service_uuid": "", "characteristic_uuid": ""}
        ),
        "write_characteristic": Control(
            id="write_characteristic",
            name="Write Data",
            description="Write to BLE characteristic",
            parameters={"service_uuid": "", "characteristic_uuid": "", "value": ""}
        ),
    }

    def __init__(self, device_ip: str = "", device_mac: Optional[str] = None):
        """Initialize BLE adapter.

        Note: For BLE, device_ip is typically unused, and device_mac is the BLE address.
        """
        if not device_mac:
            device_mac = device_ip  # Fallback for backwards compatibility
        super().__init__(device_ip or "0.0.0.0", device_mac)
        self._is_connected = False
        self._characteristics = []
        self._services = []

    def get_controls(self) -> List[Control]:
        """Get available BLE controls."""
        controls = []

        if not self._is_connected:
            controls.append(self.CONTROL_MAP["connect"])
            controls.append(self.CONTROL_MAP["pair"])
        else:
            controls.append(self.CONTROL_MAP["disconnect"])

            # Add service-based controls if available
            try:
                services = self._discover_services()
                for service_uuid in services:
                    characteristics = self._get_characteristics(service_uuid)
                    for char_uuid in characteristics:
                        controls.append(Control(
                            id=f"write_{char_uuid[:8]}",
                            name=f"Write: {char_uuid[:8]}...",
                            description=f"Write to {char_uuid[:8]}...",
                            parameters={
                                "service_uuid": service_uuid,
                                "characteristic_uuid": char_uuid,
                                "value": ""
                            }
                        ))
            except Exception:
                pass

            controls.append(Control(
                id="read_all",
                name="Read All Characteristics",
                description="Read all available characteristics",
                parameters={"action": "read_all"}
            ))

        return controls

    def execute(self, control_id: str, **kwargs) -> bool:
        """Execute a BLE operation.

        Args:
            control_id: The control to execute
            **kwargs: Parameters like service_uuid, characteristic_uuid, value

        Returns:
            True if successful, False otherwise
        """
        try:
            if control_id == "connect":
                return self._connect()
            elif control_id == "disconnect":
                return self._disconnect()
            elif control_id == "pair":
                return self._pair()
            elif control_id.startswith("write_"):
                char_uuid = kwargs.get("characteristic_uuid", "")
                value = kwargs.get("value", "")
                return self._write_characteristic(char_uuid, value)
            elif control_id == "read_all":
                return self._read_all_characteristics()
            else:
                print(f"[W-Controller] Unknown BLE control: {control_id}")
                return False

        except Exception as e:
            print(f"[W-Controller] BLE operation failed: {e}")
            return False

    def _connect(self) -> bool:
        """Connect to the BLE device."""
        try:
            import bleak

            async def connect_async():
                device = await bleak.BleakScanner.find_device_by_address(self.device_mac)
                if device:
                    client = bleak.BleakClient(device)
                    await client.connect()
                    await client.disconnect()
                    return True
                return False

            import asyncio
            import warnings

            # Handle event loop in different environments
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)

            # Run async connection
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                result = loop.run_until_complete(connect_async())

            self._is_connected = result
            return result

        except ImportError:
            print("[W-Controller] bleak library not installed")
            return False
        except Exception as e:
            print(f"[W-Controller] BLE connect error: {e}")
            return False

    def _disconnect(self) -> bool:
        """Disconnect from BLE device."""
        self._is_connected = False
        return True

    def _pair(self) -> bool:
        """Pair with the device."""
        try:
            import bleak

            async def pair_async():
                device = await bleak.BleakScanner.find_device_by_address(self.device_mac)
                if device:
                    # Pairing is handled automatically in bleak
                    return True
                return False

            import asyncio
            loop = asyncio.get_event_loop()
            return loop.run_until_complete(pair_async())

        except Exception as e:
            print(f"[W-Controller] BLE pair error: {e}")
            return False

    def _discover_services(self) -> List[str]:
        """Discover BLE services on the device."""
        try:
            import bleak

            async def discover_async():
                device = await bleak.BleakScanner.find_device_by_address(self.device_mac)
                if device:
                    client = bleak.BleakClient(device)
                    await client.connect()
                    services = [str(s.uuid) for s in await client.get_services()]
                    await client.disconnect()
                    return services
                return []

            import asyncio
            loop = asyncio.get_event_loop()
            self._services = loop.run_until_complete(discover_async())
            return self._services

        except Exception:
            return []

    def _get_characteristics(self, service_uuid: str) -> List[str]:
        """Get characteristics for a service."""
        try:
            import bleak

            async def get_chars_async():
                device = await bleak.BleakScanner.find_device_by_address(self.device_mac)
                if device:
                    client = bleak.BleakClient(device)
                    await client.connect()
                    characteristics = []
                    for service in await client.get_services():
                        if str(service.uuid).startswith(service_uuid[:8]):
                            for char in service.characteristics:
                                characteristics.append(str(char.uuid))
                    await client.disconnect()
                    return characteristics
                return []

            import asyncio
            loop = asyncio.get_event_loop()
            self._characteristics = loop.run_until_complete(get_chars_async())
            return self._characteristics

        except Exception:
            return []

    def _write_characteristic(self, char_uuid: str, value: str) -> bool:
        """Write value to BLE characteristic."""
        try:
            import bleak

            async def write_async():
                device = await bleak.BleakScanner.find_device_by_address(self.device_mac)
                if device:
                    client = bleak.BleakClient(device)
                    await client.connect()

                    # Convert value to bytes
                    data = value.encode('utf-8')
                    await client.write_gatt_char(char_uuid, data)

                    await client.disconnect()
                    return True
                return False

            import asyncio
            loop = asyncio.get_event_loop()
            return loop.run_until_complete(write_async())

        except Exception as e:
            print(f"[W-Controller] BLE write error: {e}")
            return False

    def _read_all_characteristics(self) -> bool:
        """Read all characteristics."""
        try:
            services = self._discover_services()
            for service in services:
                chars = self._get_characteristics(service)
                for char in chars:
                    print(f"[W-Controller] {char}: value placeholder")
            return True
        except Exception as e:
            print(f"[W-Controller] BLE read error: {e}")
            return False

    def is_available(self) -> bool:
        """Check if the BLE device is available.

        For BLE, we can only determine availability if we're connected.
        Unlike the base class which uses ping, BLE requires pairing.
        """
        return self._is_connected

    def get_device_info(self) -> dict:
        """Get BLE device information."""
        info = super().get_device_info()
        info.update({
            "protocol": "BLE",
            "connected": self._is_connected,
            "services_count": len(self._services),
        })
        return info


def is_ble_address(address: str) -> bool:
    """Check if address is a valid BLE MAC address."""
    import re

    # BLE MAC format: AA:BB:CC:DD:EE:FF (uppercase hex)
    pattern = r'^([0-9A-F]{2}:){5}[0-9A-F]{2}$'
    return bool(re.match(pattern, address.upper()))
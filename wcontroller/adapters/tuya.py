"""Tuya LAN protocol adapter for smart plugs, bulbs, and other Tuya devices."""

import hashlib
import struct
from typing import List, Optional
from .base import BaseAdapter, Control, register_adapter
from wcontroller.core.storage import DeviceCache


@register_adapter
class TuyaAdapter(BaseAdapter):
    """Adapter for Tuya LAN devices using local control protocol."""

    protocol_name = "tuya"

    # Tuya local protocol constants
    PROTOCOL_VERSION = 0x00
    GATEWAY_STATE = 0x00
    DEVICES_TYPE = {
        "switch": 0x01,      # Smart switch/plug
        "light": 0x01,       # Smart light
        "socket": 0x03,      # Socket type
        "sensor": 0x0D,      # Sensor
        "camera": 0x15,      # Camera
    }

    # Standard controls for Tuya devices
    CONTROL_MAP = {
        "on": Control(
            id="on",
            name="Turn On",
            description="Turn the device on",
            parameters={"data": {"dps": {"1": True}}}
        ),
        "off": Control(
            id="off",
            name="Turn Off",
            description="Turn the device off",
            parameters={"data": {"dps": {"1": False}}}
        ),
        "toggle": Control(
            id="toggle",
            name="Toggle",
            description="Toggle device state",
            parameters={"action": "toggle"}
        ),
        "brightness": Control(
            id="brightness",
            name="Set Brightness",
            description="Set brightness level (0-100)",
            parameters={"data": {"dps": {"2": "brightness"}}}
        ),
        "color": Control(
            id="color",
            name="Set Color",
            description="Set color (RGB hex)",
            parameters={"data": {"dps": {"3": "color"}}}
        ),
    }

    def __init__(self, device_ip: str, device_mac: Optional[str] = None):
        super().__init__(device_ip, device_mac)
        self._local_key: Optional[str] = None
        self._device_type = "switch"
        self._dps_map = {}
        self._supports_dps_data: dict = {}

    def set_local_key(self, local_key: str) -> None:
        """Set the Tuya local key for authentication.

        Note: This must be obtained through the app or discovery process.
        """
        self._local_key = local_key

    def set_device_type(self, device_type: str) -> None:
        """Set the device type for appropriate controls."""
        if device_type in self.DEVICES_TYPE:
            self._device_type = device_type

    def get_controls(self) -> List[Control]:
        """Get available controls based on device type."""
        controls = []

        # Base controls for all Tuya devices
        controls.append(self.CONTROL_MAP["on"])
        controls.append(self.CONTROL_MAP["off"])
        controls.append(self.CONTROL_MAP["toggle"])

        # Add type-specific controls
        if self._device_type in ["light", "bulb"]:
            controls.append(self.CONTROL_MAP["brightness"])
            controls.append(self.CONTROL_MAP["color"])

        return controls

    def execute(self, control_id: str, **kwargs) -> bool:
        """Execute a Tuya device command.

        Args:
            control_id: The control to execute
            **kwargs: Parameters like dps_data, brightness, color, etc.

        Returns:
            True if successful, False otherwise
        """
        if control_id not in self.CONTROL_MAP:
            print(f"[W-Controller] Unknown Tuya control: {control_id}")
            return False

        try:
            # Get the control definition
            control = self.CONTROL_MAP[control_id]

            # Build the data payload
            if "dps_data" in kwargs:
                dps_data = kwargs["dps_data"]
            elif control.parameters.get("data"):
                dps_data = control.parameters["data"]["dps"]
            elif "data" in kwargs:
                dps_data = kwargs["data"]
            else:
                dps_data = {"1": True}  # Default on/off dps

            # Handle action-based controls
            if control_id == "toggle":
                # For toggle, we need to first read the current state
                current_state = self._get_device_status()
                if current_state:
                    dps_data = {"1": not current_state}
                else:
                    # Default to on if we can't read state
                    dps_data = {"1": True}

            # Handle brightness/color settings
            if "brightness" in kwargs:
                brightness = int(kwargs["brightness"])
                dps_data = {"2": str(brightness)}
            elif "color" in kwargs:
                color = kwargs["color"]
                if isinstance(color, str) and color.startswith('#'):
                    # Convert hex to RGB
                    r = int(color[1:3], 16)
                    g = int(color[3:5], 16)
                    b = int(color[5:7], 16)
                    dps_data = {"3": f"{r},{g},{b}"}
                else:
                    dps_data = {"3": color}

            # Send the command
            return self._send_tuya_command(dps_data)

        except Exception as e:
            print(f"[W-Controller] Failed to execute Tuya command {control_id}: {e}")
            return False

    def _send_tuya_command(self, dps_data: dict) -> bool:
        """Send a command to the Tuya device using local protocol.

        Tuya uses a UDP-based protocol for local device control.
        """
        try:
            import socket

            # Convert dps_data to Tuya data format
            payload = self._build_payload(dps_data)

            # Create UDP socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(3)

            # Tuya control port is typically 6666
            try:
                # Send command to device
                sock.sendto(payload, (self.device_ip, 6666))

                # Try to receive response
                try:
                    response, addr = sock.recvfrom(1024)
                    return self._parse_response(response)
                except socket.timeout:
                    # Command sent but no response (many Tuya devices don't respond)
                    return True

            finally:
                sock.close()

        except Exception as e:
            print(f"[W-Controller] Tuya command error: {e}")
            return False

    def _build_payload(self, dps_data: dict) -> bytes:
        """Build a Tuya payload from dps_data."""
        # Tuya DPS (Data Point System) format
        # DPS data is encoded in a specific format

        # Start with command header
        version = self.PROTOCOL_VERSION
        cmd = 0x0A  # Set DPS command
        seq = 0

        # Build DPS payload
        dps_str = str(dps_data).replace("'", '"')

        # Calculate CRC (simplified - Tuya uses XOR)
        payload_str = f'{{"dps":{dps_str}}}'
        crc = self._calculate_crc(payload_str.encode())

        # Build complete packet
        # Tuya protocol header: 6 bytes
        # - Protocol version (1 byte)
        # - Command (2 bytes)
        # - Length (4 bytes, include header + payload)
        # - Sequence ID (2 bytes)
        # - CRC (4 bytes)

        header = struct.pack(
            'BBHBB',
            0x55,           # Start sign
            0xaa,           # Start sign
            len(payload_str) + 8,  # Length
            cmd,
            0x00,           # Sequence
        )

        return header + payload_str.encode() + struct.pack('I', crc)

    def _calculate_crc(self, data: bytes) -> int:
        """Calculate Tuya CRC (simple checksum)."""
        crc = 0
        for byte in data:
            crc ^= byte
        return crc & 0xFFFFFFFF

    def _parse_response(self, data: bytes) -> bool:
        """Parse Tuya device response."""
        # Basic response validation
        if len(data) < 16:
            return False

        # Check start signs
        if data[0:2] != b'\x55\xaa':
            return False

        # Response indicates success
        cmd = data[2]
        return cmd == 0x00 or cmd == 0x0A  # Success codes

    def _get_device_status(self) -> Optional[bool]:
        """Get current device status (on/off)."""
        try:
            import socket

            # Send status request command (0x03)
            cmd = 0x03
            header = struct.pack('BBHBB', 0x55, 0xaa, 8, cmd, 0x00)

            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(2)

            try:
                sock.sendto(header, (self.device_ip, 6666))
                response, _ = sock.recvfrom(1024)
                return self._parse_status_response(response)
            except socket.timeout:
                return None
            finally:
                sock.close()

        except Exception:
            return None

    def _parse_status_response(self, data: bytes) -> Optional[bool]:
        """Parse status response to extract power state."""
        try:
            # Look for "1":true or "1":false in response
            data_str = data.decode('utf-8', errors='ignore')
            import re

            match = re.search(r'"1":\s*(true|false)', data_str)
            if match:
                return match.group(1).lower() == 'true'
        except Exception:
            pass
        return None

    def scan_for_local_key(self) -> Optional[str]:
        """Attempt to discover local_key (requires tinytuya or manual input).

        Note: This is a placeholder. Real local_key discovery requires
        either the Tuya IoT Platform API or manual extraction from the app.
        """
        if self._local_key:
            return self._local_key

        # Try to get local_key from cache or prompt user
        try:
            cache = DeviceCache()
            device = cache.get_device_by_mac(self.device_mac) if self.device_mac else None
            if device:
                return device.get("local_key")
        except Exception:
            pass

        return None

    def get_device_info(self) -> dict:
        """Get Tuya device information."""
        info = super().get_device_info()
        info.update({
            "protocol": "Tuya LAN",
            "device_type": self._device_type,
            "local_key_available": self._local_key is not None,
        })
        return info


def create_adapter_with_key(device_ip: str, local_key: str,
                           device_mac: Optional[str] = None) -> TuyaAdapter:
    """Factory function to create a configured TuyaAdapter."""
    adapter = TuyaAdapter(device_ip, device_mac)
    adapter.set_local_key(local_key)
    return adapter
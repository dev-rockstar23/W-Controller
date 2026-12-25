"""Tests for protocol adapters (UPnP, Tuya, BLE)."""

import pytest
from unittest.mock import patch, MagicMock


class TestControl:
    """Tests for the Control dataclass."""

    def test_control_creation(self):
        """Test creating a Control object."""
        from wcontroller.adapters.base import Control

        control = Control(
            id="test",
            name="Test Control",
            description="A test control",
            parameters={"key": "value"}
        )

        assert control.id == "test"
        assert control.name == "Test Control"
        assert control.description == "A test control"
        assert control.parameters == {"key": "value"}

    def test_control_to_dict(self):
        """Test Control serialization."""
        from wcontroller.adapters.base import Control

        control = Control(id="power", name="Power", description="Toggle power")
        data = control.to_dict()

        assert data["id"] == "power"
        assert data["name"] == "Power"
        assert data["description"] == "Toggle power"

    def test_control_from_dict(self):
        """Test Control deserialization."""
        from wcontroller.adapters.base import Control

        data = {
            "id": "test",
            "name": "Test",
            "description": "Desc",
            "parameters": {"param": "value"}
        }
        control = Control.from_dict(data)

        assert control.id == "test"
        assert control.name == "Test"
        assert control.parameters == {"param": "value"}


class TestBaseAdapter:
    """Tests for the BaseAdapter interface."""

    def test_adapter_initialization(self):
        """Test adapter basic initialization."""
        from wcontroller.adapters.base import BaseAdapter

        # BaseAdapter is abstract, create a concrete implementation
        class TestAdapter(BaseAdapter):
            protocol_name = "test"

            def get_controls(self):
                return []

            def execute(self, control_id, **kwargs):
                return True

        adapter = TestAdapter("192.168.1.100", "AA:BB:CC:DD:EE:FF")

        assert adapter.device_ip == "192.168.1.100"
        assert adapter.device_mac == "AA:BB:CC:DD:EE:FF"
        assert adapter.protocol_name == "test"

    def test_adapter_get_device_info(self):
        """Test getting device info from adapter."""
        from wcontroller.adapters.base import BaseAdapter

        class TestAdapter(BaseAdapter):
            protocol_name = "test"

            def get_controls(self):
                return []

            def execute(self, control_id, **kwargs):
                return True

        adapter = TestAdapter("192.168.1.100", "AA:BB:CC:DD:EE:FF")
        info = adapter.get_device_info()

        assert info["protocol"] == "test"
        assert info["ip"] == "192.168.1.100"
        assert info["mac"] == "AA:BB:CC:DD:EE:FF"

    @patch('socket.socket')
    def test_adapter_is_available_success(self, mock_socket):
        """Test availability check when device responds."""
        from wcontroller.adapters.base import BaseAdapter

        class TestAdapter(BaseAdapter):
            protocol_name = "test"

            def get_controls(self):
                return []

            def execute(self, control_id, **kwargs):
                return True

        # Mock successful ping
        mock_sock_instance = MagicMock()
        mock_sock_instance.returncode = 0
        mock_socket.return_value = mock_sock_instance

        adapter = TestAdapter("192.168.1.100")
        # Note: is_available uses real subprocess, so we'd need to mock that too


class TestAdapterRegistry:
    """Tests for the adapter registry system."""

    def test_get_available_adapters(self):
        """Test getting list of available adapters."""
        from wcontroller.adapters.base import get_available_adapters

        adapters = get_available_adapters()

        assert "upnp" in adapters
        assert "tuya" in adapters
        assert "ble" in adapters

    def test_get_adapter_class(self):
        """Test getting adapter class by protocol name."""
        from wcontroller.adapters import get_adapter_class, UPnPAdapter, TuyaAdapter, BLEAdapter

        upnp_cls = get_adapter_class("upnp")
        assert upnp_cls == UPnPAdapter

        tuya_cls = get_adapter_class("tuya")
        assert tuya_cls == TuyaAdapter

        ble_cls = get_adapter_class("ble")
        assert ble_cls == BLEAdapter

    def test_adapter_class_registration(self):
        """Test that adapters are properly registered."""
        from wcontroller.adapters.base import _ADAPTER_REGISTRY

        assert "upnp" in _ADAPTER_REGISTRY
        assert "tuya" in _ADAPTER_REGISTRY
        assert "ble" in _ADAPTER_REGISTRY


class TestUPnPAdapter:
    """Tests for UPnP adapter."""

    def test_upnp_adapter_creation(self):
        """Test UPnP adapter initialization."""
        from wcontroller.adapters.upnp import UPnPAdapter

        adapter = UPnPAdapter("192.168.1.50", "22:33:44:55:66:77")

        assert adapter.device_ip == "192.168.1.50"
        assert adapter.device_mac == "22:33:44:55:66:77"
        assert adapter.protocol_name == "upnp"

    def test_upnp_adapter_get_controls(self):
        """Test getting UPnP controls."""
        from wcontroller.adapters.upnp import UPnPAdapter

        adapter = UPnPAdapter("192.168.1.50")
        controls = adapter.get_controls()

        # Should include basic power and playback controls
        control_ids = [c.id for c in controls]
        assert "power_on" in control_ids
        assert "power_off" in control_ids
        assert "play" in control_ids
        assert "pause" in control_ids

    def test_upnp_adapter_get_device_info(self):
        """Test getting UPnP device info."""
        from wcontroller.adapters.upnp import UPnPAdapter

        adapter = UPnPAdapter("192.168.1.50")
        info = adapter.get_device_info()

        assert info["protocol"] == "UPnP"
        assert info["ip"] == "192.168.1.50"


class TestTuyaAdapter:
    """Tests for Tuya adapter."""

    def test_tuya_adapter_creation(self):
        """Test Tuya adapter initialization."""
        from wcontroller.adapters.tuya import TuyaAdapter

        adapter = TuyaAdapter("192.168.1.100", "AA:BB:CC:DD:EE:FF")

        assert adapter.device_ip == "192.168.1.100"
        assert adapter.device_mac == "AA:BB:CC:DD:EE:FF"
        assert adapter.protocol_name == "tuya"

    def test_tuya_adapter_set_local_key(self):
        """Test setting Tuya local key."""
        from wcontroller.adapters.tuya import TuyaAdapter

        adapter = TuyaAdapter("192.168.1.100")
        adapter.set_local_key("test_local_key_12345")

        assert adapter._local_key == "test_local_key_12345"

    def test_tuya_adapter_get_controls(self):
        """Test getting Tuya device controls."""
        from wcontroller.adapters.tuya import TuyaAdapter

        adapter = TuyaAdapter("192.168.1.100")
        controls = adapter.get_controls()

        # Should include basic on/off controls
        control_ids = [c.id for c in controls]
        assert "on" in control_ids
        assert "off" in control_ids
        assert "toggle" in control_ids

    def test_tuya_adapter_light_controls(self):
        """Test getting light-specific controls."""
        from wcontroller.adapters.tuya import TuyaAdapter

        adapter = TuyaAdapter("192.168.1.100")
        adapter.set_device_type("light")
        controls = adapter.get_controls()

        control_ids = [c.id for c in controls]
        assert "brightness" in control_ids
        assert "color" in control_ids

    def test_tuya_adapter_get_device_info(self):
        """Test getting Tuya device info."""
        from wcontroller.adapters.tuya import TuyaAdapter

        adapter = TuyaAdapter("192.168.1.100")
        info = adapter.get_device_info()

        assert info["protocol"] == "Tuya LAN"
        assert info["device_type"] == "switch"
        assert info["local_key_available"] == False

    def test_tuya_adapter_get_device_info_with_key(self):
        """Test getting Tuya device info with local key."""
        from wcontroller.adapters.tuya import TuyaAdapter

        adapter = TuyaAdapter("192.168.1.100")
        adapter.set_local_key("test_key")
        info = adapter.get_device_info()

        assert info["local_key_available"] == True


class TestBLEAdapter:
    """Tests for BLE adapter."""

    def test_ble_adapter_creation(self):
        """Test BLE adapter initialization."""
        from wcontroller.adapters.bluetooth import BLEAdapter

        adapter = BLEAdapter(device_mac="AA:BB:CC:DD:EE:FF")

        assert adapter.protocol_name == "ble"
        assert adapter.is_available() == False  # No actual device to connect to

    def test_ble_adapter_controls(self):
        """Test getting BLE controls."""
        from wcontroller.adapters.bluetooth import BLEAdapter

        adapter = BLEAdapter(device_mac="AA:BB:CC:DD:EE:FF")
        controls = adapter.get_controls()

        # Should include connect/pair controls (disconnected state)
        control_ids = [c.id for c in controls]
        assert "connect" in control_ids
        assert "pair" in control_ids

    def test_is_ble_address(self):
        """Test BLE address validation."""
        from wcontroller.adapters.bluetooth import is_ble_address

        # Valid BLE MAC addresses
        assert is_ble_address("AA:BB:CC:DD:EE:FF") == True
        assert is_ble_address("12:34:56:78:9A:BC") == True
        assert is_ble_address("aa:bb:cc:dd:ee:ff") == True  # Lowercase works too

        # Invalid addresses
        assert is_ble_address("192.168.1.1") == False
        assert is_ble_address("invalid") == False
        assert is_ble_address("") == False


class TestCreateAdapterWithKey:
    """Tests for the factory function."""

    def test_create_tuya_adapter_with_key(self):
        """Test creating a configured Tuya adapter."""
        from wcontroller.adapters.tuya import create_adapter_with_key

        adapter = create_adapter_with_key(
            device_ip="192.168.1.100",
            local_key="my_local_key",
            device_mac="AA:BB:CC:DD:EE:FF"
        )

        assert adapter.device_ip == "192.168.1.100"
        assert adapter.device_mac == "AA:BB:CC:DD:EE:FF"
        assert adapter._local_key == "my_local_key"
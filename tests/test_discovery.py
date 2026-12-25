import unittest
from unittest.mock import patch, MagicMock
from wcontroller.core.models import DiscoveredDevice
from wcontroller.core.discovery import DiscoveryEngine

class TestDiscoveredDevice(unittest.TestCase):
    def test_create_device(self):
        device = DiscoveredDevice(
            ip="192.168.1.100",
            mac="00:11:22:33:44:55",
            hostname="Smart-TV",
            protocol="upnp"
        )
        self.assertEqual(device.ip, "192.168.1.100")
        self.assertEqual(device.mac, "00:11:22:33:44:55")
        self.assertEqual(device.hostname, "Smart-TV")

    def test_to_dict(self):
        device = DiscoveredDevice(ip="192.168.1.100", mac="00:11:22:33:44:55", hostname="Test")
        data = device.to_dict()
        self.assertEqual(data["ip"], "192.168.1.100")
        self.assertEqual(data["mac"], "00:11:22:33:44:55")

class TestDiscoveryEngine(unittest.TestCase):
    def setUp(self):
        self.engine = DiscoveryEngine()

    @patch('wcontroller.core.discovery.DiscoveryEngine._arp_scan')
    @patch('wcontroller.core.discovery.DiscoveryEngine._simple_ping_scan')
    def test_scan_lan_returns_devices(self, mock_simple_ping, mock_arp_scan):
        # Mock the simple_ping_scan to return test devices
        mock_simple_ping.return_value = [
            DiscoveredDevice(
                ip="192.168.1.100",
                mac="00:11:22:33:44:55",
                hostname="Smart-TV",
                protocol="upnp"
            ),
            DiscoveredDevice(
                ip="192.168.1.101",
                mac="AA:BB:CC:DD:EE:FF",
                hostname="Smart-Phone",
                protocol="upnp"
            ),
        ]

        devices = self.engine.scan_lan()
        self.assertGreater(len(devices), 0)
        self.assertEqual(len(devices), 2)

if __name__ == "__main__":
    unittest.main()
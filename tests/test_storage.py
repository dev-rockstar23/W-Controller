import unittest
import os
import json
import tempfile
from wcontroller.core.storage import DeviceCache

class TestDeviceCache(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.cache_file = os.path.join(self.temp_dir.name, "devices.json")
        self.cache = DeviceCache(cache_file=self.cache_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_and_get_all(self):
        dev = {
            "mac": "00:11:22:33:44:55",
            "ip": "192.168.1.100",
            "name": "Smart TV",
            "protocol": "upnp",
            "online": True
        }
        self.cache.save_device(dev)
        devices = self.cache.get_all_devices()
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0]["name"], "Smart TV")
        self.assertEqual(devices[0]["mac"], "00:11:22:33:44:55")

    def test_update_status(self):
        dev = {
            "mac": "AA:BB:CC:DD:EE:FF",
            "ip": "192.168.1.105",
            "name": "Smart Plug",
            "protocol": "tuya",
            "online": True
        }
        self.cache.save_device(dev)
        self.cache.update_device_status("AA:BB:CC:DD:EE:FF", False)
        devices = self.cache.get_all_devices()
        self.assertEqual(len(devices), 1)
        self.assertFalse(devices[0]["online"])

    def test_deduplication(self):
        dev1 = {"mac": "00:11:22:33:44:55", "ip": "192.168.1.100", "name": "TV"}
        dev2 = {"mac": "00:11:22:33:44:55", "ip": "192.168.1.101", "name": "Living Room TV"}
        self.cache.save_device(dev1)
        self.cache.save_device(dev2)
        devices = self.cache.get_all_devices()
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0]["name"], "Living Room TV")
        self.assertEqual(devices[0]["ip"], "192.168.1.101")

if __name__ == "__main__":
    unittest.main()

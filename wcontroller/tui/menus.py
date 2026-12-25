"""Interactive TUI menus for W-Controller device control."""

import sys
import time
from typing import List, Optional

from ..core.discovery import DiscoveryEngine
from ..core.storage import DeviceCache
from ..adapters import (
    get_adapter_class,
    get_available_adapters,
    UPnPAdapter,
    TuyaAdapter,
    BLEAdapter,
)


# ANSI color codes
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"


def color(text: str, color_code: str) -> str:
    """Wrap text in ANSI color."""
    return f"{color_code}{text}{Colors.RESET}"


def _simple_menu(options: List[str], title: str = "") -> int:
    """Display a simple numbered menu and get user selection.

    Returns:
        Index of selected option, or -1 if user quits.
    """
    if title:
        print(f"\n{color(title, Colors.CYAN)}")
        print("-" * 50)

    for i, option in enumerate(options, 1):
        print(f"  {color(f'{i}.', Colors.YELLOW)} {option}")

    print(f"  {color('0.', Colors.YELLOW)} Quit")

    while True:
        try:
            choice = input(f"\n{color('Select > ', Colors.GREEN)}").strip()
            if choice.lower() in ('q', 'quit', 'exit'):
                return -1
            num = int(choice)
            if 1 <= num <= len(options):
                return num - 1
            elif num == 0:
                return -1
            else:
                print(f"{color('[!] Invalid selection', Colors.RED)}")
        except (ValueError, KeyboardInterrupt):
            print(f"{color('[!] Please enter a number', Colors.RED)}")

    return -1


def _print_device_header(device: dict) -> None:
    """Print a formatted device header."""
    print(f"\n{color('═' * 50, Colors.CYAN)}")
    print(f"{color('Device:', Colors.BOLD)} {device.get('name', 'Unknown')}")
    print(f"{color('IP:', Colors.BOLD)} {device.get('ip', 'N/A')}")
    print(f"{color('MAC:', Colors.BOLD)} {device.get('mac', 'N/A')}")
    print(f"{color('Protocol:', Colors.BOLD)} {device.get('protocol', 'unknown')}")
    status = "Online" if device.get('online', True) else "Offline"
    status_color = Colors.GREEN if device.get('online', True) else Colors.RED
    print(f"{color('Status:', Colors.BOLD)} {color(status, status_color)}")
    print(f"{color('═' * 50, Colors.CYAN)}")


class MainMenu:
    """Main menu for W-Controller."""

    def __init__(self):
        self.cache = DeviceCache()
        self.discovery = DiscoveryEngine(cache=self.cache)

    def show(self) -> None:
        """Show the main menu loop."""
        while True:
            print(f"\n{color('Rockstar W-Controller', Colors.BOLD)}")
            print(f"{color('W-Controller', Colors.DIM)}")
            print("=" * 50)

            options = [
                "Scan for devices",
                "Show saved devices",
                "Manage Tuya local keys",
                "About",
            ]

            choice = _simple_menu(options, "Main Menu")

            if choice == -1:
                print(f"\n{color('Goodbye!', Colors.GREEN)}")
                break
            elif choice == 0:
                self._scan()
            elif choice == 1:
                self._show_saved()
            elif choice == 2:
                self._manage_keys()
            elif choice == 3:
                self._about()

    def _scan(self) -> None:
        """Scan for devices on the network."""
        print(f"\n{color('Scanning for devices...', Colors.CYAN)}")
        print(f"{color('This may take a few seconds...', Colors.DIM)}")

        try:
            devices = self.discovery.scan_lan()

            if not devices:
                print(f"\n{color('[!] No devices found.', Colors.YELLOW)}")
                return

            print(f"\n{color(f'Found {len(devices)} devices:', Colors.GREEN)}")

            device_options = [
                f"{d.hostname or 'Unknown'} ({d.ip}) [{d.protocol or 'unknown'}]"
                for d in devices
            ]

            choice = _simple_menu(device_options, "Select a device")
            if choice == -1:
                return

            device = devices[choice]
            self._show_device_control(device.to_dict())

        except Exception as e:
            print(f"\n{color(f'[!] Scan failed: {e}', Colors.RED)}")

    def _show_saved(self) -> None:
        """Show saved devices from cache."""
        devices = self.cache.get_all_devices()

        if not devices:
            print(f"\n{color('[!] No saved devices yet.', Colors.YELLOW)}")
            print("Run a scan first to discover devices.")
            return

        print(f"\n{color(f'{len(devices)} saved device(s):', Colors.GREEN)}")

        device_options = []
        for d in devices:
            name = d.get('name', 'Unknown')
            ip = d.get('ip', 'N/A')
            protocol = d.get('protocol', 'unknown')
            status = "✓" if d.get('online', True) else "✗"
            device_options.append(f"{status} {name} ({ip}) [{protocol}]")

        choice = _simple_menu(device_options, "Select a device")
        if choice == -1:
            return

        device = devices[choice]
        self._show_device_control(device)

    def _manage_keys(self) -> None:
        """Manage Tuya local keys."""
        print(f"\n{color('Tuya Local Key Management', Colors.CYAN)}")
        print("-" * 50)
        print("Tuya devices require a 'local key' for LAN control.")
        print("This key is found in the Tuya IoT Platform or extracted")
        print("from the Tuya app configuration.")
        print()

        options = [
            "Add/Update local key",
            "View saved keys",
        ]

        choice = _simple_menu(options, "Key Management")
        if choice == -1:
            return

        if choice == 0:
            self._add_local_key()
        elif choice == 1:
            self._view_keys()

    def _add_local_key(self) -> None:
        """Add or update a Tuya local key."""
        print(f"\n{color('Enter device MAC address:', Colors.GREEN)}")
        mac = input("> ").strip().upper()

        if not mac:
            print(f"{color('[!] No MAC provided.', Colors.RED)}")
            return

        print(f"{color('Enter local key:', Colors.GREEN)}")
        local_key = input("> ").strip()

        if not local_key:
            print(f"{color('[!] No local key provided.', Colors.RED)}")
            return

        # Save to cache
        try:
            # Check if device exists
            device = self.cache.get_device_by_mac(mac)
            if device:
                self.cache.update_local_key(mac, local_key)
                print(f"\n{color(f'[✓] Local key updated for {mac}', Colors.GREEN)}")
            else:
                # Add new device entry
                self.cache.save_device({
                    "mac": mac,
                    "name": f"Tuya Device ({mac[:8]}...)",
                    "ip": "",
                    "protocol": "tuya",
                    "online": False,
                    "local_key": local_key,
                })
                print(f"\n{color(f'[✓] Local key saved for new device {mac}', Colors.GREEN)}")
        except Exception as e:
            print(f"\n{color(f'[!] Failed to save key: {e}', Colors.RED)}")

    def _view_keys(self) -> None:
        """View saved Tuya local keys."""
        devices = self.cache.get_all_devices()

        tuya_devices = [d for d in devices if d.get('protocol') == 'tuya']

        if not tuya_devices:
            print(f"\n{color('[!] No Tuya devices saved.', Colors.YELLOW)}")
            return

        print(f"\n{color('Saved Tuya devices:', Colors.GREEN)}")
        for d in tuya_devices:
            mac = d.get('mac', 'N/A')
            key = d.get('local_key', 'NOT SET')
            print(f"  {mac}: {key}")

    def _about(self) -> None:
        """Show about information."""
        print(f"\n{color('Rockstar W-Controller', Colors.BOLD)}")
        print(f"{color('Version 0.1.0', Colors.DIM)}")
        print()
        print("A wireless device controller for Kali Linux and Termux.")
        print("Discovers and controls smart devices via WiFi/BLE.")
        print("No IR integration - all wireless protocols.")
        print()
        print("Supported protocols:")
        print("  • UPnP/DLNA - Media devices, smart TVs, renderers")
        print("  • Tuya LAN  - Smart plugs, bulbs, switches")
        print("  • BLE       - Bluetooth Low Energy devices")
        print()
        print(f"{color('Made with ❤ for smart home enthusiasts', Colors.DIM)}")

    def _show_device_control(self, device: dict) -> None:
        """Show device control menu for a specific device."""
        _print_device_header(device)

        # Determine adapter based on protocol
        protocol = device.get('protocol', 'unknown')
        ip = device.get('ip', '')
        mac = device.get('mac', '')

        # Create adapter
        adapter = None

        if protocol == 'upnp':
            adapter = UPnPAdapter(ip, mac)
        elif protocol == 'tuya':
            adapter = TuyaAdapter(ip, mac)
            # Try to load local key from cache
            local_key = device.get('local_key')
            if local_key:
                adapter.set_local_key(local_key)
        elif protocol == 'ble':
            adapter = BLEAdapter(device_mac=mac or ip)

        if adapter is None:
            # Try to find adapter by protocol
            try:
                adapter_cls = get_adapter_class(protocol)
                if adapter_cls:
                    adapter = adapter_cls(ip, mac)
            except Exception:
                pass

        if adapter is None:
            print(f"\n{color(f'[!] No adapter available for protocol: {protocol}', Colors.RED)}")
            return

        # Get available controls
        controls = adapter.get_controls()

        if not controls:
            print(f"\n{color('[!] No controls available for this device.', Colors.YELLOW)}")
            return

        print(f"\n{color(f'{len(controls)} controls available:', Colors.GREEN)}")

        control_options = [c.name for c in controls]

        while True:
            choice = _simple_menu(control_options, "Device Controls")

            if choice == -1:
                break

            control = controls[choice]

            # Get any required parameters
            params = {}
            if control.id in ('brightness', 'color'):
                if control.id == 'brightness':
                    print(f"{color('Enter brightness (0-100):', Colors.GREEN)}")
                    try:
                        brightness = int(input("> ").strip())
                        if 0 <= brightness <= 100:
                            params['brightness'] = brightness
                        else:
                            print(f"{color('[!] Brightness must be 0-100', Colors.RED)}")
                            continue
                    except ValueError:
                        print(f"{color('[!] Invalid brightness value', Colors.RED)}")
                        continue
                elif control.id == 'color':
                    print(f"{color('Enter color (hex, e.g. #FF0000):', Colors.GREEN)}")
                    color_input = input("> ").strip()
                    params['color'] = color_input

            # Execute the control
            print(f"\n{color(f'Executing: {control.name}...', Colors.CYAN)}")
            result = adapter.execute(control.id, **params)

            if result:
                print(f"{color(f'[✓] {control.name} successful', Colors.GREEN)}")
            else:
                print(f"{color(f'[✗] {control.name} failed', Colors.RED)}")

            # Small pause for UX
            time.sleep(0.5)


class ScanMenu:
    """Menu for scanning and selecting devices."""

    def __init__(self):
        self.cache = DeviceCache()
        self.discovery = DiscoveryEngine(cache=self.cache)

    def run(self) -> Optional[dict]:
        """Run scan flow and return selected device."""
        print(f"\n{color('Scanning for devices...', Colors.CYAN)}")
        print(f"{color('This may take a few seconds...', Colors.DIM)}")

        try:
            devices = self.discovery.scan_lan()

            if not devices:
                print(f"\n{color('[!] No devices found.', Colors.YELLOW)}")
                return None

            print(f"\n{color(f'Found {len(devices)} devices:', Colors.GREEN)}")

            device_options = [
                f"{d.hostname or 'Unknown'} ({d.ip}) [{d.protocol or 'unknown'}]"
                for d in devices
            ]

            choice = _simple_menu(device_options, "Select a device")
            if choice == -1:
                return None

            return devices[choice].to_dict()

        except Exception as e:
            print(f"\n{color(f'[!] Scan failed: {e}', Colors.RED)}")
            return None


class DeviceControlMenu:
    """Menu for controlling a specific device."""

    def __init__(self, device: dict):
        self.device = device

    def run(self) -> None:
        """Run device control flow."""
        _print_device_header(self.device)

        protocol = self.device.get('protocol', 'unknown')
        ip = self.device.get('ip', '')
        mac = self.device.get('mac', '')

        adapter = None

        if protocol == 'upnp':
            adapter = UPnPAdapter(ip, mac)
        elif protocol == 'tuya':
            adapter = TuyaAdapter(ip, mac)
            local_key = self.device.get('local_key')
            if local_key:
                adapter.set_local_key(local_key)
        elif protocol == 'ble':
            adapter = BLEAdapter(device_mac=mac or ip)

        if adapter is None:
            try:
                adapter_cls = get_adapter_class(protocol)
                if adapter_cls:
                    adapter = adapter_cls(ip, mac)
            except Exception:
                pass

        if adapter is None:
            print(f"\n{color(f'[!] No adapter available for protocol: {protocol}', Colors.RED)}")
            return

        controls = adapter.get_controls()

        if not controls:
            print(f"\n{color('[!] No controls available for this device.', Colors.YELLOW)}")
            return

        print(f"\n{color(f'{len(controls)} controls available:', Colors.GREEN)}")

        control_options = [c.name for c in controls]

        while True:
            choice = _simple_menu(control_options, "Device Controls")

            if choice == -1:
                break

            control = controls[choice]

            params = {}
            if control.id in ('brightness', 'color'):
                if control.id == 'brightness':
                    print(f"{color('Enter brightness (0-100):', Colors.GREEN)}")
                    try:
                        brightness = int(input("> ").strip())
                        if 0 <= brightness <= 100:
                            params['brightness'] = brightness
                        else:
                            print(f"{color('[!] Brightness must be 0-100', Colors.RED)}")
                            continue
                    except ValueError:
                        print(f"{color('[!] Invalid brightness value', Colors.RED)}")
                        continue
                elif control.id == 'color':
                    print(f"{color('Enter color (hex, e.g. #FF0000):', Colors.GREEN)}")
                    color_input = input("> ").strip()
                    params['color'] = color_input

            print(f"\n{color(f'Executing: {control.name}...', Colors.CYAN)}")
            result = adapter.execute(control.id, **params)

            if result:
                print(f"{color(f'[✓] {control.name} successful', Colors.GREEN)}")
            else:
                print(f"{color(f'[✗] {control.name} failed', Colors.RED)}")

            time.sleep(0.5)
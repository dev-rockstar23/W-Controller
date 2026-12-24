#!/usr/bin/env python3
"""W-Controller main entry point - Wireless device controller."""

import sys
from . import __title__, __subtitle__, __version__

def print_branding():
    """Print the Rockstar branding for W-Controller."""
    banner = f"""
╔══════════════════════════════════════════════════════════╗
║  {__title__:^56}  ║
║  {__subtitle__:^56}  ║
╚══════════════════════════════════════════════════════════╝
v{__version__:^46}
"""
    print(banner)

def main():
    """Main entry point for W-Controller."""
    print_branding()
    print("W-Controller: Wireless Device Controller")
    print("=" * 50)
    print("\nThis tool allows you to discover and control smart devices")
    print("over WiFi/BLE without any IR integration.")
    print("\nCommands:")
    print("  scan     - Scan for devices on the network")
    print("  list     - Show saved devices")
    print("  control  - Control a saved device")
    print("  help     - Show this help")
    print("  quit     - Exit")

    return 0

if __name__ == "__main__":
    sys.exit(main())
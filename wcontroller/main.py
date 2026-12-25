#!/usr/bin/env python3
"""W-Controller main entry point - Wireless device controller."""

import sys
from . import __title__, __subtitle__, __version__
from .tui import MainMenu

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

    # Start the interactive TUI
    menu = MainMenu()
    menu.show()

    return 0

if __name__ == "__main__":
    sys.exit(main())
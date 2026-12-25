# Rockstar W-Controller

**W-Controller** - A wireless device controller for Kali Linux and Termux

Discover and control smart home devices over WiFi/BLE without any IR integration.

## Features

- **Multi-protocol support**: UPnP/DLNA, Tuya LAN, Bluetooth Low Energy
- **Interactive TUI**: Scan → Pick → Control flow
- **Device persistence**: Remember devices after first connection
- **Range optimized**: ~50m discovery range

## Installation

```bash
# Clone the repository
git clone https://github.com/dev-rockstar23/W-Controller.git
cd W-Controller

# Run the installer
chmod +x setup.sh
./setup.sh
```

**Note for Kali Linux (Python 3.14+):** The installer handles PEP 668 restrictions automatically. If a virtual environment is created, activate it first:

```bash
source ~/.wcontroller-venv/bin/activate
```

## Usage

```bash
# Run the controller
python3 -m wcontroller.main

# Or install as a tool
pip install -e .
wcontroller
```

## Supported Devices

| Protocol | Device Types |
|----------|-------------|
| UPnP/DLNA | Media renderers, smart TVs, speakers |
| Tuya LAN | Smart plugs, bulbs, switches |
| BLE | Bluetooth Low Energy devices |

## Development

```bash
# Run tests
python -m pytest tests/ -v

# Run individual modules
python -m wcontroller.main
```

## License

MIT License

---

**Made with ❤ for smart home enthusiasts**
# Design Doc: W-Controller (Rockstar W-Controller)

**Intent:** A cross-platform Python CLI tool for learning and controlling smart devices over wireless protocols (WiFi, Bluetooth LE) without any IR integration. It works like a universal remote, but instead of an IR blaster, it sends direct network packets to devices that already have radios built in.

**Goals:**
- Work on Kali Linux and Termux
- Discover devices on your local network (50m range)
- Connect to remembered devices when they come online
- List all controls each device supports
- Interactive TUI: scan → pick → control
- Modular architecture so protocols can be added

**Non-goals:**
- IR blasters
- Cloud API control (only local network)
- Controlling other people's devices

**Constraints:**
- Python 3, preinstalled on both Kali and Termux
- No root required for WiFi discovery

**Protocols (initial adapters):**
1. **UPnP/DLNA** – Media devices, smart speakers (play/pause/volume)
2. **Tuya LAN** – Smart plugs, bulbs (power/brightness/color)
3. **SSDP Multicast** – Generic discovery
4. **mDNS/Bonjour** – Service discovery
5. **BLE Scanner** – Bluetooth Low Energy devices (via `bluetooth` Python lib or `gatttool`)

**Architecture:**
- `wcontroller/` – Main CLI
- `wcontroller/adapters/` – Adapter modules (upnp.py, tuya.py)
- `wcontroller/core/` – Discovery and Storage
- `wcontroller/cache/` – Device storage (JSON)
- `setup.sh` – Setup for Kali and Termux

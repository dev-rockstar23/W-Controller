# W-Controller (Rockstar W-Controller) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a modular, wireless-only (no IR) device controller for Kali Linux and Termux that discovers and controls smart home devices via network protocols.

**Architecture:** A Python-based TUI application with a modular "Adapter" system. A core engine handles device discovery and persistence (JSON cache), while protocol-specific adapters (UPnP, Tuya, BLE) handle the actual device communication.

**Tech Stack:** Python 3, `scapy` (network scanning), `requests` (HTTP APIs), `tinytuya` (Tuya), `upnpclient` (UPnP), `bleak` (BLE), `pick` (TUI menus).

**Spec:** [Design Doc: W-Controller (Rockstar W-Controller)](../specs/2026-12-24-wcontroller-design.md)

## Global Constraints
- `Branding`: "Rockstar W-Controller" with subtitle "W-Controller".
- `Platforms`: Kali Linux and Termux (Android).
- `No IR`: No infrared integration; everything is wireless (WiFi/BLE/etc).
- `Range`: Optimize discovery for local vicinity (~50m).
- `Hardened`: Clean, modular, and error-resilient code.

## Review Focus
- **Termux Compatibility**: Ensure `scapy` and `bleak` work within Termux environment limitations.
- **Discovery Reliability**: Ensure fallback to ARP scanning if multicast is blocked.
- **Protocol Failures**: Handling devices that disappear or change IPs.
- **Tuya Local Keys**: Provide a clear way for users to input/manage these.
- **Confounding Protocols**: Deduplicate devices by MAC address.

---

### Task 1: Project Scaffolding and Installation Script

**Files:**
- Create: `setup.sh` (Universal installer for Kali/Termux)
- Create: `wcontroller/__init__.py`, `wcontroller/main.py`
- Create: `requirements.txt`
- Test: `tests/test_basic.py`

**Interfaces:**
- Produces: `main.py` entry point that prints the Rockstar branding.

- [ ] **Step 1: Create `requirements.txt`**
- [ ] **Step 2: Create `setup.sh`**
- [ ] **Step 3: Create `wcontroller/main.py` with branding**
- [ ] **Step 4: Verify installation and splash**
- [ ] **Step 5: Commit**

---

### Task 2: Device Cache and Persistence

**Files:**
- Create: `wcontroller/core/storage.py`
- Test: `tests/test_storage.py`

**Interfaces:**
- Produces: `DeviceCache` class with `save_device(device_data)`, `get_all_devices()`, and `update_device_status(mac, online)`.

- [ ] **Step 1: Write test for `DeviceCache`**
- [ ] **Step 2: Implement `DeviceCache` in `wcontroller/core/storage.py`**
- [ ] **Step 3: Run storage tests**
- [ ] **Step 4: Commit**

---

### Task 3: Discovery Engine (Network Scanner)

**Files:**
- Create: `wcontroller/core/discovery.py`
- Create: `wcontroller/core/models.py` (Device dataclasses)
- Test: `tests/test_discovery.py`

**Interfaces:**
- Produces: `DiscoveryEngine.scan_lan()` returning a list of `DiscoveredDevice` objects (IP, MAC, Hostname).

- [ ] **Step 1: Define `DiscoveredDevice` dataclass in `models.py`**
- [ ] **Step 2: Implement ARP/ICMP scanning in `discovery.py`**
- [ ] **Step 3: Implement SSDP/UPnP discovery**
- [ ] **Step 4: Verify discovery (Mocked/Live)**
- [ ] **Step 5: Commit**

---

### Task 4: Protocol Adapters (UPnP, Tuya, and BLE)

**Files:**
- Create: `wcontroller/adapters/base.py` (Abstract class)
- Create: `wcontroller/adapters/upnp.py`
- Create: `wcontroller/adapters/tuya.py`
- Create: `wcontroller/adapters/bluetooth.py`
- Create: `wcontroller/adapters/__init__.py`
- Test: `tests/test_adapters.py`

**Interfaces:**
- Consumes: `DiscoveredDevice` from Task 3.
- Produces: `BaseAdapter.get_controls()` -> List of strings; `BaseAdapter.execute(control_id)` -> Success/Failure.

- [x] **Step 1: Create `BaseAdapter` interface**
- [x] **Step 2: Implement `UPnPAdapter`**
- [x] **Step 3: Implement `TuyaAdapter`**
- [x] **Step 4: Implement `BLEAdapter`**
- [x] **Step 5: Write tests for Adapter selection**

---

### Task 5: Interactive TUI (The Remote Control)

**Files:**
- Modify: `wcontroller/main.py`
- Create: `wcontroller/tui/menus.py`

**Interfaces:**
- Consumes: `DiscoveryEngine`, `DeviceCache`, and `ProtocolAdapters`.

- [x] **Step 1: Implement Main Menu**
- [x] **Step 2: Implement Scan Results Menu**
- [x] **Step 3: Implement Device Control Menu**
- [x] **Step 4: Final Integration Run**
- [x] **Step 5: Commit**

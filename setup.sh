#!/usr/bin/env bash
# Universal Installer for W-Controller (Kali Linux & Termux)

set -e

# Detect environment
if [ -d "$PREFIX/bin" ] && [ -n "$TERMUX_VERSION" ]; then
    ENV_TYPE="termux"
elif [ -f "/etc/debian_version" ] || [ -f "/etc/kali_version" ]; then
    ENV_TYPE="kali"
else
    ENV_TYPE="generic_linux"
fi

echo "=================================================="
echo "Installing Rockstar W-Controller dependencies..."
echo "Detected environment: $ENV_TYPE"
echo "=================================================="

case "$ENV_TYPE" in
    termux)
        echo "[*] Updating Termux packages..."
        pkg update -y
        echo "[*] Installing Python, clang, and network tools..."
        pkg install -y python clang libusb libpcap pkg-config tsu
        echo "[*] Installing Python dependencies..."
        # In termux, sometimes scapy needs libpcap
        pip install --upgrade pip
        pip install -r requirements.txt
        ;;
    kali|generic_linux)
        echo "[*] Updating system packages (may require sudo)..."
        if [ "$EUID" -ne 0 ]; then
            SUDO="sudo"
        else
            SUDO=""
        fi
        $SUDO apt-get update -y
        echo "[*] Installing system dependencies (libpcap, libusb, python3-pip, python3-venv)..."
        $SUDO apt-get install -y python3-pip python3-venv python3-dev libpcap-dev libusb-1.0-0-dev
        echo "[*] Installing Python dependencies..."
        # Kali uses PEP 668 externally-managed-environment
        # Use pip with --break-system-packages
        if pip3 install --break-system-packages -r requirements.txt 2>/dev/null; then
            echo "[+] Installed packages globally (break-system-packages mode)"
        else
            echo "[*] Creating virtual environment..."
            python3 -m venv "${HOME}/.wcontroller-venv"
            source "${HOME}/.wcontroller-venv/bin/activate"
            pip install --upgrade pip
            pip install -r requirements.txt
            echo "[+] Installed packages in virtual environment"
            echo "[!] To activate: source ${HOME}/.wcontroller-venv/bin/activate"
        fi
        ;;
esac

echo "=================================================="
echo "Installation complete!"
echo "Run: python3 -m wcontroller.main"
echo "=================================================="

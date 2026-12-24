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
        echo "[*] Installing system dependencies (libpcap, libusb, python3-pip)..."
        $SUDO apt-get install -y python3-pip python3-dev libpcap-dev libusb-1.0-0-dev
        echo "[*] Installing Python dependencies..."
        pip3 install --upgrade pip
        pip3 install -r requirements.txt
        ;;
esac

echo "=================================================="
echo "Installation complete!"
echo "Run: python3 -m wcontroller.main"
echo "=================================================="

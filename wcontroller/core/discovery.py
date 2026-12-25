"""Discovery engine for network device scanning."""

import socket
from typing import List, Optional, Dict, Any
from .models import DiscoveredDevice
from .storage import DeviceCache


class DiscoveryEngine:
    """Core engine for discovering devices on the local network."""

    def __init__(self, cache: Optional[DeviceCache] = None):
        self.cache = cache or DeviceCache()
        self.timeout = 2  # seconds

    def scan_lan(self, subnet: Optional[str] = None) -> List[DiscoveredDevice]:
        """Scan the local LAN for devices.

        Uses ARP scanning as primary method with fallback to mDNS.
        Returns a list of DiscoveredDevice objects.
        """
        devices: List[DiscoveredDevice] = []

        # Step 1: ARP scanning
        arp_devices = self._arp_scan(subnet)
        devices.extend(arp_devices)

        # Step 2: mDNS discovery (fallback if ARP fails or is blocked)
        mdns_devices = self._mdns_scan()
        devices.extend(mdns_devices)

        # Deduplicate by MAC address
        seen_macs = set()
        unique_devices = []
        for device in devices:
            mac_key = device.mac.lower().replace(":", "").replace("-", "")
            if mac_key not in seen_macs:
                seen_macs.add(mac_key)
                unique_devices.append(device)

        # Save to cache
        for device in unique_devices:
            self.cache.save_device({
                "mac": device.mac,
                "ip": device.ip,
                "name": device.hostname or "Unknown",
                "protocol": device.protocol or "unknown",
                "online": device.online,
            })

        return unique_devices

    def _arp_scan(self, subnet: Optional[str] = None) -> List[DiscoveredDevice]:
        """Perform ARP scan to discover devices on the local network."""
        devices = []

        # Determine subnet if not provided
        if subnet is None:
            # Try to get local IP and derive subnet
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.connect(("8.8.8.8", 80))
                local_ip = s.getsockname()[0]
                s.close()
                # Derive /24 subnet from local IP
                parts = local_ip.rsplit(".", 1)
                subnet = f"{parts[0]}.0/24"
            except Exception:
                subnet = "192.168.1.0/24"

        # Parse CIDR to get network and mask
        try:
            from ipaddress import ip_network
            network = ip_network(subnet, strict=False)
        except Exception:
            network = ip_network("192.168.1.0/24")

        # Use scapy for ARP scan if available
        try:
            import scapy.all as scapy
            # ARP scan
            arp_request = scapy.ARP(pdst=str(network))
            broadcast = scapy.Ether(dst="ff:ff:ff:ff:ff:ff")
            arp_request_broadcast = broadcast / arp_request
            answered = scapy.srp(arp_request_broadcast, timeout=self.timeout, verbose=False)[0]

            for sent, received in answered:
                mac = received.hwsrc
                ip = received.psrc
                hostname = self._resolve_hostname(ip)
                devices.append(DiscoveredDevice(
                    ip=ip,
                    mac=mac,
                    hostname=hostname,
                    protocol="upnp",  # Default protocol tag
                ))
        except ImportError:
            # Fallback to basic socket-based ping scan
            devices.extend(self._simple_ping_scan(str(network)))

        return devices

    def _simple_ping_scan(self, subnet: str) -> List[DiscoveredDevice]:
        """Simple ICMP ping scan fallback when scapy is unavailable."""
        devices = []
        import subprocess

        # Extract base network from CIDR
        try:
            from ipaddress import ip_network
            network = ip_network(subnet, strict=False)
            hosts = [str(host) for host in network.hosts()][:20]  # Limit to first 20
        except Exception:
            hosts = ["192.168.1.1", "192.168.1.2", "192.168.1.100"]

        for ip in hosts:
            try:
                # Use ping -c 1 on Linux/Termux or ping -n 1 on Windows
                result = subprocess.run(
                    ["ping", "-c", "1", "-W", "1", ip],
                    capture_output=True,
                    timeout=3,
                )
                if result.returncode == 0:
                    mac = self._get_mac_from_arp(ip)
                    hostname = self._resolve_hostname(ip)
                    devices.append(DiscoveredDevice(
                        ip=ip,
                        mac=mac or "00:00:00:00:00:00",
                        hostname=hostname,
                        protocol="unknown",
                    ))
            except Exception:
                pass

        return devices

    def _mdns_scan(self) -> List[DiscoveredDevice]:
        """Perform mDNS/Bonjour discovery as fallback."""
        devices = []

        try:
            import subprocess
            # Use avahi-browse or dns-sd on Linux
            # Try mDNS query via Python
            import struct

            # mDNS typically uses port 5353
            # Simple approach: query common service types
            services = ["_http._tcp.local.", "_services._dns-sd.local."]

            for service in services:
                try:
                    # Query mDNS
                    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    sock.settimeout(self.timeout)

                    # Construct mDNS query
                    query = self._build_mdns_query(service)
                    sock.sendto(query, ("224.0.0.251", 5353))

                    try:
                        data, addr = sock.recvfrom(4096)
                        # Parse mDNS response
                        responses = self._parse_mdns_response(data)
                        for resp in responses:
                            devices.append(DiscoveredDevice(
                                ip=resp.get("ip", "0.0.0.0"),
                                mac=resp.get("mac", "00:00:00:00:00:00"),
                                hostname=resp.get("hostname"),
                                protocol=resp.get("protocol", "unknown"),
                            ))
                    except socket.timeout:
                        pass
                    finally:
                        sock.close()
                except Exception:
                    continue
        except ImportError:
            pass

        return devices

    @staticmethod
    def _build_mdns_query(service: str) -> bytes:
        """Build an mDNS query packet."""
        # mDNS query header
        qname = service.encode("ascii")
        qtype = b"\x00\x1c"  # PTR
        qclass = b"\x00\x01"  # IN
        return qname + qtype + qclass

    @staticmethod
    def _parse_mdns_response(data: bytes) -> List[Dict]:
        """Parse mDNS response and extract device info."""
        results = []
        try:
            # Basic parsing - skip header (12 bytes)
            # Look for answer records
            pos = 12
            while pos < len(data) - 10:
                # Check for PTR record type
                rec_type = data[pos + 2:pos + 4]
                if rec_type == b"\x00\x1c":  # PTR
                    # Extract name
                    name_end = data.index(b"\x00", pos)
                    name = data[pos:name_end].decode("ascii", errors="replace").rstrip(".")
                    # Look for associated addresses in the additional section
                    # This is simplified; real mDNS parsing is more complex
                    results.append({
                        "hostname": name,
                        "ip": "0.0.0.0",
                        "mac": "00:00:00:00:00:00",
                        "protocol": "unknown",
                    })
                    pos = name_end + 1
                else:
                    pos += 1
        except Exception:
            pass
        return results

    @staticmethod
    def _resolve_hostname(ip: str) -> Optional[str]:
        """Try to resolve hostname from IP address."""
        try:
            import socket
            hostname, _, _ = socket.gethostbyaddr(ip)
            return hostname
        except socket.herror:
            # Try gethostbyaddr with reverse DNS
            try:
                hostname = socket.gethostbyaddr(ip)[0]
                return hostname
            except Exception:
                return None
        return None

    @staticmethod
    def _get_mac_from_arp(ip: str) -> Optional[str]:
        """Try to get MAC address from ARP cache for an IP."""
        try:
            import subprocess
            # Linux: arp -n -i <interface> | grep <ip>
            # Termux-friendly approach
            result = subprocess.run(
                ["arp", "-a", ip],
                capture_output=True,
                text=True,
                timeout=3,
            )
            output = result.stdout
            # Parse ARP output - format varies by OS
            for line in output.split("\n"):
                if ip in line:
                    # Look for MAC address pattern
                    import re
                    match = re.search(r"([0-9A-Fa-f]{2}[:.-][0-9A-Fa-f]{2}[:.-][0-9A-Fa-f]{2}[:.-][0-9A-Fa-f]{2}[:.-][0-9A-Fa-f]{2}[:.-][0-9A-Fa-f]{2})", line)
                    if match:
                        return match.group(1)
        except Exception:
            pass
        return None
"""UPnP/DLNA protocol adapter for media devices and smart devices."""

from typing import List, Optional
from .base import BaseAdapter, Control, register_adapter


@register_adapter
class UPnPAdapter(BaseAdapter):
    """Adapter for UPnP/DLNA devices (media servers, smart TVs, etc.)."""

    protocol_name = "upnp"

    # Standard UPnP service types
    SERVICE_TYPES = {
        "AVTransport": "/renderingcontrol/Control",
        "RenderingControl": "/renderingcontrol/Control",
        "ConnectionManager": "/connectionmanager/Control",
        "DeviceAdministration": "/deviceadmin/Control",
    }

    CONTROL_MAP = {
        "power_on": Control(
            id="power_on",
            name="Power On",
            description="Turn the device on",
            parameters={"service": "RenderingControl", "action": "PowerOn"}
        ),
        "power_off": Control(
            id="power_off",
            name="Power Off",
            description="Turn the device off",
            parameters={"service": "RenderingControl", "action": "PowerOff"}
        ),
        "volume_up": Control(
            id="volume_up",
            name="Volume Up",
            description="Increase volume",
            parameters={"service": "RenderingControl", "action": "VolumeUp"}
        ),
        "volume_down": Control(
            id="volume_down",
            name="Volume Down",
            description="Decrease volume",
            parameters={"service": "RenderingControl", "action": "VolumeDown"}
        ),
        "mute": Control(
            id="mute",
            name="Mute",
            description="Toggle mute",
            parameters={"service": "RenderingControl", "action": "Mute"}
        ),
        "play": Control(
            id="play",
            name="Play",
            description="Start playback",
            parameters={"service": "AVTransport", "action": "Play"}
        ),
        "pause": Control(
            id="pause",
            name="Pause",
            description="Pause playback",
            parameters={"service": "AVTransport", "action": "Pause"}
        ),
        "stop": Control(
            id="stop",
            name="Stop",
            description="Stop playback",
            parameters={"service": "AVTransport", "action": "Stop"}
        ),
    }

    def __init__(self, device_ip: str, device_mac: Optional[str] = None):
        super().__init__(device_ip, device_mac)
        self._base_url = f"http://{device_ip}:1900"
        self._services = {}
        self._control_url_cache = {}

    def get_controls(self) -> List[Control]:
        """Get available controls based on discovered UPnP services."""
        controls = []

        try:
            # Try to discover services
            services = self._discover_services()

            for service in services:
                control = self._get_service_control(service)
                if control:
                    controls.append(control)

            # Always include basic controls if we found any UPnP device
            if services:
                controls.extend([
                    self.CONTROL_MAP["power_on"],
                    self.CONTROL_MAP["power_off"],
                    self.CONTROL_MAP["play"],
                    self.CONTROL_MAP["pause"],
                    self.CONTROL_MAP["stop"],
                ])

            # Add volume controls
            controls.append(self.CONTROL_MAP["volume_up"])
            controls.append(self.CONTROL_MAP["volume_down"])
            controls.append(self.CONTROL_MAP["mute"])

        except Exception as e:
            # Fallback to basic controls if discovery fails
            controls = [
                self.CONTROL_MAP["power_on"],
                self.CONTROL_MAP["power_off"],
                self.CONTROL_MAP["volume_up"],
                self.CONTROL_MAP["volume_down"],
                self.CONTROL_MAP["mute"],
            ]

        # Remove duplicates while preserving order
        seen = set()
        unique_controls = []
        for ctrl in controls:
            if ctrl.id not in seen:
                seen.add(ctrl.id)
                unique_controls.append(ctrl)

        return unique_controls

    def _discover_services(self) -> List[str]:
        """Discover available UPnP services by sending M-SEARCH queries."""
        services = ["RenderingControl"]  # Assume basic services exist

        try:
            import socket
            import struct

            # Try to send SSDP M-SEARCH to discover services
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(1)

            try:
                # Send M-SEARCH query
                msearch = (
                    "M-SEARCH * HTTP/1.1\r\n"
                    f"HOST: {self.device_ip}:1900\r\n"
                    "MAN: \"ssdp:discover\"\r\n"
                    'SEARCHROOT: "/"\r\n'
                    "ST: urn:schemas-upnp-org:device:MediaServer:1\r\n"
                    "USER-AGENT: W-Controller/1.0\r\n"
                    "_mx: 2\r\n"
                    "\r\n"
                )
                sock.sendto(msearch.encode(), (self.device_ip, 1900))

                # Try to receive response
                try:
                    data, addr = sock.recvfrom(4096)
                    response = data.decode('utf-8', errors='ignore')

                    # Parse response for service types
                    for line in response.split('\r\n'):
                        if 'st:' in line.lower() or 'service:' in line.lower():
                            if 'rendering' in line.lower():
                                services.append("RenderingControl")
                            if 'avtransport' in line.lower():
                                services.append("AVTransport")
                except socket.timeout:
                    pass

            finally:
                sock.close()

        except Exception:
            pass

        return list(set(services))

    def _get_service_control(self, service: str) -> Optional[Control]:
        """Get a control for a specific UPnP service."""
        service_lower = service.lower()

        if "rendering" in service_lower:
            return self.CONTROL_MAP["power_on"]
        elif "transport" in service_lower or "av" in service_lower:
            return self.CONTROL_MAP["play"]

        return None

    def execute(self, control_id: str, **kwargs) -> bool:
        """Execute a UPnP control action.

        Args:
            control_id: The control to execute (power_on, power_off, play, etc.)
            **kwargs: Optional parameters (volume, mute_state, etc.)

        Returns:
            True if successful, False otherwise
        """
        if control_id not in self.CONTROL_MAP:
            print(f"[W-Controller] Unknown control: {control_id}")
            return False

        control = self.CONTROL_MAP[control_id]

        try:
            # HTTP POST request to UPnP control URL
            control_url = self._get_control_url(control.parameters.get("service", ""))

            if not control_url:
                # Fallback: try direct URL construction
                control_url = self._build_control_url(control.parameters.get("action", ""))

            import urllib.request
            import json

            # Build SOAP action
            action = control.parameters.get("action", control_id)
            service = control.parameters.get("service", "RenderingControl")

            soap_body = self._build_soap_body(service, action, **kwargs)
            headers = {
                "Content-Type": "text/xml; charset=utf-8",
                "SOAPACTION": f'"{service}.{action}"',
                "User-Agent": "W-Controller/1.0",
            }

            request = urllib.request.Request(
                control_url,
                data=soap_body.encode('utf-8'),
                headers=headers,
                method='POST'
            )

            with urllib.request.urlopen(request, timeout=5) as response:
                response.read()  # Consume response
                return True

        except Exception as e:
            print(f"[W-Controller] Failed to execute {control_id}: {e}")
            return False

    def _get_control_url(self, service: str) -> Optional[str]:
        """Get the control URL for a service from device description."""
        if service in self._control_url_cache:
            return self._control_url_cache[service]

        try:
            import urllib.request
            import xml.etree.ElementTree as ET

            # Try standard paths
            for path in [f"http://{self.device_ip}:80/description.xml",
                        f"http://{self.device_ip}:8080/description.xml"]:
                try:
                    with urllib.request.urlopen(path, timeout=3) as response:
                        xml_data = response.read()
                        tree = ET.fromstring(xml_data)

                        # Parse for control URLs
                        for service_elem in tree.iter():
                            if service.lower() in service_elem.text.lower() or \
                               service_elem.get('id', '').lower() == service.lower():
                                url = None
                                for child in service_elem:
                                    if child.tag.endswith('controlURL'):
                                        url = child.text
                                        break
                                if url:
                                    self._control_url_cache[service] = url
                                    return url
                except Exception:
                    continue

        except Exception:
            pass

        return None

    def _build_control_url(self, action: str) -> str:
        """Build a control URL based on action."""
        base = f"http://{self.device_ip}:80"

        # Common UPnP control URL patterns
        action_paths = {
            "PowerOn": "/renderingcontrol/Control",
            "PowerOff": "/renderingcontrol/Control",
            "VolumeUp": "/renderingcontrol/Control",
            "VolumeDown": "/renderingcontrol/Control",
            "Mute": "/renderingcontrol/Control",
            "Play": "/avtransport/Control",
            "Pause": "/avtransport/Control",
            "Stop": "/avtransport/Control",
        }

        path = action_paths.get(action, "/renderingcontrol/Control")
        return base + path

    def _build_soap_body(self, service: str, action: str, **kwargs) -> str:
        """Build SOAP envelope for UPnP action."""
        # Standard UPnP SOAP body format
        params = ""
        if kwargs:
            for key, value in kwargs.items():
                params += f"<{key}>{value}</{key}>"

        return f"""<?xml version="1.0" encoding="utf-8"?>
<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">
  <s:Body>
    <u:{action} xmlns:u="urn:schemas-upnp-org:service:{service}:1">
      {params}
    </u:{action}>
  </s:Body>
</s:Envelope>"""

    def get_device_info(self) -> dict:
        """Get UPnP device information."""
        info = super().get_device_info()
        info.update({
            "protocol": "UPnP",
            "control_url": self._base_url,
        })
        return info
"""Which devices are connected, and which may use the service."""

def format_mac(raw):
    return ":".join("%02x" % b for b in raw)

def parse_station(entry):
    """Return (mac, ip). The tuple layout differs between ports."""
    mac = ip = None
    for item in entry:
        if isinstance(item, (bytes, bytearray)) and len(item) == 6:
            mac = format_mac(item)
        elif isinstance(item, str) and item.count(".") == 3:
            ip = item
    return mac, ip

class Clients:
    def __init__(self, ap, allowed_macs):
        self.ap = ap
        self.allowed = set(m.strip().lower() for m in allowed_macs)

    def connected(self):
        result = []
        for entry in self.ap.status("stations"):
            mac, ip = parse_station(entry)
            if mac:
                result.append({"mac": mac, "ip": ip, "allowed": mac in self.allowed})
        return result

    def mac_for(self, ip):
        for client in self.connected():
            if client["ip"] == ip:
                return client["mac"]
        return None

    def is_allowed(self, mac):
        return mac is not None and mac in self.allowed

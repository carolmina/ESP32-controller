"""HTTP rules: access control, routes and status codes."""
import json

REASONS = {200: "OK", 400: "Bad Request", 403: "Forbidden", 404: "Not Found"}
JSON = "application/json"
HTML = "text/html; charset=utf-8"

def response(status, body, content_type=JSON):
    if not isinstance(body, (str, bytes)):
        body = json.dumps(body)
    if isinstance(body, str):
        body = body.encode()
    head = ("HTTP/1.1 %d %s\r\nContent-Type: %s\r\nContent-Length: %d\r\n"
            "Cache-Control: no-store\r\nConnection: close\r\n\r\n"
            % (status, REASONS[status], content_type, len(body)))
    return status, head.encode() + body

class App:
    def __init__(self, led, touch, clients, page):
        self.led = led
        self.touch = touch
        self.clients = clients
        self.page = page

    def handle(self, ip, method, path, body):
        """method is None if the request line could not be parsed."""
        try:
            mac = self.clients.mac_for(ip)
        except (OSError, ValueError):
            mac = None  # fail closed
        allowed = self.clients.is_allowed(mac)
        if not allowed:
            result = self.forbidden(path, mac)
        elif method is None:
            result = response(400, {"error": "bad request"})
        else:
            result = self.route(method, path, body)
        print("ALLOW" if allowed else "DENY", ip, mac or "unknown", path, result[0])
        return result[1]

    def forbidden(self, path, mac):
        shown = mac or "unknown (reconnect to the Wi-Fi)"
        if path.startswith("/api/"):
            return response(403, {"error": "forbidden", "mac": shown})
        return response(403, "<!doctype html><meta name=viewport content='width=device-width'>"
                        "<h1>403 Forbidden</h1><p>This device is not registered.</p>"
                        "<p>Your MAC address: <b>%s</b></p>" % shown, HTML)

    def route(self, method, path, body):
        if method == "GET" and path == "/":
            return response(200, self.page, HTML)
        if method == "GET" and path == "/api/status":
            return response(200, {"led": self.led.state, "touches": self.touch.count})
        if method == "GET" and path == "/api/clients":
            return response(200, self.clients.connected())
        if method == "POST" and path == "/api/led":
            try:
                state = json.loads(body.decode())["state"]
            except (ValueError, KeyError, TypeError):
                return response(400, {"error": "body must be JSON with a state"})
            if state not in ("on", "off"):
                return response(400, {"error": "state must be on or off"})
            self.led.set(state)
            return response(200, {"led": self.led.state})
        return response(404, {"error": "not found"})

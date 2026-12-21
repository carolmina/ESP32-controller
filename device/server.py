"""Small TCP server: one loop, several clients, no threads."""
import select
import socket
import time

MAX_REQUEST = 2048
CLIENT_TIMEOUT = 5  # seconds allowed to send a complete request

def parse_request(data):
    """None = incomplete; (None, '-', b'') = malformed; else (method, path, body)."""
    end = data.find(b"\r\n\r\n")
    if end < 0:
        return None
    try:
        lines = data[:end].decode().split("\r\n")
        method, target, version = lines[0].split(" ")
        if not version.startswith("HTTP/"):
            raise ValueError
        length = 0
        for line in lines[1:]:
            name, _, value = line.partition(":")
            if name.lower() == "content-length":
                length = int(value.strip())
        if length < 0 or length > MAX_REQUEST:
            raise ValueError
    except ValueError:
        return None, "-", b""
    body = data[end + 4:]
    if len(body) < length:
        return None
    return method, target.split("?")[0], body[:length]

class Server:
    def __init__(self, app, host="0.0.0.0", port=80):
        self.app = app
        self.clients = {}  # socket -> [ip, buffer, start time]
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(socket.getaddrinfo(host, port)[0][-1])
        self.sock.listen(5)

    def poll(self, wait=0.02):
        ready = select.select([self.sock] + list(self.clients), [], [], wait)[0]
        for sock in ready:
            if sock is self.sock:
                self.accept()
            else:
                self.read(sock)
        now = time.time()
        for sock in list(self.clients):
            if now - self.clients[sock][2] > CLIENT_TIMEOUT:
                self.close(sock)

    def accept(self):
        try:
            conn, address = self.sock.accept()
            conn.settimeout(1)
            self.clients[conn] = [address[0], b"", time.time()]
        except OSError as error:
            print("accept failed:", error)

    def read(self, sock):
        client = self.clients[sock]
        try:
            chunk = sock.recv(512)
            if not chunk:  # client left before finishing
                return self.close(sock)
            client[1] += chunk
            request = parse_request(client[1])
            if request is None and len(client[1]) > MAX_REQUEST:
                request = None, "-", b""
            if request is None:
                return
            sock.sendall(self.app.handle(client[0], *request))
        except OSError as error:
            print("client", client[0], "error:", error)
        self.close(sock)

    def close(self, sock):
        self.clients.pop(sock, None)
        sock.close()

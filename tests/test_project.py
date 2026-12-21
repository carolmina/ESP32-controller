"""Runs on a computer (not the board): python -m unittest discover tests"""
import json, os, socket, sys, threading, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "device"))
from app import App
from clients import Clients
from hardware import Led, TouchCounter
from server import Server

MAC = b"\xaa\xbb\xcc\xdd\xee\x01"

class FakePin:
    def value(self, v): self.v = v

class FakePad:
    reading = 500
    def read(self): return self.reading

class FakeAP:
    stations = [(MAC, "127.0.0.1")]
    def status(self, _): return self.stations

class ProjectTest(unittest.TestCase):
    def setUp(self):
        self.pin, self.pad, self.ap = FakePin(), FakePad(), FakeAP()
        self.touch = TouchCounter(self.pad, 0.3, 0.15)
        app = App(Led(self.pin), self.touch,
                  Clients(self.ap, ["AA:BB:CC:DD:EE:01"]), "<h1>dash</h1>")
        self.server = Server(app, "127.0.0.1", 0)
        self.port = self.server.sock.getsockname()[1]
        self.running = True
        self.thread = threading.Thread(target=self.loop)
        self.thread.start()

    def loop(self):
        while self.running:
            self.server.poll()

    def tearDown(self):
        self.running = False
        self.thread.join()
        for s in list(self.server.clients): self.server.close(s)
        self.server.sock.close()

    def send(self, *parts):
        with socket.create_connection(("127.0.0.1", self.port), 2) as s:
            for part in parts: s.sendall(part)
            data = b""
            while chunk := s.recv(4096): data += chunk
        head, _, body = data.partition(b"\r\n\r\n")
        return int(head.split()[1]), body

    def get(self, path):
        return self.send(b"GET %s HTTP/1.1\r\n\r\n" % path.encode())

    def post(self, body):
        return self.send(b"POST /api/led HTTP/1.1\r\nContent-Length: %d\r\n\r\n" % len(body), body)

    def test_routes_and_led(self):
        self.assertEqual(self.get("/")[0], 200)
        self.assertEqual(self.post(b'{"state":"on"}'), (200, b'{"led": "on"}'))
        self.assertEqual(self.pin.v, 1)
        self.assertEqual(json.loads(self.get("/api/status")[1]), {"led": "on", "touches": 0})
        self.assertEqual(self.post(b'{"state":"off"}')[0], 200)
        self.assertEqual(self.pin.v, 0)
        self.assertTrue(json.loads(self.get("/api/clients")[1])[0]["allowed"])

    def test_errors(self):
        for bad in (b"hello", b'{"state":"x"}', b"[]", b""):
            self.assertEqual(self.post(bad)[0], 400, bad)
        self.assertEqual(self.get("/nothing-here")[0], 404)
        self.assertEqual(self.send(b"DELETE /api/led HTTP/1.1\r\n\r\n")[0], 404)
        self.assertEqual(self.send(b"rubbish\r\n\r\n")[0], 400)

    def test_access_control(self):
        self.ap.stations = [(b"\x11" * 6, "127.0.0.1")]
        code, body = self.get("/")
        self.assertEqual(code, 403)
        self.assertIn(b"11:11:11:11:11:11", body)
        self.assertEqual(self.get("/api/status")[0], 403)
        self.ap.stations = []
        self.assertEqual(self.get("/api/status")[0], 403)

    def test_disconnect_and_idle_client(self):
        idle = socket.create_connection(("127.0.0.1", self.port))
        dropped = socket.create_connection(("127.0.0.1", self.port))
        dropped.sendall(b"GET /")
        dropped.close()
        self.assertEqual(self.get("/api/status")[0], 200)
        idle.close()

    def test_one_count_per_touch(self):
        for reading in (500, 100, 100, 390, 100, 500, 100, 500):
            self.pad.reading = reading
            self.touch.sample()
        self.assertEqual(self.touch.count, 2)

unittest.main() if __name__ == "__main__" else None

import tempfile
import threading
import time
import unittest
from pathlib import Path

from mel_framework_anims.control import ControlServer, send


class ControlTests(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            handled = threading.Event()

            def handler(request):
                handled.set()
                return {"ok": True, "echo": request}

            server = ControlServer(Path(directory) / "control.sock", handler)
            try:
                try:
                    server.start()
                except PermissionError as error:
                    self.skipTest(f"Unix socket binding unavailable: {error}")

                def service():
                    while not handled.is_set():
                        server.poll()
                        time.sleep(0.001)

                thread = threading.Thread(target=service)
                thread.start()
                response = send(server.path, {"command": "status"})
                thread.join()
                self.assertEqual(response, {"ok": True, "echo": {"command": "status"}})
            finally:
                server.close()

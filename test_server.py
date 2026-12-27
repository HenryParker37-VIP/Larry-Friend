import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from server import Larry, Handler


class Tests(unittest.TestCase):
    def setUp(self):
        self.app = Larry(":memory:", "Test owner")
        self.addCleanup(self.app.db.close)

    def call(self, op, **kw):
        return self.app.run(dict(op=op, **kw))

    def test_approval(self):
        title = "Plan café"
        g = self.call("propose", text=title, status="ACTIVE")["goals"][0]
        self.assertEqual(g["status"], "PENDING")
        args = dict(id=g["goal_id"], confirm=True, text=title)
        for bad in [dict(confirm=False), dict(confirm=1), dict(text="other"), dict(id=True)]:
            with self.assertRaises(ValueError):
                self.call("approve", **{**args, **bad})
        with self.assertRaises(ValueError):
            self.call("complete", **args)
        self.assertEqual(self.call("approve", **args)["goals"][0]["status"], "ACTIVE")
        with self.assertRaises(ValueError):
            self.call("approve", **args)
        self.assertFalse(self.call("complete", **args)["goals"])
        self.assertIn("1 completed", self.call("report")["answer"])

    def test_rejection(self):
        self.call("propose", text="draft")
        args = dict(id=1, confirm=True, text="draft")
        self.assertFalse(self.call("reject", **args)["goals"])
        with self.assertRaises(ValueError):
            self.call("approve", **args)

    def test_boundaries(self):
        for op in ("shell", "ask", "upload", "propose", "settings", "delete"):
            with self.assertRaises(ValueError):
                self.call(op, text=" ")
        for i in range(50):
            self.call("propose", text=str(i))
        with self.assertRaises(ValueError):
            self.call("propose", text="overflow")
        self.assertEqual(len(self.call("list")["goals"]), 50)
        self.assertEqual(self.app.db.execute("SELECT count(*) FROM history").fetchone()[0], 50)

    def test_owner(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.db"
            a = Larry(path, "A")
            a.run(dict(op="propose", text="private"))
            a.db.close()
            with self.assertRaises(ValueError):
                Larry(path, "B")
            a = Larry(path, "A")
            self.assertEqual(a.run(dict(op="list"))["goals"][0]["title"], "private")
            a.db.close()

    @patch("server.http.client.HTTPConnection")
    def test_advice_only(self, conn):
        self.app.model = "test"
        reply = conn.return_value.getresponse.return_value
        reply.status = 200
        reply.read.return_value = json.dumps(dict(message=dict(content='{"op":"approve"}'))).encode()
        self.call("propose", text="private")
        result = self.call("ask", text="help")
        self.assertEqual(result["goals"][0]["status"], "PENDING")
        self.assertNotIn("private", conn.return_value.request.call_args.args[2])
        conn.assert_called_once_with("127.0.0.1", 11434, timeout=45)

    def test_http(self):
        # In-memory HTTP framing only. No listeners, certificates or live credentials.
        def request(body, header=b"", path=b"/v1"):
            buf = io.BytesIO()
            req = b"POST " + path + b" HTTP/1.0\r\n" + header + (
                "Content-Type: application/json\r\nContent-Length: %d\r\n\r\n" % len(body)).encode() + body
            sock = SimpleNamespace(makefile=lambda *args: io.BytesIO(req), sendall=buf.write)
            Handler(sock, ("127.0.0.1", 0), SimpleNamespace(auth=b"fixture", larry=self.app))
            return buf.getvalue()
        good = b"Authorization: fixture\r\n"
        self.assertIn(b"403", request(b'{"op":"list"}'))
        self.assertIn(b"403", request(b"{}", good, b"/admin"))
        for body in (b"{", b"[]", b"a"*17000, b"null", b'{"op":"exec"}'):
            self.assertIn(b"400", request(body, good))
        self.assertIn(b"200 OK", request(b'{"op":"list"}', good))


if __name__ == "__main__":
    unittest.main()

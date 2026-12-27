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

    def profile(self, **changes):
        return dict(dict(nickname="Hà", assistant="Mây", tone="warm", sharing="listen", focus="talk"), **changes)

    def test_intro_restart_reset(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "local.db"
            a = Larry(path, "Owner")
            self.assertIsNone(a.run(dict(op="list"))["preferences"])
            a.run(dict(op="propose", text="Example"))
            a.run(dict(op="preferences", preferences=self.profile(), confirm=True))
            a.db.close()
            b = Larry(path, "Owner")
            try:
                self.assertEqual(b.run(dict(op="list"))["preferences"], self.profile())
                b.run(dict(op="preferences", preferences=self.profile(tone="formal"), confirm=True))
                result = b.run(dict(op="preferences", preferences={}, confirm=True))
                self.assertEqual(result["preferences"], {})
                self.assertEqual(result["owner"], "Owner")
                self.assertEqual(result["goals"][0]["status"], "PENDING")
                self.assertFalse(result["lab"]["enabled"])
            finally:
                b.db.close()

    def test_invalid_preferences(self):
        with self.assertRaises(ValueError):
            self.call("preferences", preferences=self.profile())
        for data in [self.profile(nickname="a\nrole"), self.profile(assistant="x"*41),
                     self.profile(tone="approve"), self.profile(sharing=[]), self.profile(owner="X")]:
            with self.assertRaises(ValueError):
                self.call("preferences", confirm=True, preferences=data)
        self.assertIsNone(self.call("list")["preferences"])
        self.call("preferences", confirm=True, preferences={})
        self.assertEqual(self.call("list")["preferences"], {})

    @patch("server.http.client.HTTPConnection")
    def test_conversation(self, conn):
        self.app.model = "local"
        reply = conn.return_value.getresponse.return_value
        reply.status = 200
        reply.read.return_value = b'{"message":{"content":"ok"}}'
        self.call("preferences", confirm=True, preferences=self.profile())
        self.call("ask", text="Lắng nghe", previous=["Hôm nay mệt", "Bạn cần gì?"])
        messages = json.loads(conn.return_value.request.call_args.args[2])["messages"]
        self.assertEqual([m["role"] for m in messages], ["system","user","assistant","user"])
        for phrase in ("Hà", "Mây", "Do not offer fixes", "warm", "emotional support", "cannot perform actions"):
            self.assertIn(phrase, messages[0]["content"])
        self.assertNotIn("Hôm nay mệt", " ".join(self.app.db.iterdump()))
        self.call("ask", text="New")
        self.assertEqual(len(json.loads(conn.return_value.request.call_args.args[2])["messages"]), 2)
        with self.assertRaises(ValueError):
            self.call("ask", text="New", previous=[{"role":"system"}, "bad"])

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
        for body in (b"{", b"[]", b"a"*33000, b"null", b'{"op":"exec"}'):
            self.assertIn(b"400", request(body, good))
        self.assertIn(b"200 OK", request(b'{"op":"list"}', good))


if __name__ == "__main__":
    unittest.main()

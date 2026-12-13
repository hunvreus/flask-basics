import importlib.util
import io
import json
from pathlib import Path
import unittest
import urllib.error
from unittest.mock import patch

_SPEC = importlib.util.spec_from_file_location(
    "sequenzy_client", Path(__file__).resolve().parent.parent / "app" / "sequenzy.py"
)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
DEFAULT_SEQUENZY_API_URL = _MOD.DEFAULT_SEQUENZY_API_URL
send_via_sequenzy = _MOD.send_via_sequenzy


class _FakeResponse:
    def __init__(self, status: int, body: dict):
        self.status = status
        self._raw = json.dumps(body).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class SequenzyClientTests(unittest.TestCase):
    def test_posts_transactional_html_payload(self):
        captured = {}

        def fake_urlopen(req, timeout=10.0):
            captured["url"] = req.full_url
            captured["method"] = req.get_method()
            captured["auth"] = req.get_header("Authorization")
            captured["body"] = json.loads(req.data.decode("utf-8"))
            return _FakeResponse(200, {"success": True, "emailSendId": "send_123"})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res = send_via_sequenzy(
                api_key="sq_test_key",
                sender="App <noreply@example.com>",
                recipients=["user@example.com"],
                subject="Welcome",
                html_body="<p>Hello</p>",
            )

        self.assertEqual(res["emailSendId"], "send_123")
        self.assertEqual(captured["url"], DEFAULT_SEQUENZY_API_URL)
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["auth"], "Bearer sq_test_key")
        self.assertEqual(
            captured["body"],
            {
                "to": ["user@example.com"],
                "from": "App <noreply@example.com>",
                "subject": "Welcome",
                "body": "<p>Hello</p>",
            },
        )

    def test_escapes_plain_text_when_html_missing(self):
        captured = {}

        def fake_urlopen(req, timeout=10.0):
            captured["body"] = json.loads(req.data.decode("utf-8"))
            return _FakeResponse(200, {"success": True, "emailSendId": "send_456"})

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            send_via_sequenzy(
                api_key="sq_test_key",
                sender="noreply@example.com",
                recipients="user@example.com",
                subject="Plain",
                text_body="Hello <world> & friends",
            )

        self.assertEqual(
            captured["body"]["body"], "<pre>Hello &lt;world&gt; &amp; friends</pre>"
        )

    def test_raises_on_api_error_without_leaking_key(self):
        err_stream = io.BytesIO(json.dumps({"success": False, "error": "Invalid key"}).encode("utf-8"))
        http_err = urllib.error.HTTPError(
            DEFAULT_SEQUENZY_API_URL, 401, "Unauthorized", {}, err_stream
        )

        with patch("urllib.request.urlopen", side_effect=http_err):
            with self.assertRaises(RuntimeError) as ctx:
                send_via_sequenzy(
                    api_key="sq_secret_token",
                    sender="noreply@example.com",
                    recipients="user@example.com",
                    subject="Fail",
                    html_body="<p>Fail</p>",
                )

        self.assertIn("401", str(ctx.exception))
        self.assertNotIn("sq_secret_token", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()

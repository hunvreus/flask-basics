import html
import json
import urllib.error
import urllib.request
from typing import Any

DEFAULT_SEQUENZY_API_URL = "https://api.sequenzy.com/api/v1/transactional/send"


def _plain_text_to_html(text: str) -> str:
    return f"<pre>{html.escape(text)}</pre>"


def send_via_sequenzy(
    *,
    api_key: str,
    sender: str,
    recipients: str | list[str],
    subject: str,
    html_body: str | None = None,
    text_body: str | None = None,
    api_url: str | None = None,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """Send a transactional email through the Sequenzy HTTP API."""
    endpoint = (api_url or "").strip() or DEFAULT_SEQUENZY_API_URL
    body = html_body if html_body else _plain_text_to_html(text_body or "")
    payload = {
        "to": recipients,
        "from": sender,
        "subject": subject,
        "body": body,
    }
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = response.status if getattr(response, "status", None) is not None else response.getcode()
            raw = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        err_raw = exc.read().decode("utf-8", errors="replace")
        err_msg = err_raw
        try:
            parsed = json.loads(err_raw)
            if isinstance(parsed, dict) and parsed.get("error"):
                err_msg = str(parsed["error"])
        except ValueError:
            pass
        raise RuntimeError(f"Sequenzy API error ({exc.code}): {err_msg}") from None

    parsed_body: dict[str, Any] = {}
    if raw:
        try:
            decoded = json.loads(raw)
            if isinstance(decoded, dict):
                parsed_body = decoded
        except ValueError:
            pass

    if not (200 <= int(status) < 300) or parsed_body.get("success") is False:
        err = parsed_body.get("error") or "Request failed"
        raise RuntimeError(f"Sequenzy API error ({status}): {err}")

    return parsed_body

import base64
import html
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OFFERS_PATH = Path("site/offers.json")
API_ROOT = "https://api.github.com"


def request_json(url, payload=None, token=None):
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "umnaya-pokupka-publisher"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method="GET" if data is None else "PUT")
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {details}") from exc


def telegram_send(token, channel, text):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode({
        "chat_id": channel,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": "true",
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"User-Agent": "umnaya-pokupka-publisher"})
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Telegram HTTP {exc.code}: {details}") from exc
    if not result.get("ok"):
        raise RuntimeError(f"Telegram rejected message: {result}")
    return result["result"]["message_id"]


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    channel = os.environ.get("TELEGRAM_CHANNEL_ID", "").strip()
    github_token = os.environ.get("GITHUB_TOKEN", "").strip()
    repository = os.environ.get("GITHUB_REPOSITORY", "").strip()
    branch = os.environ.get("GITHUB_REF_NAME", "main").strip()

    if not token or not channel:
        print("Telegram secrets are not configured; no messages were sent.")
        return 0
    if not github_token or not repository:
        raise RuntimeError("GitHub token or repository context is missing.")

    raw = OFFERS_PATH.read_text(encoding="utf-8")
    offers = json.loads(raw)
    if not isinstance(offers, list):
        raise RuntimeError("site/offers.json must contain a JSON array.")

    changed = False
    for offer in offers:
        if not isinstance(offer, dict):
            continue
        if offer.get("approved") is not True or offer.get("publish_to_telegram") is not True:
            continue
        if offer.get("telegram_posted") is True:
            continue

        title = str(offer.get("title", "")).strip()
        url = str(offer.get("url", "")).strip()
        if not title or not url or not url.startswith(("https://", "http://")):
            print(f"Skipping invalid offer: {offer.get('id', '(no id)')}")
            continue

        description = str(offer.get("description", "")).strip()
        category = str(offer.get("category", "Находка")).strip()
        price = str(offer.get("price", "")).strip()
        lines = [f"<b>{html.escape(title)}</b>", html.escape(description)]
        if price:
            lines.append(f"<b>Цена:</b> {html.escape(price)}")
        lines.extend([f"<i>{html.escape(category)}</i>", f'<a href="{html.escape(url, quote=True)}">Посмотреть предложение</a>'])
        message_id = telegram_send(token, channel, "\n\n".join(line for line in lines if line))
        offer["telegram_posted"] = True
        offer["telegram_message_id"] = message_id
        changed = True
        print(f"Published offer {offer.get('id', title)} as Telegram message {message_id}.")

    if not changed:
        print("No approved, unpublished offers are waiting for Telegram.")
        return 0

    updated = (json.dumps(offers, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    api_url = f"{API_ROOT}/repos/{repository}/contents/{OFFERS_PATH.as_posix()}"
    current = request_json(api_url + "?" + urllib.parse.urlencode({"ref": branch}), token=github_token)
    payload = {
        "message": "Mark Telegram offers as published",
        "content": base64.b64encode(updated).decode("ascii"),
        "sha": current["sha"],
        "branch": branch,
    }
    request_json(api_url, payload=payload, token=github_token)
    print("Updated Telegram publication status in site/offers.json.")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(f"Publisher failed: {error}", file=sys.stderr)
        sys.exit(1)

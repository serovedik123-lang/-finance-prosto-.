import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OFFERS_FILE = Path("site/offers.json")
PUBLISHED_FILE = Path("published.json")
TOKEN = os.environ.get("BOT_TOKEN", "").strip()
CHANNEL_ID = os.environ.get("CHANNEL_ID", "").strip()

if not TOKEN or not CHANNEL_ID:
    print("Missing BOT_TOKEN or CHANNEL_ID repository secrets.")
    sys.exit(1)

try:
    offers = json.loads(OFFERS_FILE.read_text(encoding="utf-8"))
    published = set(json.loads(PUBLISHED_FILE.read_text(encoding="utf-8")))
except Exception as exc:
    print(f"Cannot read offer data: {type(exc).__name__}")
    sys.exit(1)

if not isinstance(offers, list):
    print("site/offers.json must contain a JSON array.")
    sys.exit(1)

def valid_offer(item):
    if not isinstance(item, dict) or item.get("approved") is not True:
        return False
    if not isinstance(item.get("id"), (str, int)) or isinstance(item.get("id"), bool):
        return False
    if not all(isinstance(item.get(k), str) and item[k].strip() for k in ("title", "url")):
        return False
    parsed = urllib.parse.urlparse(item["url"].strip())
    return parsed.scheme in ("https", "http") and bool(parsed.netloc)

sent = 0
for offer in offers:
    if not valid_offer(offer):
        continue
    offer_id = str(offer["id"]).strip()
    if offer_id in published:
        continue

    title = offer["title"].strip()
    description = str(offer.get("description", "")).strip()
    price = str(offer.get("price", "")).strip()
    url = offer["url"].strip()

    lines = [f"🔥 {title}"]
    if description:
        lines.append(description)
    if price:
        lines.append(f"Цена: {price}")
    lines.extend(["", f"👉 Смотреть предложение: {url}", "", "Реклама / партнёрская ссылка, если применимо. Проверяйте цену и условия у продавца."])
    message = "\n".join(lines)

    payload = json.dumps({"chat_id": CHANNEL_ID, "text": message, "disable_web_page_preview": False}).encode("utf-8")
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        print(f"Telegram rejected offer {offer_id}: HTTP {error.code} {details[:300]}")
        sys.exit(1)
    except Exception as error:
        print(f"Telegram request failed: {type(error).__name__}")
        sys.exit(1)

    if not result.get("ok"):
        print(f"Telegram did not accept offer {offer_id}: {result.get('description', 'unknown error')}")
        sys.exit(1)

    published.add(offer_id)
    sent += 1
    print(f"Published offer ID: {offer_id}")

PUBLISHED_FILE.write_text(json.dumps(sorted(published), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Finished. New posts sent: {sent}")

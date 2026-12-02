import json
import os
from pathlib import Path

from flask import Flask, abort, render_template, request

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "local-dev-only-change-before-deploy")


def load_deals():
    path = BASE_DIR / "deals.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


@app.get("/")
def index():
    deals = [item for item in load_deals() if item.get("title") and item.get("url")]
    category = request.args.get("category", "").strip()
    query = request.args.get("q", "").strip().lower()

    if category:
        deals = [item for item in deals if item.get("category") == category]
    if query:
        deals = [
            item for item in deals
            if query in (item.get("title", "") + " " + item.get("description", "")).lower()
        ]

    categories = sorted({
        item.get("category", "Другое")
        for item in load_deals()
        if item.get("title") and item.get("url")
    })
    return render_template(
        "index.html",
        deals=deals,
        categories=categories,
        active_category=category,
        query=request.args.get("q", ""),
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/go/<int:deal_id>")
def go_to_deal(deal_id):
    for deal in load_deals():
        if deal.get("id") == deal_id and deal.get("url", "").startswith(("https://", "http://")):
            from flask import redirect
            return redirect(deal["url"])
    abort(404)


@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)

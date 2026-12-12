from flask import Flask, jsonify, request, send_from_directory
import os
from supabase import create_client
from postgrest.exceptions import APIError
from flask_sec_fetch_csrf import SecFetchCSRF

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
db = create_client(os.environ["supabase_url"], os.environ["supabase_secret_key"])
admin_pass = os.environ["admin_pass"]
COLUMNS = "id,name,category,url"
MAX_REQUESTS = 200
csrf = SecFetchCSRF(app)


@app.get("/")
def root():
    return send_from_directory(".", "index.html")


@app.get("/alive")
def alive():
    return "ok", 200


@app.get("/api/sites")
def list_sites():
    rows = []
    start = 0
    while True:
        chunk = (db.table("sites")
                 .select(COLUMNS)
                 .order("sort_order")
                 .order("id")
                 .range(start, start + 999)
                 .execute()
                 .data)
        rows += chunk
        if len(chunk) < 1000:
            return jsonify(rows)
        start += 1000


@app.post("/api/request")
def send_request():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "何送ってきてんねん"}), 400

    name = body.get("name")
    category = body.get("category")
    url = body.get("url")
    if not (isinstance(name, str) and isinstance(category, str) and isinstance(url, str)):
        return jsonify({"error": "入力が不正"}), 400
    name, category, url = name.strip(), category.strip(), url.strip()
    if not name or not category or len(name) > 100 or len(category) > 100:
        return jsonify({"error": "名前かカテゴリが不正"}), 400
    if not url.startswith(("http://", "https://")) or len(url) > 2048:
        return jsonify({"error": "URLが不正"}), 400

    try:
        if db.table("sites").select("id").eq("url", url).limit(1).execute().data:
            return jsonify({"error": "そのURLはもう載ってる"}), 409
        if len(db.table("requests").select("id").limit(MAX_REQUESTS).execute().data) >= MAX_REQUESTS:
            return jsonify({"error": "いまはリクエストを受け付けてない"}), 429
        db.table("requests").insert({"name": name, "category": category, "url": url}).execute()
    except APIError as e:
        if e.code == "23505":
            return jsonify({"error": "そのURLはもうリクエスト済み"}), 409
        return jsonify({"error": "DBエラー"}), 500
    return jsonify({"ok": True})


@app.post("/api/admin")
def admin():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify({"error": "何送ってきてんねん"}), 400

    if body.get("password") != admin_pass:
        return jsonify({"error": "パスワード違うやないかい"}), 401

    action = body.get("action")
    if action == "verify":
        return jsonify({"ok": True})

    data = {"name": body.get("name"), "category": body.get("category"), "url": body.get("url")}

    try:
        if action == "add":
            order = db.table("sites").select("sort_order").order("sort_order", desc=(body.get("position") != "top")).limit(1).execute().data
            last = order[0]["sort_order"] if order else 0
            data["sort_order"] = last - 1 if body.get("position") == "top" else last + 1
            row = db.table("sites").insert(data).execute().data[0]
            return jsonify({"ok": True, "site": row})

        if action == "update":
            rows = db.table("sites").update(data).eq("id", body.get("id")).execute().data
            if not rows:
                return jsonify({"error": "見つからん"}), 404
            return jsonify({"ok": True, "site": rows[0]})

        if action == "delete":
            db.table("sites").delete().eq("id", body.get("id")).execute()
            return jsonify({"ok": True})

        if action == "requests":
            rows = db.table("requests").select(COLUMNS).order("id").execute().data
            return jsonify({"requests": rows})

        if action == "reject":
            db.table("requests").delete().eq("id", body.get("id")).execute()
            return jsonify({"ok": True})

        if action == "approve":
            found = db.table("requests").select(COLUMNS).eq("id", body.get("id")).limit(1).execute().data
            if not found:
                return jsonify({"error": "見つからん"}), 404
            req = found[0]
            order = db.table("sites").select("sort_order").order("sort_order", desc=True).limit(1).execute().data
            last = order[0]["sort_order"] if order else 0
            try:
                db.table("sites").insert({"name": req["name"], "category": req["category"], "url": req["url"], "sort_order": last + 1}).execute()
            finally:
                db.table("requests").delete().eq("id", req["id"]).execute()
            return jsonify({"ok": True})

    except APIError as e:
        if e.code == "23505":
            return jsonify({"error": "そのURLはもうある"}), 409
        return jsonify({"error": "入力が変かDBエラー"}), 400

    return jsonify({"error": "不正な操作"}), 400


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
from flask import Flask, jsonify, request, send_from_directory
import os
from supabase import create_client
from postgrest.exceptions import APIError
from flask_sec_fetch_csrf import SecFetchCSRF

app = Flask(__name__)
db = create_client(os.environ["supabase_url"], os.environ["supabase_secret_key"])
admin_pass = os.environ["admin_pass"]
COLUMNS = "id,name,category,url"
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

    except APIError as e:
        if e.code == "23505":
            return jsonify({"error": "そのURLはもうある"}), 409
        return jsonify({"error": "入力が変かDBエラー"}), 400

    return jsonify({"error": "不正な操作"}), 400


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
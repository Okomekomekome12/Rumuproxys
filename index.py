from flask import Flask , jsonify , render_template , request , send_from_directory
import os
from supabase import create_client
from flask_sec_fetch_csrf import SecFetchCSRF
app = Flask(__name__)
db = create_client(os.environ["supabase_url"], os.environ["supabase_secret_key"])
admin_pass = os.environ["admin_pass"]
COLUMNS = "id,name,category,url"
csrf = SecFetchCSRF(app)
try:
    @app.route("/", methods=["GET"])
    def root():
        return send_from_directory(".", "index.html")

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

    @app.route("/alive" , methods=["POST"])
    def alive():
        return "ok" , 200
    @app.route("/api/admin" , methods=["POST"])
    def admin_password():
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify({"error": "何送ってきてんねん"}), 400

        password = body.get("password")
        action   = body.get("action")
        if action == "verify":
            if password == admin_pass:
                return jsonify({"ok": True}) , 200
            else:
                return jsonify({"error" : "パスワード違うやないかい"}) , 401
        else:
            return jsonify({"error" : "不正な操作"}) , 400
except Exception as e:
    print(e)
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

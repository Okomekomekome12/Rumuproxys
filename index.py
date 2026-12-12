from flask import Flask , jsonify , render_template , request
import os
from supabase import create_client
from flask_sec_fetch_csrf import SecFetchCSRF
app = Flask(__name__)
db = create_client(os.environ["supabase_url"], os.environ["supabase_secret_key"])
admin_pass = os.environ["admin_pass"]
COLUMNS = "id,name,category,url"
csrf = SecFetchCSRF(app)

@app.route("/", methods=["GET"])
def root():
    return render_template("index")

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
    return 200
@app.route("/admin/pass" , methods=["POST"])
def check_admin():
    admin_pass_from_site = request.headers.get()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

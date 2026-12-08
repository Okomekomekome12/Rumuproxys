from flask import Flask , jsonify , render_template
from dotenv import load_dotenv
import os
from supabase import create_client
app = Flask(__name__)
load_dotenv()
db = create_client(os.environ["supabase_url"], os.environ["supabase_secret_key"])
admin_pass = os.environ["admin_pass"]
COLUMNS = "id,name,category,url"

@app.route("/", methods=["GET"])
def root():
    return render_template("index")

@app.get("/api/sites")
def list_sites():
    rows, start = [], 0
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


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

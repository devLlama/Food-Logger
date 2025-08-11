from flask import Flask, render_template, request, redirect, url_for
import openfoodfacts
import csv
from datetime import datetime
import os

app = Flask(__name__)

LOG_PATH = "food_log.csv"
FIELDNAMES = ["utc_iso", "query", "product_name", "grams", "kcal", "protein_g", "carbs_g", "fat_g"]

api = openfoodfacts.API(user_agent="MyFoodLogger/1.0")
if not os.path.exists(LOG_PATH):
    with open(LOG_PATH, "w", newline="", encoding="utf-8") as file:
        csv.DictWriter(file, fieldnames=FIELDNAMES).writeheader()

def read_log():
    if not os.path.exists(LOG_PATH):
        return []
    with open(LOG_PATH, "r", newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))

def add_log_entry(query, grams, name, kcal, protein, carbs, fat):
    with open(LOG_PATH, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writerow({
            "utc_iso": datetime.utcnow().isoformat(),
            "query": query,
            "product_name": name,
            "grams": grams,
            "kcal": f"{kcal:.1f}" if kcal is not None else "",
            "protein_g": f"{protein:.1f}" if protein is not None else "",
            "carbs_g": f"{carbs:.1f}" if carbs is not None else "",
            "fat_g": f"{fat:.1f}" if fat is not None else "",
        })

def search_food(user_input, grams):
    grams = float(grams)
    product = None

    if user_input.isdigit():
        resp = api.product.get(user_input, fields=["product_name", "nutriments"])
        product = resp.get("product")
    else:
        results = api.product.text_search(user_input, page_size=1).get("products", [])
        product = results[0] if results else None

    if not product:
        return None

    name = product.get("product_name") or product.get("generic_name", "Unknown").strip()
    nutr = product.get("nutriments", {})
    e100 = nutr.get("energy-kcal_100g") or nutr.get("energy_100g") or 0
    prot100 = nutr.get("proteins_100g") or 0
    carbs100 = nutr.get("carbohydrates_100g") or 0
    fat100 = nutr.get("fat_100g") or 0

    calc = lambda x: float(x) * grams / 100 if x is not None else None
    return {
        "name": name,
        "grams": grams,
        "kcal": calc(e100),
        "protein": calc(prot100),
        "carbs": calc(carbs100),
        "fat": calc(fat100)
    }

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        query = request.form.get("query").strip()
        grams = request.form.get("grams", "100").strip()
        if query:
            data = search_food(query, grams)
            if data:
                add_log_entry(query, data["grams"], data["name"], data["kcal"], data["protein"], data["carbs"], data["fat"])
            else:
                return render_template("index.html", log=read_log(), error="No match found.")
        return redirect(url_for("index"))

    return render_template("index.html", log=read_log())

if __name__ == "__main__":
    app.run(debug=True)

import openfoodfacts
import csv
from datetime import datetime
import os

LOG_PATH = "food_log.csv"
FIELDNAMES = ["utc_iso", "query", "product_name", "grams", "kcal", "protein_g", "carbs_g", "fat_g"]

api = openfoodfacts.API(user_agent="MyFoodLogger/1.0")
needs_header = not os.path.exists(LOG_PATH)

def view_log():
    #Display all logged food entries.
    try:
        with open(LOG_PATH, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file, fieldnames=FIELDNAMES)
            for row in reader:
                print(f"{row['utc_iso']} - {row['product_name']} ({row['grams']}g): "
                      f"{row['kcal']} kcal, {row['protein_g']}g protein, "
                      f"{row['carbs_g']}g carbs, {row['fat_g']}g fat")
    except FileNotFoundError:
        print("No log file found. Start logging food items first.")

def log_food():
    #Log a new food entry.
    user_input = input("\nEnter food name or barcode: ").strip()
    if not user_input:
        return

    qty = input("Quantity in grams [100]: ").strip() or "100"
    try:
        grams = float(qty)
    except ValueError:
        print("Invalid number, using 100 g.")
        grams = 100.0

    # Lookup: barcode if all digits, otherwise text search
    product = None
    if user_input.isdigit():
        resp = api.product.get(user_input, fields=["product_name", "nutriments"])
        product = resp.get("product")
    else:
        results = api.product.text_search(user_input, page_size=1).get("products", [])
        product = results[0] if results else None

    if not product:
        print("No match found.")
        return

    name = product.get("product_name") or product.get("generic_name", "Unknown").strip()
    nutr = product.get("nutriments", {})
    e100 = nutr.get("energy-kcal_100g") or nutr.get("energy_100g") or 0
    prot100 = nutr.get("proteins_100g") or 0
    carbs100 = nutr.get("carbohydrates_100g") or 0
    fat100 = nutr.get("fat_100g") or 0

    calc = lambda x: float(x) * grams / 100 if x is not None else None
    kcal = calc(e100)
    protein = calc(prot100)
    carbs = calc(carbs100)
    fat = calc(fat100)

    with open(LOG_PATH, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        if needs_header:
            writer.writeheader()
        writer.writerow({
            "utc_iso": datetime.utcnow().isoformat(),
            "query": user_input,
            "product_name": name,
            "grams": grams,
            "kcal": f"{kcal:.1f}" if kcal is not None else "",
            "protein_g": f"{protein:.1f}" if protein is not None else "",
            "carbs_g": f"{carbs:.1f}" if carbs is not None else "",
            "fat_g": f"{fat:.1f}" if fat is not None else "",
        })

    print(f"\n{name}")
    print(f"  → {grams:.0f}g = {kcal:.1f} kcal, "
          f"{protein or 0:.1f}g protein, "
          f"{carbs or 0:.1f}g carbs, {fat or 0:.1f}g fat")

def main():
    print("Food Logger — type 'exit' to quit or 'view' to see all logged foods.")
    while True:
        user_input = input("\nEnter command: ").strip().lower()
        if user_input == "exit":
            break
        elif user_input == "view":
            view_log()
        else:
            log_food()

if __name__ == "__main__":
    main()

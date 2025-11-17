import json
import csv
import os

data = {}

def df_csv(file_path, table_name, delimiter=","):
    """Lit un fichier CSV et ajoute son contenu dans data[table_name]"""
    records = []
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter=delimiter)
            for row in reader:
                cleaned_row = {k.strip(): (v.strip() if v else "") for k, v in row.items()}
                records.append(cleaned_row)
    if records:
        data[table_name] = records

def df_save(output_file):
    """Sauvegarde le dictionnaire data au format JSON"""
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)
    print(f"✅ Conversion terminée ! Le fichier {output_file} contient : {', '.join(data.keys())}")

if __name__ == "__main__": 
    # Nom du fichier CSV
    csv_file = "restaurants.csv"
    output_file = "restaurants.json"

    # Lecture du CSV
    df_csv(csv_file, "restaurants", delimiter=",")

    # Sauvegarde en JSON
    df_save(output_file)


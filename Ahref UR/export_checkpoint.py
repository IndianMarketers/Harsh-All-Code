import csv
import json

INPUT_CSV = "input.csv"
OUTPUT_CSV = "ahrefs_page_ur_output.csv"
CHECKPOINT_FILE = "ahrefs_checkpoint.json"

try:
    with open(CHECKPOINT_FILE, 'r') as f:
        checkpoint_data = json.load(f)
except Exception:
    checkpoint_data = {}

rows = []
with open(INPUT_CSV, 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames
    if "Page UR" not in fieldnames:
        fieldnames.append("Page UR")
        
    for row in reader:
        url = row.get('Page Url')
        if url in checkpoint_data and checkpoint_data[url]['status'] == 'SUCCESS':
            row['Page UR'] = checkpoint_data[url]['ur']
        rows.append(row)

with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print(f"Successfully exported {len([x for x in checkpoint_data.values() if x['status'] == 'SUCCESS'])} extracted scores to {OUTPUT_CSV}")

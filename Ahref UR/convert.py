import csv
from openpyxl import load_workbook
import sys

try:
    wb = load_workbook('input.xlsx')
    ws = wb.active
    with open('input.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerows(ws.values)
    print("Successfully converted input.xlsx to input.csv")
except Exception as e:
    print(f"Error converting file: {e}")
    sys.exit(1)

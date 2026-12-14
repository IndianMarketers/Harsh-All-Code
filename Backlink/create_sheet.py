import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Create workbook and select active worksheet
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Process Sheet"

# Define colors and fonts
dark_blue_fill = PatternFill(start_color="002060", end_color="002060", fill_type="solid")
green_fill = PatternFill(start_color="00FF00", end_color="00FF00", fill_type="solid")

white_bold_font = Font(color="FFFFFF", bold=True)
black_bold_font = Font(color="000000", bold=True)
black_font = Font(color="000000")

center_aligned = Alignment(horizontal="center", vertical="center")
left_aligned_wrap = Alignment(horizontal="left", vertical="center", wrap_text=True)
left_aligned = Alignment(horizontal="left", vertical="center")

thin_border = Border(
    left=Side(style='thin'), 
    right=Side(style='thin'), 
    top=Side(style='thin'), 
    bottom=Side(style='thin')
)

# Set column widths
ws.column_dimensions['A'].width = 25
ws.column_dimensions['B'].width = 120
ws.column_dimensions['C'].width = 10
ws.column_dimensions['D'].width = 15

# Row 1: Title
ws.merge_cells('A1:D1')
ws['A1'] = "SEMRUSH BACKLINK EXPORTER"
ws['A1'].font = black_bold_font
ws['A1'].alignment = center_aligned

# Row 2: Objective Header
ws.merge_cells('A2:D2')
ws['A2'] = "Objective"
ws['A2'].fill = dark_blue_fill
ws['A2'].font = white_bold_font
ws['A2'].alignment = center_aligned

# Row 3: Objective Text
ws.merge_cells('A3:D3')
ws['A3'] = "Build an automated Playwright scraper that reads domains, utilizes a persistent profile to stay logged into SEMrush, extracts backlink reports (Links per ref. domain = 1), and saves the CSV exports locally while tracking progress."
ws['A3'].font = black_font
ws['A3'].alignment = left_aligned_wrap
ws.row_dimensions[3].height = 30 # Make it a bit taller

# Row 4: Column Headers
headers = ["Process Sheet", "Steps to achieve", "Harsh", "Comment"]
for col_num, header in enumerate(headers, 1):
    cell = ws.cell(row=4, column=col_num)
    cell.value = header
    cell.fill = dark_blue_fill
    cell.font = white_bold_font
    if header == "Harsh":
        cell.alignment = center_aligned
    else:
        cell.alignment = left_aligned
    cell.border = thin_border

# Data Rows
data = [
    ("Input Setup", "Setup domains.xlsx to accept a list of target domains. The script reads the first column to identify URLs to process."),
    ("Scraper Core - Setup", "Implement Playwright with a persistent Chromium context (chrome_profile) to bypass login issues and ensure session persistence. Block unnecessary resources to speed up load times."),
    ("Authentication", "Develop logic to wait for the user to manually verify login on SEMrush before proceeding, ensuring the session is fully authenticated."),
    ("Navigation & Extraction", "Iterate through domains and navigate directly to the Backlinks Analytics report. Detect empty states ('No backlinks') automatically."),
    ("Filtering Logic", "Automatically apply the 'Links per ref. domain = 1' filter. Include fallback logic to prompt the user if the UI changes or filter fails."),
    ("Output Layer", "Trigger the 'Export' button, download results as a CSV, and save to the local 'csv' folder. Sanitize domain names to avoid Windows file path limits."),
    ("Tracking & Resilience", "Log progress incrementally in 'export_log.csv' after each domain to prevent data loss. Resume seamlessly on restart and retry failures up to 3 times.")
]

current_row = 5
for step, desc in data:
    # Col A: Process Sheet
    cell_a = ws.cell(row=current_row, column=1)
    cell_a.value = step
    cell_a.font = black_bold_font
    cell_a.alignment = left_aligned
    cell_a.border = thin_border
    
    # Col B: Steps to achieve
    cell_b = ws.cell(row=current_row, column=2)
    cell_b.value = desc
    cell_b.font = black_font
    cell_b.alignment = left_aligned_wrap
    cell_b.border = thin_border
    
    # Col C: Harsh (Status)
    cell_c = ws.cell(row=current_row, column=3)
    cell_c.value = "done"
    cell_c.fill = green_fill
    cell_c.font = black_font
    cell_c.alignment = center_aligned
    cell_c.border = thin_border
    
    # Col D: Comment
    cell_d = ws.cell(row=current_row, column=4)
    cell_d.border = thin_border
    
    # Set row height to accommodate wrapped text
    ws.row_dimensions[current_row].height = 45
    
    current_row += 1

# Apply borders to Row 1, 2, 3 as well
for r in range(1, 4):
    for c in range(1, 5):
        ws.cell(row=r, column=c).border = thin_border

wb.save("Project_Process_Sheet.xlsx")
print("Spreadsheet 'Project_Process_Sheet.xlsx' generated successfully.")

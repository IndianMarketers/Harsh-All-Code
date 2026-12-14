import pandas as pd
import sys
import os
import glob

def process_gsc_file(input_file):
    # Determine file type and load data
    print(f"Processing file: {input_file}")
    
    df = None
    if input_file.lower().endswith('.csv'):
        df = pd.read_csv(input_file)
    elif input_file.lower().endswith('.xlsx'):
        # Automatically detect the relevant worksheet
        xls = pd.ExcelFile(input_file)
        found = False
        for sheet_name in xls.sheet_names:
            temp_df = pd.read_excel(xls, sheet_name=sheet_name)
            cols = [str(c).strip().lower() for c in temp_df.columns]
            if 'top pages' in cols and 'position' in cols:
                df = temp_df
                found = True
                print(f"Found relevant data in worksheet: '{sheet_name}'")
                break
        
        if not found:
            print(f"Error: Neither 'Top pages' nor 'Position' columns were found in any worksheet of {input_file}.")
            sys.exit(1)
    else:
        print("Error: Unsupported file format. Please provide a .csv or .xlsx file.")
        sys.exit(1)

    # Normalize column names to find the exact names
    col_mapping = {str(c).strip().lower(): c for c in df.columns}
    top_pages_col = col_mapping.get('top pages')
    position_col = col_mapping.get('position')

    if not top_pages_col or not position_col:
        missing = []
        if not top_pages_col: missing.append("Top pages")
        if not position_col: missing.append("Position")
        print(f"Error: Missing required column(s): {', '.join(missing)}")
        sys.exit(1)

    # Ignore completely blank rows
    df = df.dropna(how='all')

    # Cities in exactly this order
    cities = [
        "Mumbai",
        "pune",
        "Chennai",
        "Bangalore",
        "New Delhi",
        "Hyderabad",
        "Patiala",
        "Ludhiana",
        "Chandigarh",
        "Gurugram",
        "Noida",
        "Ahmedabad",
        "Jalandhar"
    ]

    results = []

    for city in cities:
        city_slug = city.lower().replace(" ", "-")
        target_url = f"https://www.barbequenation.com/restaurants/{city_slug}"
        
        match_found = False
        position_value = "Not Found"
        
        # Iterate over rows to find exact match
        for index, row in df.iterrows():
            source_url = str(row[top_pages_col]).strip()
            
            # Match based on exact URL after harmless normalization
            # Removing a single trailing "/" ONLY if the target URL and source URL differ solely because of that trailing slash
            # treating http/https consistently if necessary (but target_url uses https, so we match exactly or change http to https if it matches otherwise)
            
            # Let's normalize source_url
            norm_source_url = source_url
            if norm_source_url.startswith("http://"):
                norm_source_url = "https://" + norm_source_url[7:]
                
            if norm_source_url == target_url or norm_source_url == target_url + '/' or norm_source_url + '/' == target_url:
                match_found = True
                val = row[position_col]
                if pd.isna(val) or str(val).strip() == '':
                    position_value = "Blank"
                else:
                    position_value = val
                break
                
        results.append({
            "City": city,
            "URL": target_url,
            "Position": position_value
        })

    # Create final dataframe
    output_df = pd.DataFrame(results)

    # Write to Excel
    output_filename = "Barbeque_Nation_City_Positions.xlsx"
    
    # We use openpyxl to format the header row clearly and freeze it
    with pd.ExcelWriter(output_filename, engine='openpyxl') as writer:
        output_df.to_excel(writer, sheet_name='City Positions', index=False)
        
        workbook  = writer.book
        worksheet = writer.sheets['City Positions']
        
        from openpyxl.styles import Font, PatternFill, Border, Side
        
        # Format header
        header_font = Font(bold=True)
        header_fill = PatternFill(start_color='D7E4BC', end_color='D7E4BC', fill_type='solid')
        thin_border = Border(left=Side(style='thin'), 
                             right=Side(style='thin'), 
                             top=Side(style='thin'), 
                             bottom=Side(style='thin'))
                             
        for cell in worksheet[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.border = thin_border
            
        # Set column widths
        worksheet.column_dimensions['A'].width = 15
        worksheet.column_dimensions['B'].width = 60
        worksheet.column_dimensions['C'].width = 15
        
        # Freeze the header row
        worksheet.freeze_panes = 'A2'
    
    print(f"Successfully generated {output_filename}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
        process_gsc_file(input_file)
    else:
        # Find first xlsx or csv in current dir
        files = glob.glob('*.xlsx') + glob.glob('*.csv')
        # exclude the output file
        files = [f for f in files if f != "Barbeque_Nation_City_Positions.xlsx" and not f.startswith("~$")]
        if not files:
            print("No .xlsx or .csv files found in the current directory.")
            sys.exit(1)
        process_gsc_file(files[0])

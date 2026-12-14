import pandas as pd
import argparse
import os
import sys

def extract_slug(url):
    """Extracts the slug from a URL (the part after the last '/')."""
    if pd.isna(url) or not isinstance(url, str):
        return url
    
    url = url.strip()
    if not url:
        return url
        
    # Remove trailing slash if present
    if url.endswith('/'):
        url = url[:-1]
        
    # Extract the part after the last '/'
    return url.split('/')[-1]

def process_file(input_file, output_file=None):
    """Reads a file, adds a Slug column, and saves it."""
    # Check file extension to determine how to read it
    _, ext = os.path.splitext(input_file)
    ext = ext.lower()
    
    try:
        if ext == '.csv':
            df = pd.read_csv(input_file)
        elif ext in ['.xlsx', '.xls']:
            df = pd.read_excel(input_file)
        else:
            print(f"Error: Unsupported file format '{ext}'. Please use .csv or .xlsx")
            sys.exit(1)
            
        print(f"Successfully read {len(df)} rows from {input_file}")
        
    except Exception as e:
        print(f"Error reading file {input_file}: {e}")
        sys.exit(1)
        
    # Check if 'Address' column exists
    if 'Address' not in df.columns:
        print("Error: The input file does not contain a column named 'Address'.")
        print(f"Available columns: {', '.join(df.columns)}")
        sys.exit(1)
        
    # Extract slugs and add new column
    print("Extracting slugs...")
    df['Slug'] = df['Address'].apply(extract_slug)
    
    # Determine output filename if not provided
    if not output_file:
        base_name, ext = os.path.splitext(input_file)
        output_file = f"{base_name}_with_slugs{ext}"
        
    # Save the file
    try:
        if ext == '.csv':
            df.to_csv(output_file, index=False)
        elif ext in ['.xlsx', '.xls']:
            df.to_excel(output_file, index=False)
            
        print(f"Success! Output saved to {output_file}")
        
    except Exception as e:
        print(f"Error saving file {output_file}: {e}")
        sys.exit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract slugs from URLs in an 'Address' column.")
    parser.add_argument("input_file", help="Path to the input Excel (.xlsx) or CSV file")
    parser.add_argument("-o", "--output_file", help="Path to the output file (optional)")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input_file):
        print(f"Error: File '{args.input_file}' not found.")
        sys.exit(1)
        
    process_file(args.input_file, args.output_file)

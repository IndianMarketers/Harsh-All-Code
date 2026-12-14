import openpyxl

class ExcelHandler:
    def __init__(self, file_path):
        self.file_path = file_path
        self.workbook = openpyxl.load_workbook(file_path)
        # Assume first sheet
        self.sheet = self.workbook.active

    def get_keywords(self):
        """Yields (row_index, keyword) starting from row 2 until empty."""
        for row_idx in range(2, self.sheet.max_row + 2):
            cell_value = self.sheet.cell(row=row_idx, column=1).value
            if not cell_value:
                # If we encounter an empty cell in column A, we assume we reached the end.
                break
            # Only process if keyword is a string and not empty after stripping
            if isinstance(cell_value, str) and cell_value.strip():
                yield row_idx, cell_value.strip()

    def update_competitor_data(self, row_idx, comp_index, url, density):
        """
        Updates the row for a given competitor (1, 2, or 3).
        comp_index 1: Density in B (2), URL in C (3)
        comp_index 2: Density in D (4), URL in E (5)
        comp_index 3: Density in F (6), URL in G (7)
        """
        if comp_index == 1:
            den_col, url_col = 2, 3
        elif comp_index == 2:
            den_col, url_col = 4, 5
        elif comp_index == 3:
            den_col, url_col = 6, 7
        else:
            raise ValueError("Competitor index must be 1, 2, or 3")

        self.sheet.cell(row=row_idx, column=url_col, value=url)
        self.sheet.cell(row=row_idx, column=den_col, value=density)

    def update_average_density(self, row_idx, average):
        """Updates the average density in column H (8)."""
        self.sheet.cell(row=row_idx, column=8, value=average)

    def save(self):
        self.workbook.save(self.file_path)

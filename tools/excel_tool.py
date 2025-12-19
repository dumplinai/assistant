"""Excel tool for creating and manipulating Excel spreadsheets."""

import os
import json
from typing import Optional, Type, List, Dict, Any, Union
from pathlib import Path
from datetime import datetime

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.chart import BarChart, LineChart, PieChart, Reference
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


class CreateExcelInput(BaseModel):
    """Input schema for creating an Excel file."""
    filename: str = Field(description="Name of the Excel file to create (without path)")
    data: List[List[Any]] = Field(
        description="2D list of data where first row is headers. Example: [['Name', 'Age'], ['John', 30], ['Jane', 25]]"
    )
    sheet_name: str = Field(default="Sheet1", description="Name of the worksheet")
    auto_format: bool = Field(
        default=True,
        description="Whether to auto-format with headers styled and column widths adjusted"
    )


class AddSheetInput(BaseModel):
    """Input schema for adding a sheet to an existing Excel file."""
    filepath: str = Field(description="Path to existing Excel file")
    sheet_name: str = Field(description="Name of the new worksheet")
    data: List[List[Any]] = Field(
        description="2D list of data where first row is headers"
    )


class CreateExcelTool(BaseTool):
    """Tool for creating Excel spreadsheets with data."""

    name: str = "create_excel"
    description: str = """Create an Excel spreadsheet with data.

    Use this tool when you need to:
    - Create a new Excel file with tabular data
    - Export query results to an Excel spreadsheet
    - Generate reports in Excel format

    The data should be a 2D list where the first row contains column headers.
    Example: [['Name', 'Age', 'City'], ['John', 30, 'NYC'], ['Jane', 25, 'LA']]

    Returns the file path of the created Excel file.
    """
    args_schema: Type[BaseModel] = CreateExcelInput

    def _run(
        self,
        filename: str,
        data: List[List[Any]],
        sheet_name: str = "Sheet1",
        auto_format: bool = True
    ) -> str:
        """Create an Excel file with the provided data."""

        if not OPENPYXL_AVAILABLE:
            return "Error: openpyxl library is not installed. Please install it with: pip install openpyxl"

        if not data or len(data) == 0:
            return "Error: No data provided to create Excel file"

        try:
            # Create exports directory
            exports_dir = Path(__file__).parent.parent / "exports"
            exports_dir.mkdir(exist_ok=True)

            # Ensure filename has .xlsx extension
            if not filename.endswith('.xlsx'):
                filename += '.xlsx'

            filepath = exports_dir / filename

            # Create workbook and worksheet
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = sheet_name

            # Write data
            for row_idx, row in enumerate(data, 1):
                for col_idx, value in enumerate(row, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)

            if auto_format and len(data) > 0:
                # Style header row
                header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
                header_font = Font(bold=True, color="FFFFFF")
                header_alignment = Alignment(horizontal="center")

                for col_idx in range(1, len(data[0]) + 1):
                    cell = ws.cell(row=1, column=col_idx)
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = header_alignment

                # Auto-adjust column widths
                for col_idx, column_cells in enumerate(ws.columns, 1):
                    max_length = 0
                    column_letter = get_column_letter(col_idx)
                    for cell in column_cells:
                        try:
                            cell_length = len(str(cell.value)) if cell.value else 0
                            if cell_length > max_length:
                                max_length = cell_length
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    ws.column_dimensions[column_letter].width = adjusted_width

                # Add borders
                thin_border = Border(
                    left=Side(style='thin'),
                    right=Side(style='thin'),
                    top=Side(style='thin'),
                    bottom=Side(style='thin')
                )
                for row in ws.iter_rows(min_row=1, max_row=len(data), min_col=1, max_col=len(data[0])):
                    for cell in row:
                        cell.border = thin_border

            # Save workbook
            wb.save(filepath)

            return f"Excel file created successfully: {filepath}\nRows: {len(data)} (including header)\nColumns: {len(data[0]) if data else 0}"

        except Exception as e:
            return f"Error creating Excel file: {str(e)}"

    async def _arun(self, *args, **kwargs) -> str:
        """Async version - just calls sync version."""
        return self._run(*args, **kwargs)


class CreateExcelFromDictTool(BaseTool):
    """Tool for creating Excel spreadsheets from list of dictionaries."""

    name: str = "create_excel_from_records"
    description: str = """Create an Excel spreadsheet from a list of dictionaries/records.

    Use this tool when you have data in dictionary format, like:
    [{"name": "John", "age": 30}, {"name": "Jane", "age": 25}]

    The dictionary keys will become column headers.
    Returns the file path of the created Excel file.
    """

    def _run(
        self,
        filename: str,
        records: List[Dict[str, Any]],
        sheet_name: str = "Sheet1"
    ) -> str:
        """Create an Excel file from a list of dictionaries."""

        if not OPENPYXL_AVAILABLE:
            return "Error: openpyxl library is not installed. Please install it with: pip install openpyxl"

        if not records or len(records) == 0:
            return "Error: No records provided to create Excel file"

        try:
            # Extract headers from first record
            headers = list(records[0].keys())

            # Convert to 2D list
            data = [headers]
            for record in records:
                row = [record.get(key, '') for key in headers]
                data.append(row)

            # Use CreateExcelTool to create the file
            create_tool = CreateExcelTool()
            return create_tool._run(filename, data, sheet_name, auto_format=True)

        except Exception as e:
            return f"Error creating Excel file: {str(e)}"

    async def _arun(self, *args, **kwargs) -> str:
        """Async version - just calls sync version."""
        return self._run(*args, **kwargs)


class AddSheetToExcelTool(BaseTool):
    """Tool for adding a new sheet to an existing Excel file."""

    name: str = "add_excel_sheet"
    description: str = """Add a new worksheet to an existing Excel file.

    Use this tool when you need to add another sheet of data to an existing Excel file.
    """
    args_schema: Type[BaseModel] = AddSheetInput

    def _run(
        self,
        filepath: str,
        sheet_name: str,
        data: List[List[Any]]
    ) -> str:
        """Add a new sheet to an existing Excel file."""

        if not OPENPYXL_AVAILABLE:
            return "Error: openpyxl library is not installed"

        if not os.path.exists(filepath):
            return f"Error: File not found: {filepath}"

        try:
            wb = openpyxl.load_workbook(filepath)
            ws = wb.create_sheet(title=sheet_name)

            # Write data
            for row_idx, row in enumerate(data, 1):
                for col_idx, value in enumerate(row, 1):
                    ws.cell(row=row_idx, column=col_idx, value=value)

            # Apply formatting
            if len(data) > 0:
                header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
                header_font = Font(bold=True, color="FFFFFF")

                for col_idx in range(1, len(data[0]) + 1):
                    cell = ws.cell(row=1, column=col_idx)
                    cell.fill = header_fill
                    cell.font = header_font

            wb.save(filepath)
            return f"Sheet '{sheet_name}' added successfully to {filepath}"

        except Exception as e:
            return f"Error adding sheet: {str(e)}"

    async def _arun(self, *args, **kwargs) -> str:
        """Async version - just calls sync version."""
        return self._run(*args, **kwargs)


class ReadExcelTool(BaseTool):
    """Tool for reading data from an Excel file."""

    name: str = "read_excel"
    description: str = """Read data from an Excel spreadsheet.

    Use this tool when you need to read existing Excel files.
    Returns the data as a 2D list.
    """

    def _run(
        self,
        filepath: str,
        sheet_name: Optional[str] = None
    ) -> str:
        """Read data from an Excel file."""

        if not OPENPYXL_AVAILABLE:
            return "Error: openpyxl library is not installed"

        if not os.path.exists(filepath):
            return f"Error: File not found: {filepath}"

        try:
            wb = openpyxl.load_workbook(filepath)

            if sheet_name:
                if sheet_name not in wb.sheetnames:
                    return f"Error: Sheet '{sheet_name}' not found. Available sheets: {wb.sheetnames}"
                ws = wb[sheet_name]
            else:
                ws = wb.active

            # Read all data
            data = []
            for row in ws.iter_rows():
                row_data = [cell.value for cell in row]
                data.append(row_data)

            # Return as JSON for easy parsing
            return json.dumps({
                "sheet_name": ws.title,
                "available_sheets": wb.sheetnames,
                "rows": len(data),
                "columns": len(data[0]) if data else 0,
                "data": data
            }, indent=2, default=str)

        except Exception as e:
            return f"Error reading Excel file: {str(e)}"

    async def _arun(self, *args, **kwargs) -> str:
        """Async version - just calls sync version."""
        return self._run(*args, **kwargs)

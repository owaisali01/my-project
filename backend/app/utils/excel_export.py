import io
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill
from app.schemas.menu import MenuOut

def generate_excel(menu: MenuOut) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Menu"

    # Headers
    headers = ["Category", "Name", "Description", "Price", "Tags", "Upsell", "Image"]
    ws.append(headers)

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="F97316", end_color="F97316", fill_type="solid")
    
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    # Data
    for item in menu.items:
        ws.append([
            item.category or "",
            item.name or "",
            item.description or "",
            item.price if item.price is not None else "",
            item.tags or "",
            item.upsell or "",
            item.image_filename or ""
        ])

    # Save to buffer
    buffer = io.BytesIO()
    wb.save(buffer)
    excel_bytes = buffer.getvalue()
    buffer.close()
    return excel_bytes

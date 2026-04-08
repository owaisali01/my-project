import io
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from app.schemas.menu import MenuOut


def generate_pdf(menu: MenuOut) -> bytes:
    """
    Generates a PDF bytes object for the given menu using ReportLab.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter,
                            rightMargin=40, leftMargin=40,
                            topMargin=40, bottomMargin=18)
    
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor("#F97316"), # App brand color
        alignment=1, # Center
        spaceAfter=20
    )
    
    category_style = ParagraphStyle(
        'CategoryStyle',
        parent=styles['Heading2'],
        fontSize=18,
        textColor=colors.HexColor("#333333"),
        spaceBefore=15,
        spaceAfter=10,
        borderPadding=5,
        fontName="Helvetica-Bold"
    )
    
    item_title_style = ParagraphStyle(
        'ItemTitle',
        parent=styles['Normal'],
        fontSize=12,
        fontName="Helvetica-Bold",
        textColor=colors.black,
        spaceAfter=4
    )
    
    item_desc_style = ParagraphStyle(
        'ItemDesc',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor("#555555"),
        spaceAfter=2
    )
    
    item_price_style = ParagraphStyle(
        'ItemPrice',
        parent=styles['Normal'],
        fontSize=11,
        fontName="Helvetica-Bold",
        textColor=colors.HexColor("#F97316"),
        alignment=2 # Right align
    )

    upsell_style = ParagraphStyle(
        'Upsell',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor("#2E7D32"), # Green
        fontName="Helvetica-Oblique",
        spaceAfter=10
    )

    story = []
    
    # Header
    story.append(Paragraph(menu.title.upper(), title_style))
    if menu.cuisine:
        story.append(Paragraph(f"Cuisine: {menu.cuisine}", styles['Normal']))
        story.append(Spacer(1, 10))

    # Group items by category
    categories = {}
    for item in menu.items:
        cat = item.category or "Other"
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(item)
    
    for cat, items in categories.items():
        story.append(Paragraph(cat.upper(), category_style))
        for it in items:
            story.append(Paragraph(it.name, item_title_style))
            if it.description:
                story.append(Paragraph(it.description, item_desc_style))
            
            # Use inline price if possible, or right align.
            price_str = f"${it.price:.2f}" if it.price else "Market Price"
            story.append(Paragraph(price_str, item_price_style))
            
            if it.upsell:
                story.append(Paragraph(f"Chef Suggests: {it.upsell}", upsell_style))
            
            story.append(Spacer(1, 10))

    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes

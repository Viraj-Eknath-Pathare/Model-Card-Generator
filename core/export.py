import os
import json
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, ListFlowable, ListItem
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def export_pdf(card_json_str: str, sheet_json_str: str, filename: str) -> str:
    doc = SimpleDocTemplate(filename, pagesize=A4)
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'TitleStyle', parent=styles['Heading1'], fontSize=20, spaceAfter=20, textColor=colors.HexColor("#1E3A8A")
    )
    heading_style = ParagraphStyle(
        'HeadingStyle', parent=styles['Heading2'], fontSize=14, spaceBefore=15, spaceAfter=10, textColor=colors.HexColor("#333333")
    )
    body_style = ParagraphStyle(
        'BodyStyle', parent=styles['Normal'], fontSize=11, spaceAfter=10, leading=14
    )

    story = []
    
    # Parse JSON
    try:
        card = json.loads(card_json_str)
        sheet = json.loads(sheet_json_str)
    except json.JSONDecodeError:
        # Fallback if parsing fails
        story.append(Paragraph("Failed to parse JSON data.", body_style))
        doc.build(story)
        return filename

    # --- Build Model Card ---
    story.append(Paragraph("Model Card", title_style))
    
    story.append(Paragraph("Model Details", heading_style))
    story.append(Paragraph(card.get("model_details", "Not specified"), body_style))
    
    story.append(Paragraph("Intended Use", heading_style))
    story.append(Paragraph(card.get("intended_use", "Not specified"), body_style))
    
    story.append(Paragraph("Limitations", heading_style))
    limitations = card.get("limitations", [])
    if limitations:
        items = [ListItem(Paragraph(lim, body_style)) for lim in limitations]
        story.append(ListFlowable(items, bulletType='bullet'))
    else:
        story.append(Paragraph("None specified.", body_style))
        
    story.append(Paragraph("Ethical Considerations", heading_style))
    ethics = card.get("ethical_considerations", [])
    if ethics:
        items = [ListItem(Paragraph(eth, body_style)) for eth in ethics]
        story.append(ListFlowable(items, bulletType='bullet'))
    else:
        story.append(Paragraph("None specified.", body_style))

    # --- Build Datasheet ---
    story.append(Paragraph("Datasheet", title_style))
    
    story.append(Paragraph("Motivation", heading_style))
    story.append(Paragraph(sheet.get("motivation", "Not specified"), body_style))
    
    story.append(Paragraph("Composition", heading_style))
    story.append(Paragraph(sheet.get("composition", "Not specified"), body_style))
    
    story.append(Paragraph("Collection Process", heading_style))
    story.append(Paragraph(sheet.get("collection_process", "Not specified"), body_style))
    
    story.append(Paragraph("Uses", heading_style))
    story.append(Paragraph(sheet.get("uses", "Not specified"), body_style))
    
    story.append(Paragraph("Dataset Limitations", heading_style))
    story.append(Paragraph(sheet.get("limitations", "Not specified"), body_style))

    doc.build(story)
    return filename
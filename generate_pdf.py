from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import simpleSplit

def generate_pdf(text, output_path):
    # Initialize canvas
    c = canvas.Canvas(output_path, pagesize=letter)
    c.setFont("Helvetica", 12)

    # Define margins and width constraints
    left_margin = 72
    right_margin = 72
    max_width = letter[0] - left_margin - right_margin
    y_position = 700
    line_height = 15

    # Wrap text properly to fit within margins
    wrapped_lines = []
    for line in text.split('\n'):
        wrapped_lines.extend(simpleSplit(line, "Helvetica", 12, max_width))

    # Write text to PDF
    for line in wrapped_lines:
        if y_position < 50:  # Start new page if space runs out
            c.showPage()
            c.setFont("Helvetica", 12)
            y_position = 700
        
        c.drawString(left_margin, y_position, line)
        y_position -= line_height

    # Save PDF
    c.save()

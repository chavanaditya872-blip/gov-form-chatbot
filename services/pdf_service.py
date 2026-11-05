from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from datetime import datetime
import os

class PDFService:
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self.output_dir = 'static/generated_pdfs'
        
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
    
    def generate_application_pdf(self, application_id, user_data, form_data, answers):
        """Generate PDF for application"""
        try:
            filename = f"application_{application_id}.pdf"
            filepath = os.path.join(self.output_dir, filename)
            
            doc = SimpleDocTemplate(
                filepath,
                pagesize=A4,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=72
            )
            
            # Build PDF content
            elements = []
            
            # Add header
            header_style = ParagraphStyle(
                'CustomHeader',
                parent=self.styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#1a237e'),
                alignment=1,
                spaceAfter=30
            )
            elements.append(Paragraph("Government Application Form", header_style))
            
            # Add form name
            form_name_style = ParagraphStyle(
                'FormName',
                parent=self.styles['Heading2'],
                fontSize=18,
                textColor=colors.HexColor('#283593'),
                alignment=1,
                spaceAfter=20
            )
            elements.append(Paragraph(f"{form_data['form_name']}", form_name_style))
            
            # Add application number
            app_num_style = ParagraphStyle(
                'AppNum',
                parent=self.styles['Normal'],
                fontSize=12,
                alignment=1,
                spaceAfter=30
            )
            elements.append(Paragraph(f"Application Number: {form_data['application_number']}", app_num_style))
            
            # Add applicant information
            elements.append(Paragraph("Applicant Information", self.styles['Heading2']))
            elements.append(Spacer(1, 12))
            
            # Create table for answers
            table_data = [['Field', 'Information']]
            
            for answer in answers:
                table_data.append([answer['field_label'], answer['answer_text']])
            
            # Create table
            table = Table(table_data, colWidths=[2*inch, 4*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#283593')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f5f5f5')),
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#bdbdbd')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')])
            ]))
            
            elements.append(table)
            elements.append(Spacer(1, 30))
            
            # Add documents section
            elements.append(Paragraph("Submitted Documents", self.styles['Heading2']))
            elements.append(Spacer(1, 12))
            
            if form_data.get('documents'):
                doc_table_data = [['Document Name', 'Status']]
                
                for doc in form_data['documents']:
                    status = "✓ Uploaded" if doc.get('is_verified') else "Pending"
                    doc_table_data.append([doc['document_name'], status])
                
                doc_table = Table(doc_table_data, colWidths=[4*inch, 2*inch])
                doc_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#283593')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#bdbdbd'))
                ]))
                
                elements.append(doc_table)
            
            elements.append(Spacer(1, 30))
            
            # Add declaration
            declaration_text = """
            I hereby declare that all the information provided above is true and correct 
            to the best of my knowledge. I understand that providing false information 
            may result in legal action.
            """
            elements.append(Paragraph("Declaration", self.styles['Heading2']))
            elements.append(Spacer(1, 8))
            elements.append(Paragraph(declaration_text, self.styles['Normal']))
            
            elements.append(Spacer(1, 40))
            
            # Add signature lines
            signature_table = Table([
                ['', ''],
                ['Signature of Applicant', 'Date'],
            ], colWidths=[3*inch, 3*inch])
            
            elements.append(signature_table)
            
            # Build PDF
            doc.build(elements)
            
            return filepath
            
        except Exception as e:
            print(f"Error generating PDF: {str(e)}")
            return None
    
    def generate_receipt(self, payment_data):
        """Generate payment receipt PDF"""
        try:
            filename = f"receipt_{payment_data['transaction_id']}.pdf"
            filepath = os.path.join(self.output_dir, filename)
            
            doc = SimpleDocTemplate(filepath, pagesize=A4)
            elements = []
            
            # Add receipt content
            elements.append(Paragraph("Payment Receipt", self.styles['Heading1']))
            elements.append(Spacer(1, 20))
            
            receipt_data = [
                ['Transaction ID', payment_data['transaction_id']],
                ['Amount', f"₹{payment_data['amount']}"],
                ['Date', payment_data['date']],
                ['Status', payment_data['status']]
            ]
            
            table = Table(receipt_data, colWidths=[3*inch, 3*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            
            elements.append(table)
            
            doc.build(elements)
            return filepath
            
        except Exception as e:
            print(f"Error generating receipt: {str(e)}")
            return None
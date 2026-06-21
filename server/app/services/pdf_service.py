import io
from PyPDFForm import PdfWrapper

def generate_zero_type_annexure(template_bytes: bytes, company_data: dict) -> bytes:
    """
    Q2: Zero-Type Annexure generator.
    Takes a blank PDF annexure template and fills it using the company's vault data.
    """
    pdf = PdfWrapper(template_bytes)
    
    # Map the vault fields to standard Annexure PDF fields
    # Ensure all values are strings or booleans as required by PyPDFForm
    fill_data = {
        "company_name": str(company_data.get("company_name", "")),
        "gstin": str(company_data.get("gstin", "")),
        "pan": str(company_data.get("pan", "")),
        "udyam_number": str(company_data.get("udyam_number", "")),
        "bank_account": str(company_data.get("bank_account", "")),
        "ifsc": str(company_data.get("ifsc", ""))
    }
    
    filled_pdf = pdf.fill(fill_data)
    return filled_pdf.stream

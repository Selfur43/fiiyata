"""CBD is accepted as Excel template; mapping is handled by excel_engine."""
from excel_engine import extract_excel

def extract_cbd(blob,filename):
    rows,issues=extract_excel(blob,filename)
    return rows,issues

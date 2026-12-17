"""Do not merge different product numbers based on similar names."""
from semantic_mapper import norm

def product_match(a,b):
    a_no,b_no=norm(a.get('material_no')),norm(b.get('material_no'))
    a_name,b_name=norm(a.get('material_name')),norm(b.get('material_name'))
    if a_no and b_no:
        if a_no!=b_no:return 'CONFLICT_NUMBER'
        if a_name and b_name and a_name!=b_name:return 'REVIEW_NAME'
        return 'MATCH_NUMBER'
    if a_name and b_name and a_name==b_name:return 'REVIEW_NAME_ONLY'
    return 'UNMATCHED'

def supplier_key(value):
    # Currency suffix is metadata, not identity; keep legal name for audit.
    import re
    return norm(re.sub(r'\s*\((?:EUR|USD|TRY|TL)\)\s*$','',str(value or ''),flags=re.I))

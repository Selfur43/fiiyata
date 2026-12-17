"""Price comparison never invents cross-source identity or FX rates."""
from decimal import Decimal,InvalidOperation
from fx_engine import to_eur

def compare_prices(rows,material_no,usd_to_eur=None,try_to_eur=None):
    out=[]
    for r in rows:
        if r.get('kind')!='PRICE' or r.get('material_no')!=material_no:continue
        p=to_eur(r.get('price'),r.get('currency'),usd_to_eur,try_to_eur)
        out.append({**r,'price_eur':float(p) if p is not None else None,
                    'comparison_status':'REVIEW_DATE_AND_UNIT' if p is not None else 'MISSING_FX_OR_CURRENCY'})
    return out

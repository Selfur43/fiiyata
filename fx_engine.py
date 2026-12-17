"""Auditable manually-entered FX rate. No invented live rates."""
from decimal import Decimal, InvalidOperation

def to_eur(price,currency,usd_to_eur=None,try_to_eur=None):
    try: p=Decimal(str(price))
    except (InvalidOperation,TypeError):return None
    if not p.is_finite():return None
    curr=str(currency or '').upper().strip()
    if curr=='EUR':return p
    rate=usd_to_eur if curr=='USD' else try_to_eur if curr=='TRY' else None
    if rate is None:return None
    r=Decimal(str(rate))
    if not r.is_finite() or r<=0:raise ValueError('Rate must be positive and finite')
    return p*r

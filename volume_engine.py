"""Annual actual and current-year estimate; historical years never projected."""
from collections import defaultdict
from datetime import date
from decimal import Decimal,InvalidOperation

def annualize(rows,current_year=None,completed_months=None):
    today=date.today();current_year=current_year or today.year
    if completed_months is None:completed_months=today.month-1
    if not 0<=completed_months<=12:raise ValueError('completed_months 0..12')
    groups=defaultdict(lambda:{'actual':Decimal(0),'months':set(),'name':'','source_kinds':set()})
    for r in rows:
        if r.get('kind') not in ('VOLUME','ANNUAL_ACTUAL'):continue
        try:y=int(r['year']);q=Decimal(str(r['quantity']))
        except (KeyError,ValueError,TypeError,InvalidOperation):continue
        if not q.is_finite():continue
        k=(y,r.get('material_no') or '',r.get('supplier') or '')
        g=groups[k];g['actual']+=q;g['name']=g['name'] or r.get('material_name') or '';g['source_kinds'].add(r['kind'])
        if r['kind']=='VOLUME':
            try:m=int(r['month']);g['months'].add(m)
            except (KeyError,ValueError,TypeError):pass
    result=[]
    for (y,no,supplier),g in groups.items():
        kinds=g['source_kinds']
        if len(kinds)>1:status='REVIEW_DUPLICATE_ANNUAL_AND_MONTHLY';projection=None
        elif 'ANNUAL_ACTUAL' in kinds:status='ANNUAL_PIVOT_ACTUAL';projection=g['actual']
        elif y==current_year:
            status='CURRENT_YEAR_PROJECTION' if completed_months else 'NO_COMPLETED_MONTH'
            projection=g['actual']*12/Decimal(completed_months) if completed_months else None
        else:status='HISTORICAL_ACTUAL';projection=g['actual']
        expected=set(range(1,completed_months+1)) if y==current_year else set(range(1,13))
        result.append({'year':y,'material_no':no,'material_name':g['name'],'supplier':supplier,
         'actual':float(g['actual']),'annual':float(projection) if projection is not None else None,
         'months_observed':len(g['months']),'unobserved_months':','.join(map(str,sorted(expected-g['months']))) if 'VOLUME' in kinds else '',
         'status':status})
    return sorted(result,key=lambda r:(-r['year'],r['material_no'],r['supplier']))

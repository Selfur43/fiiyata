"""Streaming Excel reader; records retain sheet/cell provenance and separate identities."""
import io,re
from datetime import date,datetime
from decimal import Decimal,InvalidOperation
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from semantic_mapper import map_headers,norm

def num(v):
    if v is None or isinstance(v,bool):return None
    if isinstance(v,(int,float,Decimal)):
        try:r=Decimal(str(v));return r if r.is_finite() else None
        except InvalidOperation:return None
    s=str(v).strip().replace('\u00a0','').replace(' ','').replace('€','').replace('$','').replace('₺','')
    if not re.fullmatch(r'[+-]?[0-9.,]+',s):return None
    if ',' in s and '.' in s:s=s.replace('.','').replace(',','.') if s.rfind(',')>s.rfind('.') else s.replace(',','')
    elif ',' in s:s=s.replace(',','.') if s.count(',')==1 else s.replace(',','')
    elif s.count('.')>1:s=s.replace('.','')
    try:r=Decimal(s);return r if r.is_finite() else None
    except InvalidOperation:return None

def parse_year(v):
    if isinstance(v,(date,datetime)):return v.year
    try:
        n=int(v);return n if 2000<=n<=2100 else None
    except (ValueError,TypeError):return None

def parse_month(v):
    if isinstance(v,(date,datetime)):return v.month
    s=norm(v);names=['ocak','subat','mart','nisan','mayis','haziran','temmuz','agustos','eylul','ekim','kasim','aralik']
    if s in names:return names.index(s)+1
    try:
        n=int(s);return n if 1<=n<=12 else None
    except (ValueError,TypeError):pass
    m=re.fullmatch(r'(20\d{2})[ /-](0?[1-9]|1[0-2])',str(v).strip())
    return int(m.group(2)) if m else None

def text(v):return str(v).strip() if v is not None else ''

def extract_excel(blob,filename,max_rows=500000,approved=None):
    if hasattr(blob,'read'):blob=blob.read()
    wb=load_workbook(io.BytesIO(blob),read_only=True,data_only=True)
    out=[];issues=[]
    try:
        for ws in wb.worksheets:
            if ws.max_row and ws.max_row>max_rows:
                issues.append({'sheet':ws.title,'reason':'ROW_LIMIT'});continue
            header=None;years={};mode=None;count=0;header_row=0
            for rn,values in enumerate(ws.iter_rows(values_only=True),1):
                if header is None:
                    if rn>200:break
                    h=map_headers(values,approved)
                    ys={i:parse_year(v) for i,v in enumerate(values) if parse_year(v) is not None}
                    if ys:years=ys
                    if not any(x in h for x in ('material_no','material_name')):continue
                    if 'quantity' in h and 'year' in h and 'month' in h:mode='VOLUME'
                    elif 'annual_volume' in h and 'description' in h:mode='SAMPLE'
                    elif any(x in h for x in ('price_eur','price_usd','price_try','price')):mode='PRICE'
                    elif years and 'supplier' in h:mode='PIVOT'
                    else:continue
                    header=h;header_row=rn;continue
                def get(k):
                    idx=header.get(k);return values[idx] if idx is not None and idx<len(values) else None
                no=text(get('material_no'));name=text(get('material_name'));supplier=text(get('supplier'))
                if not (no or name):continue
                base={'material_no':no,'material_name':name,'description':text(get('description')),
                  'sap_code':text(get('sap_code')),'material_class':text(get('material_class')),
                  'supplier':supplier,'unit':text(get('unit')),'source':filename,'sheet':ws.title,
                  'origin':'Excel','effective_date':text(get('effective_date')),
                  'update_date':text(get('update_date')),'record_date':text(get('record_date')),
                  'delivery_condition':text(get('delivery_condition')),
                  'status':'SOURCE_EXTRACTED' if no and name else 'REVIEW_IDENTITY'}
                def add(extra,col):
                    nonlocal count
                    idx=header.get(col,0)
                    out.append({**base,**extra,'location':f'{ws.title}!{get_column_letter(idx+1)}{rn}'})
                    count+=1
                if mode=='VOLUME':
                    y=parse_year(get('year'));m=parse_month(get('month'));q=num(get('quantity'))
                    if y is None or m is None or q is None:continue
                    add({'kind':'VOLUME','year':y,'month':m,'quantity':str(q)},'quantity')
                elif mode=='PIVOT':
                    for idx,y in years.items():
                        q=num(values[idx] if idx<len(values) else None)
                        if q is None:continue
                        out.append({**base,'kind':'ANNUAL_ACTUAL','year':y,'quantity':str(q),
                          'status':'PIVOT_ANNUAL_NO_MONTH_DETAIL',
                          'location':f'{ws.title}!{get_column_letter(idx+1)}{rn}'})
                        count+=1
                elif mode=='PRICE':
                    for field,curr in [('price_eur','EUR'),('price_usd','USD'),('price_try','TRY'),('price',text(get('currency')).upper())]:
                        if field not in header:continue
                        p=num(get(field))
                        if p is None or p<=0:continue
                        # Unlabelled price columns are never assumed to be EUR.
                        if field=='price' and not curr:
                            raw=text(get(field));curr='EUR' if '€' in raw else 'USD' if '$' in raw else 'TRY' if '₺' in raw else ''
                        add({'kind':'PRICE','price':str(p),'currency':curr,
                             'status':base['status'] if curr else 'REVIEW_CURRENCY'},field)
                else:
                    q=num(get('annual_volume'));p_raw=get('price_eur') or get('price');p=num(p_raw)
                    curr='EUR' if '€' in text(p_raw) else 'USD' if '$' in text(p_raw) else ''
                    add({'kind':'SAMPLE','annual_volume':str(q) if q is not None else '',
                         'price':str(p) if p is not None else '', 'currency':curr,
                         'tooling_cost':text(get('tooling_cost')),'material_specification':text(get('material_specification')),
                         'price_term':text(get('price_term'))},'material_name')
            if count==0:issues.append({'sheet':ws.title,'reason':'NO_RECOGNIZED_ROWS','mode':mode or 'UNKNOWN'})
    finally:wb.close()
    return out,issues

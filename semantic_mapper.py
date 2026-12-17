"""Project-specific, conservative semantic mapping."""
import re
import unicodedata

def norm(value):
    text = str(value or '').replace('ı','i').replace('İ','I')
    text = ''.join(c for c in unicodedata.normalize('NFKD', text.lower()) if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+',' ',text).strip()

ALIASES = {
 'material_no':['material no','material code','malzeme no','malzeme kodu','part number','part no','product code','item number'],
 'material_name':['material name','drawing nr','drawing no','drawing number','urun adi','urun ismi','product name','part name'],
 'description':['description','urun aciklamasi','part description'],
 'sap_code':['sap code','sap no','sap number'],
 'material_class':['malzeme sinifi','material class','material group'],
 'supplier':['firma','supplier','supplier name','vendor','tedarikci','manufacturer'],
 'quantity':['net alim','toplam net alim','net purchase','purchase quantity','purchased qty','quantity','qty'],
 'year':['yil','year'], 'month':['donem','month','period'],
 'price_eur':['unit price eur','unit price euro','price eur','unit price'],
 'price_usd':['unit price usd','price usd'], 'price_try':['unit price try','unit price tl','price tl'],
 'price':['price','birim fiyat','quoted price'], 'currency':['currency','para birimi'],
 'effective_date':['effect date','effective date','valid from','validity date'],
 'update_date':['update date','last update'], 'record_date':['date','tarih','quotation date'],
 'annual_volume':['eau','annual volume','annual quantity','requested volume'],
 'unit':['birim','unit','uom'], 'tooling_cost':['tool cost','tooling cost'],
 'material_specification':['material'], 'price_term':['mpb term'], 'mpb_index':['mpb index'],
 'delivery_condition':['delivery condition','incoterm'],
}
LOOKUP={norm(alias):field for field,aliases in ALIASES.items() for alias in aliases}

def map_headers(row,approved=None):
    approved=approved or {};result={}
    for i,value in enumerate(row):
        raw=str(value or '').lower();key=norm(value)
        if 'unit price' in raw and '€' in raw: field='price_eur'
        elif 'unit price' in raw and '$' in raw: field='price_usd'
        elif 'unit price' in raw and ('₺' in raw or 'tl' in raw): field='price_try'
        else: field=approved.get(key) or LOOKUP.get(key)
        if field and field not in result:result[field]=i
    # Source-specific distinction: in Turkish monthly purchasing file, Malzeme Kodu
    # can contain the product name when Malzeme No is present.
    labels=[norm(v) for v in row]
    if 'malzeme no' in labels and 'malzeme kodu' in labels:
        result['material_no']=labels.index('malzeme no')
        result['material_name']=labels.index('malzeme kodu')
    return result

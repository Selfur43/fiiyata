"""Purchasing Intelligence: transparent and review-first Streamlit UI."""
import io
import pandas as pd
import streamlit as st
from excel_engine import extract_excel
from storage import connect,all_records,save_records,sources,delete_source
from schema_memory import approved,approve
from semantic_mapper import ALIASES
from quote_parser import extract_email,quote_candidates
from volume_engine import annualize
from analytics_engine import compare_prices

st.set_page_config(page_title='Purchasing Intelligence',page_icon='📊',layout='wide')
st.markdown('''<style>
.block-container{padding-top:1.6rem;max-width:1450px}
[data-testid="stMetric"]{background:rgba(90,140,205,.09);border:1px solid rgba(100,150,220,.23);border-radius:14px;padding:15px}
h1,h2,h3{letter-spacing:-.025em}
</style>''',unsafe_allow_html=True)
st.title('Purchasing Intelligence')
st.caption('Satın alma verileri • Material No = Material Code • Material Name = Drawing No • SAP Code ayrı')

with st.sidebar:
    page=st.radio('Çalışma alanı',['📥 Kaynak yönetimi','🧩 Ürün kataloğu','💶 Fiyat karşılaştırması','📈 Yıllık hacim','📊 Dashboard','✅ Veri doğrulama'])
    st.divider()
    st.caption('Fiyat ve ürün eşleştirmeleri doğrulanmadan satın alma kararı verilmemelidir.')

rows=all_records()
df=pd.DataFrame(rows)
for field in ['material_no','material_name','description','sap_code','supplier','kind','price','currency','year','quantity','annual_volume','effective_date','record_date','source','location','status','unit']:
    if field not in df:df[field]=''

def grid(frame,cols=None):
    if cols is not None:frame=frame[[x for x in cols if x in frame.columns]]
    st.dataframe(frame,use_container_width=True,hide_index=True,height=min(550,max(170,38*(min(len(frame),12)+1))))

def download(frame,name):
    st.download_button('⬇ CSV indir',frame.to_csv(index=False).encode('utf-8-sig'),file_name=name,mime='text/csv')

if page=='📥 Kaynak yönetimi':
    st.header('Kaynak dosyaları')
    st.info('Dosyalar yüklenip okunduktan sonra kayıtlar SQLite veritabanına yazılır. Streamlit Cloud yeniden başlatılırsa yerel SQLite kalıcı olmayabilir; harici kalıcı depolama gerekir.')
    tab1,tab2,tab3=st.tabs(['Excel / CBD','MSG / EML','Başlık hafızası'])
    with tab1:
        uploads=st.file_uploader('Excel dosyaları',type=['xlsx','xlsm'],accept_multiple_files=True)
        if st.button('Excel dosyalarını içe aktar',type='primary'):
            with connect() as conn: memory=approved(conn)
            for f in uploads or []:
                try:
                    data=f.getvalue();parsed,issues=extract_excel(data,f.name,approved=memory)
                    if parsed:
                        save_records(parsed,f.name,data);st.success(f'{f.name}: {len(parsed)} kaynak satırı aktarıldı.')
                    else:st.warning(f'{f.name}: tanınan satır yok, eski kayıtlar silinmedi.')
                    if issues:st.json(issues)
                except Exception as e:st.error(f'{f.name}: {type(e).__name__}: {e}')
            st.rerun()
    with tab2:
        st.caption('MSG/EML içindeki fiyat adayları çıkarılır. Ürün kimliği otomatik uydurulmaz.')
        msgs=st.file_uploader('E-posta teklifleri',type=['msg','eml'],accept_multiple_files=True)
        if st.button('Teklif adaylarını içe aktar'):
            for f in msgs or []:
                try:
                    extracted=quote_candidates(extract_email(f.getvalue(),f.name))
                    if extracted:save_records(extracted,f.name,f.getvalue());st.success(f'{f.name}: {len(extracted)} inceleme adayı')
                    else:st.warning(f'{f.name}: açık fiyat adayı bulunamadı.')
                except Exception as e:st.error(f'{f.name}: {e}')
            st.rerun()
    with tab3:
        label=st.text_input('Excel sütun başlığı (birebir)')
        field=st.selectbox('Doğrulanmış karşılığı',sorted(ALIASES))
        if st.button('Bu eşleştirmeyi onayla'):
            if not label.strip():st.error('Başlık girin.')
            else:
                with connect() as conn:approve(conn,label,field)
                st.success('Eşleştirme sonraki içe aktarmalar için kaydedildi.')
        with connect() as conn:st.json(approved(conn))
    st.subheader('Kayıtlı kaynaklar')
    src=pd.DataFrame(sources())
    if not src.empty:
        grid(src)
        selected=st.selectbox('Silinecek kaynak',src.filename.tolist())
        if st.checkbox('Bu kaynağın kayıtlarını silmek istediğimi onaylıyorum'):
            if st.button('Seçilen kaynağı sil'):delete_source(selected);st.rerun()

elif page=='🧩 Ürün kataloğu':
    st.header('Ürün ve tedarikçi kataloğu')
    c1,c2,c3=st.columns(3)
    with c1:sel_no=st.selectbox('Material No / Material Code',['Tümü']+sorted(x for x in df.material_no.dropna().unique() if x))
    with c2:sel_name=st.selectbox('Material Name / Drawing No',['Tümü']+sorted(x for x in df.material_name.dropna().unique() if x))
    with c3:sel_supplier=st.selectbox('Tedarikçi',['Tümü']+sorted(x for x in df.supplier.dropna().unique() if x))
    filtered=df.copy()
    for col,value in [('material_no',sel_no),('material_name',sel_name),('supplier',sel_supplier)]:
        if value!='Tümü':filtered=filtered[filtered[col]==value]
    search=st.text_input('Serbest arama: kod, ad, tedarikçi, kaynak')
    if search:filtered=filtered[filtered.astype(str).apply(lambda c:c.str.contains(search,case=False,regex=False)).any(axis=1)]
    a,b,c=st.columns(3)
    a.metric('Kayıt',len(filtered));b.metric('Material No',filtered.material_no.replace('',pd.NA).nunique());c.metric('Tedarikçi',filtered.supplier.replace('',pd.NA).nunique())
    view=['material_no','material_name','description','sap_code','supplier','price','currency','quantity','annual_volume','year','kind','effective_date','source','location','status']
    grid(filtered,view);download(filtered[view],'katalog.csv')

elif page=='💶 Fiyat karşılaştırması':
    st.header('Ürün bazlı fiyat karşılaştırması')
    options=sorted(x for x in df.loc[df.kind=='PRICE','material_no'].dropna().unique() if x)
    if not options:st.info('Material No içeren fiyat kaydı yükleyin.')
    else:
        no=st.selectbox('Karşılaştırılacak Material No',options,index=None,placeholder='Önce ürün seçin')
        if no:
            available=df[(df.material_no==no)&(df.kind=='PRICE')]
            suppliers=sorted(x for x in available.supplier.dropna().unique() if x)
            selected=st.multiselect('Karşılaştırılacak tedarikçiler',suppliers,default=[])
            use_fx=st.checkbox('USD / TRY fiyatlarını EUR cinsine çevir')
            usd=try_rate=None
            if use_fx:
                st.warning('Kurlar otomatik alınmaz. Kaynağı doğrulanmış tarihli kurları girin. Varsayılan kur yoktur.')
                c1,c2,c3=st.columns(3)
                with c1:usd=st.number_input('1 USD = EUR',min_value=0.0,value=0.0,format='%.6f') or None
                with c2:try_rate=st.number_input('1 TRY = EUR',min_value=0.0,value=0.0,format='%.6f') or None
                with c3:fx_date=st.date_input('Kur tarihi')
            if not selected:st.info('Karşılaştırma için bir veya daha fazla tedarikçi seçin.')
            else:
                comparison=compare_prices([r for r in rows if r.get('supplier') in selected],no,usd,try_rate)
                result=pd.DataFrame(comparison)
                if not result.empty:
                    grid(result,['material_no','material_name','supplier','price','currency','price_eur','unit','effective_date','source','location','status','comparison_status'])
                    download(result,'fiyat_karsilastirma.csv')
                    st.warning('Fiyat tarihi, birimi, teknik ürün kimliği ve teklif koşulları doğrulanmadan en düşük fiyat veya tasarruf otomatik onaylanmaz.')

elif page=='📈 Yıllık hacim':
    st.header('Yıllık net alım ve cari yıl tahmini')
    c1,c2=st.columns(2)
    with c1:current_year=st.number_input('Cari yıl',min_value=2000,max_value=2100,value=2026,step=1)
    with c2:completed=st.number_input('Tamamlanan takvim ayı',min_value=0,max_value=12,value=11,step=1)
    st.caption('Cari yıl tahmini = gerçekleşen toplam / tamamlanan takvim ayı × 12. Geçmiş yıllar gerçekleşen toplamdır. Pivot yıllık veriler aylık kayda dönüştürülmez.')
    volume=pd.DataFrame(annualize(rows,current_year,completed))
    if volume.empty:st.info('Hacim kaydı yok.')
    else:
        selected_year=st.selectbox('Yıl',sorted(volume.year.unique(),reverse=True))
        volume=volume[volume.year==selected_year]
        a,b,c=st.columns(3)
        a.metric('Gerçekleşen',f'{volume.actual.sum():,.2f}')
        b.metric('Yıllık tahmin / gerçekleşen',f'{volume.annual.sum():,.2f}')
        c.metric('İnceleme gereken',int(volume.status.str.contains('REVIEW|NO_COMPLETED').sum()))
        grid(volume);download(volume,'yillik_hacim.csv')
        st.caption('Gözlenmeyen aylar sıfır alım veya eksik kaynak olabilir; otomatik olarak eksik veri sayılmaz.')

elif page=='📊 Dashboard':
    st.header('Satın alma dashboard')
    a,b,c,d=st.columns(4)
    a.metric('Toplam kayıt',len(df));b.metric('Ürün numarası',df.material_no.replace('',pd.NA).nunique())
    c.metric('Tedarikçi',df.supplier.replace('',pd.NA).nunique());d.metric('Fiyat kaydı',int((df.kind=='PRICE').sum()))
    if not df.empty:
        counts=df.kind.value_counts().rename_axis('Kayıt türü').reset_index(name='Adet')
        st.bar_chart(counts.set_index('Kayıt türü'))
        st.subheader('Kaynak bazlı kayıtlar')
        grid(df.groupby(['source','kind'],dropna=False).size().reset_index(name='count'))
        st.subheader('İnceleme durumları')
        grid(df.status.value_counts().rename_axis('status').reset_index(name='count'))

else:
    st.header('Veri doğrulama merkezi')
    if df.empty:st.info('Önce veri yükleyin.')
    else:
        flags=df[(df.material_no=='') | (df.material_name=='') | (df.status.astype(str).str.contains('REVIEW|PIVOT|CURRENCY'))]
        st.metric('İncelenecek kayıt',len(flags))
        grid(flags,['material_no','material_name','description','sap_code','supplier','kind','price','currency','source','location','status'])
        download(flags,'dogrulama_listesi.csv')
        st.info('Bu ekran inceleme listesidir. Eşleştirme onayı olmadan eksik ürün kimlikleri tahmin edilmez.')

import io,sys,tempfile,os,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from openpyxl import Workbook
from excel_engine import extract_excel
from fx_engine import to_eur
from volume_engine import annualize
from cross_source_validator import product_match
from storage import save_records,all_records

def workbook(rows):
    wb=Workbook();ws=wb.active
    for row in rows:ws.append(row)
    b=io.BytesIO();wb.save(b);return b.getvalue()

class TestProject(unittest.TestCase):
    def test_price_identity(self):
        blob=workbook([['Material Code','Material Name','Supplier','SAP Code','Unit Price €','Effect Date'],['150.3.01.006.057','M12X160 CIVATA','Afb Group (EUR)','320.01.2721','0,5500 €','31.12.2023']])
        rows,issues=extract_excel(blob,'price.xlsx')
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['material_no'],'150.3.01.006.057')
        self.assertEqual(rows[0]['material_name'],'M12X160 CIVATA');self.assertEqual(rows[0]['sap_code'],'320.01.2721')
        self.assertEqual(rows[0]['currency'],'EUR')
    def test_monthly(self):
        rows,_=extract_excel(workbook([['Malzeme No','Malzeme Kodu','Firma','Malzeme Sınıfı','Net Alım','Dönem','Yıl'],['123','Civata','ABC','Parça',120,'Kasım',2026]]),'monthly.xlsx')
        self.assertEqual(rows[0]['material_name'],'Civata')
        self.assertEqual(rows[0]['month'],11)
        self.assertEqual(annualize(rows,2026,11)[0]['annual'],120*12/11)
    def test_pivot(self):
        rows,_=extract_excel(workbook([['Toplam Net Alım',None,None,None,2015,2026],['Malzeme No','Malzeme Kodu','Firma','Malzeme Sınıfı',None,None],['123','Civata','ABC','Parça',10,20]]),'pivot.xlsx')
        self.assertEqual(len(rows),2)
        self.assertEqual({r['kind'] for r in rows},{'ANNUAL_ACTUAL'})
    def test_sample(self):
        rows,_=extract_excel(workbook([['DATE','DRAWING NR','DESCRIPTION','EAU','SUPPLIER','MATERIAL','UNIT PRICE'],['6.01.2026','RD200_H138_1560g','Plastic Piston',25000,'PLASKAL','PA6.6','9,705 €']]),'sample.xlsx')
        self.assertEqual(rows[0]['material_name'],'RD200_H138_1560g')
        self.assertEqual(rows[0]['description'],'Plastic Piston')
    def test_fx(self):
        self.assertEqual(to_eur('10','USD','0.9'),9)
        self.assertIsNone(to_eur('10','USD'))
    def test_identity(self):
        self.assertEqual(product_match({'material_no':'A'},{'material_no':'B'}),'CONFLICT_NUMBER')
    def test_storage(self):
        with tempfile.TemporaryDirectory() as td:
            path=os.path.join(td,'test.db')
            save_records([{'kind':'PRICE','material_no':'A'}],'x.xlsx',path=path)
            self.assertEqual(len(all_records(path)),1)
            save_records([{'kind':'PRICE','material_no':'B'}],'x.xlsx',path=path)
            self.assertEqual(len(all_records(path)),1)
if __name__=='__main__':unittest.main()

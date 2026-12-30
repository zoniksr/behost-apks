"""Lector de prueba independiente. No importa las funciones de Contabilidad Be.
Requiere python-calamine. Recibe el directorio de muestras y, opcionalmente,
un directorio con los mismos XLSX abiertos y guardados en otra aplicación.
"""
from decimal import Decimal
from collections import Counter
from pathlib import Path
from python_calamine import CalamineWorkbook
import sys
from datetime import date
import xml.etree.ElementTree as ET

def amount(n):
    return int(100*Decimal(str(n or 0)))

def one(d,mask):
    files=list(d.glob(mask))
    assert len(files)==1,(mask,files)
    return files[0]

expected=[
 ("0051-005",100000,0),("0015-001",16000,0),("0021-001",0,116000),
 ("0011-001",116000,0),("0041-001",0,100000),("0025-001",0,16000),
 ("0010-001",15123,0),("0011-001",0,15123)]
prefix='-1223-4DA5-BF86-611234567890'
ids=[f'{n:08}'+prefix for n in range(1,6)]
order=[ids[1],ids[0],*ids[2:]]
def txt(d):
    b=one(d,'*_CONTPAQi_*.txt').read_bytes()
    assert b.endswith(b'\r\n') and not any(x in b.replace(b'\r\n',b'') for x in (b'\r',b'\n',b'\0'))
    assert 'Comercial Peña' in b.decode('cp1252')
    rows=b[:-2].split(b'\r\n')
    assert Counter(r[:2] for r in rows)=={b'P ':3,b'M1':8,b'AD':5,b'AM':8}
    headers=[]; mov=[]; ad=[]; am=[]; delta=0
    for r in rows:
        tag=r[:2]
        assert len(r)=={b'P ':185,b'M1':272,b'AD':40,b'AM':40}[tag]
        if tag==b'P ':
            assert delta==0
            dt=r[3:11]
            headers.append((int(r[17:26]),int(dt),int(r[12:16])))
            assert r[140:143].strip()==b'11'
        elif tag==b'M1':
            assert r[263:271]==dt
            assert r[65:66] in (b'0',b'1')
            v=amount(r[67:87].decode())
            assert v>0
            is_d=r[65:66]==b'0'
            mov.append((r[3:33].strip().decode(),v if is_d else 0,0 if is_d else v))
            delta+=v if is_d else -v
            assert r[34:64].strip()==(b'000070' if len(mov)>6 else b'A-00071')
        elif tag==b'AD':ad.append(r[3:39].decode())
        else:am.append(r[3:39].decode())
    assert delta==0 and headers==[(17,20261102,3),(18,20261103,3),(19,20261110,1)]
    assert ad==order and am==[ids[1]]*3+[ids[0]]*3+[ids[2]]*2
    assert mov==expected
    return mov

def table(d,mask,name):
    book=CalamineWorkbook.from_path(str(one(d,'*'+mask+'*.xlsx')))
    return book.get_sheet_by_name(name).to_python()

def read_books(d,source):
    orig={}
    for f in (source/'XML_sinteticos').glob("*.xml"):
        doc=ET.parse(f).getroot()
        u=doc.find(".//{*}TimbreFiscalDigital").get("UUID")
        orig[u]=(date.fromisoformat(doc.get("Fecha")[:10]),doc.get("Serie"),doc.get("Folio"),
                 doc.find('{*}Emisor').get('Rfc'),doc.find('{*}Receptor').get('Rfc'),amount(doc.get("Total")))
    assert set(orig)==set(ids)
    headers=[];mov=[];linked=[];active=False;op=False;balance=0
    for r in table(d,"_COI_","Polizas")[2:]:
        if r[0]:
            assert not active and not op
            active=True
            headers.append((r[0],r[1],r[3]))
        elif r[1]=="FIN_PARTIDAS":
            assert active and not op and balance==0
            active=False
        elif r[1]=="INICIO_CFDI":
            assert active and not op
            op=True
        elif r[1]=="FIN_CFDI":
            assert active and op
            op=False
        elif op:
            linked.append(r[8])
            assert (r[2],r[3],r[4],r[5],r[6],amount(r[7]))==orig[r[8]],r
        else:
            assert active and r[4]==1
            mov.append((r[1],amount(r[5]),amount(r[6])))
            balance+=amount(r[5])-amount(r[6])
    assert not op and not active and linked==order and mov==expected
    assert headers==[("Dr",17,2),("Dr",18,3),("Ig",19,10)]
    for mask,sheet in [("_Be_","Polizas"),("Contador","Pólizas")]:
        rows=table(d,"Polizas_Be" if mask=="_Be_" else mask,sheet)[1:]
        assert [(r[4],amount(r[5]),amount(r[6])) for r in rows]==mov
        assert all(r[10]=="LISTA" for r in rows)
        assert set(rows[-1][13].split(", "))==set(ids[2:])
    summary=table(d,"Contador","Resumen contador")
    assert amount(summary[7][1])==15123 and amount(summary[7][5])==216877
    rep=table(d,"Contador","REP Cobros y Pagos")[1:]
    assert len(rep)==2 and sum(amount(r[3]) for r in rep)==15123
    pending=table(d,"Contador","PPD Pendientes")[1:]
    assert len(pending)==2 and sum(amount(r[6]) for r in pending)==216877
    xml=table(d,'excel_xml','CFDI')[1:]
    assert len(xml)==3 and {r[0] for r in xml}==set(ids[:3])
    return mov

if __name__=='__main__':
    src=Path(sys.argv[1])
    mov=txt(src)
    for d in map(Path,sys.argv[1:]):
        assert read_books(d,src)==mov
        print(d,'OK · 3 pólizas, 8 movimientos, 5 UUID, 24 registros NG, MXN',sum(r[1] for r in mov)/100,'por lado')

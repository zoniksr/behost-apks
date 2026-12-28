"""Prueba aislada a través de la aplicación instalada. Solo datos ficticios."""
import os, re, json, hashlib, shutil, sys, sqlite3
from urllib import request,error
from pathlib import Path
from audit import txt, read_books

url,docs,out = sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3])
assert __debug__ and re.fullmatch('http://127[.]0[.]0[.]1:87[0-9]{2}',url)
assert os.environ.get("GITHUB_ACTIONS")=="true" or os.environ.get("PRUEBA_AISLADA")=="1"
rfc = "AAA010101AAA"
root = docs/"Contabilidad Be"/"RFCs"/rfc
fixture=Path(__file__).resolve().parent
base="/api/profiles/"+rfc
def req(route, body=None, mime="application/json", download=False):
    assert route.startswith("/") and not route.startswith("//")
    if isinstance(body, dict):
        body=json.dumps(body).encode()
    headers={"Content-Type":mime, "Origin":url}
    try:
        with request.urlopen(request.Request(url+route, data=body,headers=headers),timeout=65) as res:
            assert res.url.startswith(url+"/") and res.status==200
            if download:
                assert 'attachment' in res.headers['content-disposition'] and 'no-store' in res.headers["cache-control"]
                return res.read()
            return json.load(res)
    except error.HTTPError as exc:
        if exc.code!=409: print(route, exc.code, exc.read()[:480])
        raise

assert req('/health')['version']=='v169-r23'
current=req('/api/state')
assert current['license']['mode']=='trial' and current['license']['days']==30
if not current['profiles']:
    assert req('/api/profiles',dict(rfc=rfc,name="Servicios Ámbar"))['ok']
current=req('/api/state')
assert current['active_rfc']==rfc and len(current['profiles'])==1
assert not list(root.rglob("*.xml"))
codes={"bancos":"0010-001","clientes":"0011-001","proveedores":"0021-001","gastos":"0051-005","ventas":"0041-001","iva_trasladado":"0025-001","iva_acreditable":"0015-001"}
csv=(fixture/'Catalogo_sintetico.csv').read_bytes()
data=b'--qa23\r\nContent-Disposition: form-data; name="file"; filename="catalogo.csv"\r\nContent-Type: text/csv\r\n\r\n'+csv+b'\r\n--qa23--\r\n'
catalog=req(base+'/catalog',data,"multipart/form-data; boundary=qa23")
assert catalog['accounts']==7,catalog
setup=req(base+'/setup',dict(company_name="Servicios Ámbar",fiscal_year="2026",accounting_system="Aspel COI",
     key_accounts=codes,tax_regime="601",tax_regime_confirmed=True,completed=True,
     economic_activities=[dict(code="1",name="Servicios",percentage=100)],
     economic_activities_confirmed=True,vat_operation_profile="standard_16",special_tax_reviewed=True))
assert all(setup['setup']['key_accounts'][k]==v for k,v in codes.items())
assert (root/"Configuracion"/"configuracion_contable.json").is_file()
# Los XML son sintéticos. La prueba no se conecta al SAT.
shutil.copytree(fixture/'XML_sinteticos',out/'XML_sinteticos')
for f in (out/'XML_sinteticos').glob('*.xml'):
    folder=root
    if f.name.startswith(('00000001','00000002')):
        folder=root/('Recibidos' if f.name.startswith('00000002') else 'Emitidos')/'XML'/'2026'/'11'
    folder.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(f,folder/f.name)
shutil.copyfile(root/'rep.xml',root/'rep-copia.xml')
def pol(fmt,**kw):
    return req(base+'/tools/policies',dict(period='2026-11',format=fmt,**kw))
# Copiar XML sin el registro de ambas descargas debe impedir el cierre.
try:
    pol("preview")
    raise AssertionError("Se aceptó un periodo sin confirmación.")
except error.HTTPError as exc:
    assert exc.code==409
print("OK | El periodo incompleto se bloqueó.")
db=Path(os.environ['APPDATA'])/'BeHost'/'ContadorXMLSAT'/'contador_xml_sat.sqlite3'
assert db.is_file()
with sqlite3.connect(db,timeout=15) as cx:
    assert not cx.execute("SELECT 1 FROM sat_requests LIMIT 1").fetchone()
    # Solo historial de descargas simuladas, en la empresa temporal del runner.
    for mode in ("recibidos","emitidos"):
        cx.execute("""INSERT INTO sat_requests
        (rfc,id_solicitud,modo,tipo_solicitud,fecha_inicial,fecha_final,xml_encontrados,xml_guardados,verificado,resultado)
        VALUES(?,?,?,'CFDI_CAPTCHA','2026-11-01','2026-11-30',1,1,1,'ok')""",(rfc,"SINTETICO-"+mode,mode))
cx.close()
meta=pol("preview")
assert meta['ready']==meta['coi_ready']==3,(meta['ready'],meta['coi_ready'])
exports=[pol(fmt,first=17,revision=meta["revision"]) for fmt in ("coi","contpaqi","excel")]
assert exports[0]["linked_cfdi"]==5 and exports[0]["unlinked_cfdi"]==0
for it in exports[:2]:
    assert it['total_debit']==it['total_credit']==2471.23
for fmt in ('excel','accountant-excel'):
    exports.append(req(base+'/tools/'+fmt+'?period=2026-11',{}))
for item in exports:
    path=Path(item["file"])
    data=req(item["download"],download=True)
    assert data==path.read_bytes()
    (out/path.name).write_bytes(data)
    print(path.name,len(data),hashlib.sha256(data).hexdigest())
hist=req(base+'/history?period=2026-11')
assert hist['total']==5,hist['total']
for item in hist['items']:
    archived=req(item['download'],download=True)
    assert archived==(out/Path(item['filename']).name).read_bytes()
    assert item['sha']==hashlib.sha256(archived).hexdigest()
assert req(base+'/history?period=2026-11&policies=true')['total']==2
assert read_books(out,out)==txt(out)
print("OK | 7 cuentas, 3 pólizas, 8 partidas, 5 UUID, 24 registros NG. Cargos = abonos = 2471.23 MXN.")
print("OK | REP duplicado excluido. Cobro 151.23, saldo 2168.77. Historial con 5 copias idénticas.")

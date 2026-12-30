"""Valida el cliente instalado en un perfil desechable. Simula el SAT, sin enviar credenciales."""
import os
import sys
import re
import json
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

url = sys.argv[1]
assert re.fullmatch('http://127[.]0[.]0[.]1:87[0-9]{2}',url)
assert os.environ.get("GITHUB_ACTIONS")=="true" or os.environ.get("PRUEBA_AISLADA")=="1"
base = "/api/profiles/AAA010101AAA/sat/"
events = []
state = dict(rfc='AAA010101AAA', open=True, auth_method='efirma', logged_in=False, opening=False,
             surface_width=1180, surface_height=760, attempt='uno', stage='Revisar e.firma',
             controls=[dict(action=ext, x=.68, y=y, width=.12, height=.06)
                       for ext,y in [('cer',.24), ('key',.40)]])
image = '<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="760"><rect width="1180" height="760" fill="white"/><text x="805" y="205">Buscar .cer</text><text x="805" y="325">Buscar .key</text></svg>'


def control(route):
    request=route.request
    path=urlsplit(request.url).path
    if not request.url.startswith(url+"/"):
        return route.abort()
    if path.startswith(base):
        kind=path.split("/")[-1]
        if kind=="frame":
            return route.fulfill(body=image,content_type="image/svg+xml",headers={"X-Frame-Id":"9"})
        if kind=="status":
            return route.continue_()
        if request.method=="POST":
            events.append(kind)
            if kind=="refresh":
                assert request.post_data_json["attempt"]=="uno"
                state["attempt"]="dos"
        return route.fulfill(json={"ok":True,"session":state})
    return route.continue_()


with sync_playwright() as pw:
    options = dict(headless=True)
    if os.environ.get("BE_BROWSER"):
        options.update(executable_path=os.environ["BE_BROWSER"])
    b=pw.chromium.launch(**options)
    try:
        p=b.new_page(viewport={"width":1440,"height":900})
        p.set_default_timeout(16000)
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        assert p.request.get(url+"/health").json()["version"]=="v169-r24"
        assert p.request.post(url+base+"refresh",data={"attempt":"cerrado"}).status==409
        p.route("**/*",control)
        p.goto(url)
        p.wait_for_function("()=>activeRfc==='AAA010101AAA'")
        p.evaluate("""()=>{Object.assign(activeProfile(),{has_sat_password:true,has_sat_efirma:true,sat_access_method:'efirma'});
                       showView('work');showStep(2)}""")
        p.locator("#satScreen.ready").wait_for()
        p.locator('#satRefreshFrameBtn').click()
        p.wait_for_function("()=>satSession?.attempt==='dos'")
        p.locator("#satScreen.ready").wait_for()
        assert events==["refresh"],events
        for kind,y in [("cer",.27),("key",.43)]:
            p.locator("#satScreen").scroll_into_view_if_needed()
            p.wait_for_timeout(350)
            rect=p.locator("#satScreen").bounding_box()
            with p.expect_file_chooser() as fc:
                p.mouse.click(rect["x"]+rect["width"]*.74,rect["y"]+rect["height"]*y)
            assert fc.value.element.get_attribute("accept")=="."+kind
            fc.value.set_files({"name":"muestra."+kind,"mimeType":"application/octet-stream","buffer":b"ejemplo"*8})
            p.locator("#cancelSatAuth").click()
        p.locator('#satAccessPassword').click()
        p.locator('#satPasswordValue').wait_for()
        p.locator("#cancelSatAuth").click()
        assert events==["refresh"] and not errors,(events,errors)
        print("OK. Cliente instalado, reinicio real rechazado en sesión cerrada. Vista con SAT simulado, una recarga, dos selectores y cambio a RFC con CAPTCHA.")
    finally:
        b.close()

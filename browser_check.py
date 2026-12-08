import os
from playwright.sync_api import sync_playwright
from economy import seedpass
base=os.getenv("GMR_URL","http://127.0.0.1:8101")
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get("CHROME_BIN"),args=["--no-sandbox"])
    for key,w in [("direccion",1420),("alma",390)]:
        ctx=b.new_context(viewport=dict(width=w,height=890));page=ctx.new_page()
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(base,timeout=90000);page.locator("h1").wait_for();assert "valor" in page.locator("h1").inner_text();page.screenshot(path=f"/tmp/gmr-hero-{w}.png")
        page.get_by_role("link",name="Iniciar sesión").click();page.get_by_label("Correo electrónico").fill(key+"@gmr.example");page.get_by_label("Contraseña",exact=True).fill(seedpass(key));page.get_by_text("Entrar a mi cuenta").click();page.get_by_role("dialog").wait_for();page.get_by_role("button",name="×").click()
        for sec in ["Resumen","Billetera","Cashback","Referidos","Misiones","Carrera","Academy","Live","Store","Avisos","Soporte"]+(["Admin"] if key=="direccion" else []):
            if w<800:page.get_by_role("button",name="Menú",exact=True).click()
            page.locator(".sidebar").get_by_role("button",name=sec,exact=True).click()
            assert page.locator("main").inner_text().strip()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(sec,w)
            if sec=="Admin":
                for t in ["Indicadores","Miembros","Solicitudes","Finanzas","Contenido","Estadísticas educativas","Comunicados","Soporte","Configuración","Auditoría"]:
                    page.locator("main .tabgroup").first.get_by_role("button",name=t,exact=True).click()
            if sec=="Resumen":page.screenshot(path=f"/tmp/gmr-app-{w}.png")
        assert not errors,errors
        ctx.close();print(key,w,"OK",flush=True)

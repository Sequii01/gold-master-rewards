import os,json,re,time,threading,hashlib,secrets
from collections import defaultdict,deque
from pathlib import Path
from http.cookies import SimpleCookie
from urllib.parse import parse_qs
from db import transaction
from economy import *
from actions import run
PUBLIC=Path(__file__).parent/"public"
if not PUBLIC.is_dir(): PUBLIC=Path(__file__).parent
rates=defaultdict(deque);mutex=threading.Lock()
def profile(u):return {k:v for k,v in u.items() if k not in ("pw","totp","pendingTotp")}
def view(d,u):
    actor=u["id"]; admin=u["role"]=="superadmin"; fin=admin or u["role"]=="finanzas";teach=admin or u["role"]=="instructor"
    out=dict(user=profile(u),ranks=RANKS,settings=d["settings"],items=[],posts=[x for x in d["posts"] if admin or x["active"] and (not x.get("publishAt") or x["publishAt"]<=now()[:16])],ranking=sorted([dict(name=v["name"],xp=v["xp"]) for v in d["users"].values() if v["ranking"]],key=lambda v:-v["xp"]))
    out["mfa"]=bool(u.get("totp"))
    out["quizAttempts"]=[x for x in d.get("quizAttempts",[]) if teach or x["user"]==actor]
    for item in d["items"]:
        if not item["active"] and not (admin or teach and item["kind"] in ["course","live"]):continue
        it={k:v for k,v in item.items() if k not in ["file","answer","lesson","proofHash","examParts"]};it["hasFile"]=bool(item.get("file"))
        if teach or any(x["item"]==it["id"] and x["user"]==actor for x in d["enroll"]):it["lesson"]=item.get("lesson")
        if item["kind"]=="course":it["questions"]=[x["question"] for x in item.get("examParts",[])]
        if not (admin or teach):
            it.pop("invite",None)
            if item["kind"]=="live" and not any(x["item"]==item["id"] and x["user"]==actor for x in d["sessionsLive"]):
                it.pop("url",None);it.pop("record",None)
        out["items"].append(it)
    for k in ["ledger","claims","orders","requests","enroll","sessionsLive","notes","support"]:
        out[k]=[dict(x) for x in d[k] if x["user"]==actor or admin or fin and k in ["requests","ledger"] or teach and k in ["enroll","sessionsLive"]]
    for entry in out["requests"]:
        if "gt" in entry:
            entry["risk"]="Alto" if entry["gt"]>=d["program"]["large"] else "Moderado" if entry["gt"]>=d["program"]["mid"] else "Bajo"
    out["refs"]=[dict(id=v["id"],name=v["name"],date=v["date"],active=v["active"]) for v in d["users"].values() if v["ref"]==actor]
    out["commissions"]=[dict(ticket=k,**v) for k,v in d["commissions"].items() if fin or v["user"]==actor]
    from reports import comparison,education
    if teach:out["education"]=education(d)
    if fin:
        from controls import DEFAULT_AWARDS
        out["history"]=comparison(d);out["awardRules"]=d.get("awardRules",DEFAULT_AWARDS)
    if not fin:
        out["commissions"]=[dict(ticket=c["ticket"],lots=c["lots"],user=actor,date=c["date"],status=c["status"],amounts=[None,c["amounts"][1],None,None,None]) for c in out["commissions"]]
    if fin:
        out.update(liability=sum(v["balance"]+v["held"] for v in d["users"].values()),backing=d["backing"],reserve=d["reserve"],reserveSplit=d["reserveSplit"],buckets=d["buckets"],reserveLog=d["reserveLog"],pool=d["missionPool"],rates=d["rates"],expenses=d["expenses"],audit=d["audit"][-300:],users=[profile(v) for v in d["users"].values() if v["role"]=="cliente"])
    from programs import extended_view
    extended_view(d,u,out)
    return out
def app(env,start):
    path=env["PATH_INFO"];method=env["REQUEST_METHOD"];headers=[("X-Content-Type-Options","nosniff"),("Referrer-Policy","same-origin"),("X-Frame-Options","DENY"),("Cache-Control","no-store"),("Content-Security-Policy","default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self' https:; script-src 'self'; frame-ancestors 'none'; form-action 'self'")]
    def send(code,b,mime="application/json; charset=utf-8"):
        if not isinstance(b,bytes):b=json.dumps(b,ensure_ascii=False).encode()
        start(code,headers+[("Content-Type",mime),("Content-Length",str(len(b)))]);return [b]
    if path=="/health":return send("200 OK",{"mode":"demo"})
    if path in ("/","/app","/login","/registro","/legal","/certificado","/certificate.js","/legal.js","/styles.css","/ui.js","/portal.js","/program.js","/coin.svg","/mark.svg","/collection.webp","/v2.css","/v2.js") or (re.fullmatch(r"/v2-[a-z0-9]+\.webp",path) and (PUBLIC/path[1:]).is_file()):
        f={"/":"index.html","/app":"app.html","/login":"app.html","/registro":"app.html","/legal":"legal.html","/certificado":"certificate.html"}.get(path,path[1:])
        return send("200 OK",(PUBLIC/f).read_bytes(),{"html":"text/html; charset=utf-8","js":"text/javascript","css":"text/css","svg":"image/svg+xml","webp":"image/webp"}[f.split(".")[-1]])
    if not path.startswith("/api/"):return send("404 Not Found",{})
    try:
        p={}
        if method=="POST":
            if env.get("CONTENT_TYPE","").split(";")[0]!="application/json" or env.get("HTTP_X_GMR")!="1":return send("403 Forbidden",{})
            length=num(env.get("CONTENT_LENGTH",0),1,4300000);p=json.loads(env["wsgi.input"].read(length));require(isinstance(p,dict),"Datos inválidos.")
            ip=env.get("HTTP_X_RENDER_CONNECTING_IP") or env.get("REMOTE_ADDR")
            with mutex:
                q=rates[(ip,path in ["/api/login","/api/register","/api/recover"])]
                while q and q[0]<time.time()-60:q.popleft()
                if len(q)>=(20 if path in ["/api/login","/api/register","/api/recover"] else 90):return send("429 Too Many Requests",{"error":"Espera un minuto para volver a intentar."})
                q.append(time.time())
        cookie=SimpleCookie();cookie.load(env.get("HTTP_COOKIE",""));token=cookie["gmr"].value if "gmr" in cookie else "";sk=hashlib.sha256(token.encode()).hexdigest()
        with transaction() as d:
            s=d["sessions"].get(sk,{});u=d["users"].get(s.get("user")) if s.get("until",0)>time.time() else None
            if u and not u["active"]:u=None
            if path=="/api/legal" and method=="GET":
                return send("200 OK",dict(versions=d["legalVersions"],countries=d["program"]["countries"]))
            if path=="/api/certificate" and method=="GET":
                cid=parse_qs(env.get("QUERY_STRING","")).get("id",[""])[0];e=next((x for x in d["enroll"] if x.get("cert")==cid),None);require(e,"Certificado inexistente.")
                return send("200 OK",dict(member=d["users"][e["user"]]["name"],course=next(i["title"] for i in d["items"] if i["id"]==e["item"]),id=cid))
            if path in ["/api/login","/api/register","/api/recover"] and method=="POST":
                email=string(p.get("email"),150).lower();require(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",email),"Correo inválido.")
                pw=string(p.get("password"),256);v=next((x for x in d["users"].values() if x["email"]==email),None);reply={}
                if path=="/api/register":
                    require(len(pw)>=12 and p.get("terms")==True,"Acepta los términos y usa al menos 12 caracteres.");ref=p.get("ref","").strip().lower();require(not ref or ref in d["users"] and d["users"][ref]["role"]=="cliente","Código de referido inválido.")
                    from programs import latest
                    country=p.get("country","DO");require(country in d["program"]["countries"],"Registro no disponible en este país.")
                    v=member(d,"gm-"+uid()[:9],string(p.get("name"),75),email,pw,ref=ref or None);v.update(country=country,accepted=latest(d));d["accept"].append(dict(user=v["id"],versions=v["accepted"],date=now()))
                    recovery=secrets.token_urlsafe(24);d["resets"][v["id"]]=hashlib.sha256(recovery.encode()).hexdigest();reply["recovery"]=recovery
                elif path=="/api/recover":
                    require(v and len(pw)>=12 and hmac.compare_digest(d["resets"].get(v["id"],"-"),hashlib.sha256(str(p.get("code","")).encode()).hexdigest()),"Datos de recuperación inválidos.")
                    v["pw"]=hashed(pw);v.pop("totp",None);v.pop("pendingTotp",None);recovery=secrets.token_urlsafe(24);d["resets"][v["id"]]=hashlib.sha256(recovery.encode()).hexdigest();reply["recovery"]=recovery;d["sessions"]={k:x for k,x in d["sessions"].items() if x["user"]!=v["id"]}
                else:
                    from security import check
                    require(v and v["active"] and verify(pw,v["pw"]),"Credenciales incorrectas.")
                    require(not v.get("totp") or check(v["totp"],p.get("otp","")),"Introduce tu código del autenticador.")
                secret=secrets.token_urlsafe(32);d["sessions"][hashlib.sha256(secret.encode()).hexdigest()]=dict(user=v["id"],until=time.time()+8*3600,popup=True)
                headers.append(("Set-Cookie","gmr="+secret+"; Path=/; HttpOnly; SameSite=Lax; Max-Age=28800"+("; Secure" if os.getenv("RENDER") else "")));return send("200 OK",reply)
            if not u:return send("401 Unauthorized",{"error":"Inicia sesión."})
            if path=="/api/state" and method=="GET":
                data=view(d,u);data["popup"]=s["popup"];return send("200 OK",data)
            if path=="/api/image" and method=="GET":
                iid=parse_qs(env["QUERY_STRING"]).get("id",[""])[0];asset=d.get("images",{}).get(iid);require(asset,"Imagen inexistente.")
                return send("200 OK",base64.b64decode(asset["data"]),asset["type"])
            if path=="/api/qr" and method=="GET":
                import qrcode
                from qrcode.image.svg import SvgPathImage
                from io import BytesIO
                link=(os.environ.get("RENDER_EXTERNAL_URL") or "http://localhost:8100")+"/registro?ref="+u["id"]
                pic=qrcode.make(link,image_factory=SvgPathImage);out=BytesIO();pic.save(out);return send("200 OK",out.getvalue(),"image/svg+xml")
            if path=="/api/file" and method=="GET":
                iid=parse_qs(env["QUERY_STRING"]).get("id",[""])[0];it=next((x for x in d["items"] if x["id"]==iid and x.get("file")),None)
                require(it and (u["role"] in ["instructor","superadmin"] or it["active"] and any(x["user"]==u["id"] and x["item"]==iid for x in d["enroll"])),"Archivo restringido.");return send("200 OK",base64.b64decode(it["file"]["data"]),it["file"]["type"])
            if method!="POST":return send("404 Not Found",{})
            if path=="/api/backup":
                from security import check
                require(u["role"]=="superadmin" and verify(p.get("password",""),u["pw"]) and (not u.get("totp") or check(u["totp"],p.get("otp",""))),"Autorización de respaldo inválida.")
                import gzip
                export=dict(d,sessions={})
                audit(d,u["id"],"Copia de seguridad","Exportación privada solicitada")
                headers.append(("Content-Disposition",'attachment; filename="gold-master-rewards-backup.json.gz"'))
                return send("200 OK",gzip.compress(json.dumps(export).encode()),"application/gzip")
            if path=="/api/mfa":
                from security import manage
                result=manage(d,u,p.get("action"),p);require(result,"Opción inválida.");return send("200 OK",result)
            if path=="/api/logout":d["sessions"].pop(sk,None);headers.append(("Set-Cookie","gmr=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"))
            elif path=="/api/dismiss":s["popup"]=False
            elif path=="/api/action":
                key=u["id"]+"/"+string(p.get("nonce"),80)
                if key not in d["keys"]:
                    run(d,u,p.get("action"),p);require(d["backing"]==sum(v["balance"]+v["held"] for v in d["users"].values()),"Error de conciliación.");d["keys"][key]=now()
            elif path=="/api/restore":
                require(u["role"]=="superadmin" and p.get("confirm")=="RESTAURAR" and verify(p.get("password",""),u["pw"]),"Confirmación incorrecta.")
                snapshot=seed();d.clear();d.update(snapshot);audit(d,u["id"],"Restauración","Restauración de demostración")
            else:return send("404 Not Found",{})
            return send("200 OK",{"ok":True})
    except (ValueError,KeyError,TypeError,InvalidOperation) as e:return send("400 Bad Request",{"error":str(e)[:180]})
    except Exception:
        import traceback;traceback.print_exc();return send("503 Service Unavailable",{"error":"No se pudo completar la operación."})
if __name__=="__main__":
    from wsgiref.simple_server import make_server
    make_server("127.0.0.1",int(os.getenv("PORT","8100")),app).serve_forever()

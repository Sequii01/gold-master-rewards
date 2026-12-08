"""Configuración progresiva, conciliación, campañas y reglas de acceso."""
from economy import *
from urllib.parse import urlsplit
LEGAL=["Términos generales","Gold Tokens","Referidos","Política financiera","Privacidad","Política comercial","Riesgos y conflictos"]
COUNTRIES=["DO","PR","US","MX","CO","ES","AR","CL","PE","EC","PA","CR","OT"]
def migrate(d):
    if "program" in d:return
    d["program"]=dict(countries=list(COUNTRIES),methods=["USDT","Transferencia bancaria","Plataforma de pago"],large=100000,mid=50000,history=False,discounts=[0,0,0,0,0,0],costAcquire=0,costRetain=0)
    d["pipeline"]={};d["campaigns"]=[];d["legalVersions"]=[dict(title=x,version=1,text="Documento de demostración. Consulta el apartado correspondiente en los términos del programa.",date=now()) for x in LEGAL]
    d["reservePending"]=[];d["lessons"]=[];d["tracking"]=[];d["workflows"]=[]
    d["campaigns"].append(dict(id="founders",title="Gold Master Founders",description="Doble experiencia en la misión de bienvenida y descuento Founders en la tienda.",start=now()[:10],end=(datetime.now(RD)+timedelta(days=30)).date().isoformat(),active=True,multiplier=2,discount=5,mission=next(i["id"] for i in d["items"] if i["kind"]=="mission"),members=["valeria","elena"]))
    for u in d["users"].values():u.setdefault("country","DO")
def active(c):
    return c["active"] and c["start"]<=now()[:10]<=c["end"]
def deal(d,u):
    current=rank(u["xp"])[0];index=next((i for i,r in enumerate(RANKS) if r[0]==current),None)
    base=d["program"]["discounts"][index] if index is not None else 0
    return max([base]+[c["discount"] for c in d["campaigns"] if active(c) and u["id"] in c["members"]])
def multiplier(d,u,mid):
    return max([1]+[c["multiplier"] for c in d["campaigns"] if active(c) and c["mission"]==mid and u["id"] in c["members"]])
def gate(d,u,obj):
    allow=obj.get("countries",[]);require(not allow or u.get("country","DO") in allow,"Contenido no disponible en tu territorio.")
    mode=obj.get("access","Libre")
    if mode=="Por rango":require(u["xp"]>=obj.get("minXP",0),"Rango insuficiente.")
    if mode=="VIP":require(u.get("vip"),"Esta actividad requiere membresía VIP.")
    if mode=="Por invitación":require(u["id"] in obj.get("invite",[]),"Esta actividad requiere invitación.")
    if mode=="Por misión":require(any(x["item"]==obj.get("mission") and x["user"]==u["id"] for x in d["claims"]),"Completa la misión indicada.")
def latest(d):
    return {k:max(v["version"] for v in d["legalVersions"] if v["title"]==k) for k in LEGAL}
def extended_view(d,u,out):
    admin=u["role"]=="superadmin";fin=admin or u["role"]=="finanzas";edu=admin or u["role"]=="instructor"
    out.update(discount=deal(d,u),countries=COUNTRIES,allowedCountries=d["program"]["countries"],methods=d["program"]["methods"],legalVersions=d["legalVersions"],accepted=u.get("accepted",{k:1 for k in LEGAL}),campaigns=[{k:v for k,v in c.items() if k!="members"}|{"joined":u["id"] in c["members"]} for c in d["campaigns"] if admin or active(c)])
    out["pipeline"]=[v for v in d["pipeline"].values() if fin or v["user"]==u["id"]]
    out["resources"]=[{k:v for k,v in l.items() if k!="answer"} for l in d["lessons"] if edu or any(e["user"]==u["id"] and e["item"]==l["course"] for e in d["enroll"])]
    out["tracking"]=[x for x in d["tracking"] if edu or x["user"]==u["id"]]
    if fin:out.update(program=d["program"],reservePending=d["reservePending"])
    if admin:out["workflows"]=d["workflows"]
def act(d,u,a,p):
    actor=u["id"];admin=u["role"]=="superadmin";fin=admin or u["role"]=="finanzas";teach=admin or u["role"]=="instructor";key=p.get("id")
    def user():
        v=d["users"].get(str(p.get("user","")).lower());require(v and v["role"]=="cliente","Miembro inválido.");return v
    from media import save_image
    if a=="photo":
        u["image"]=save_image(d,p.get("image"));u["name"]=string(p.get("name"),75)
    elif a=="itemImage":
        obj=next((i for i in d["items"] if i["id"]==key),None);require(obj and (admin or teach and obj["kind"] in ("course","live")),"Sin permiso.");obj["image"]=save_image(d,p.get("image"))
    elif a=="postEdit":
        require(admin,"Sin permiso.");post=next((x for x in d["posts"] if x["id"]==key),None);require(post,"Anuncio inexistente.");post.update(title=string(p["title"]),text=string(p["text"],2000),publishAt=p.get("publishAt",""))
        if p.get("image"):post["image"]=save_image(d,p["image"])
    elif a=="staff":
        require(admin,"Sin permiso.");v=d["users"].get(p["user"]);require(v and v["role"]!="superadmin" and p["role"] in ("cliente","instructor","finanzas"),"Rol no permitido.");string(p["reason"],600);v["role"]=p["role"];d["sessions"]={k:s for k,s in d["sessions"].items() if s["user"]!=v["id"]}
    elif a=="missionRules":
        require(admin,"Sin permiso.");m=next((i for i in d["items"] if i["id"]==key and i["kind"]=="mission"),None);require(m,"Misión inexistente.")
        start=datetime.fromisoformat(p["start"]).date();end=datetime.fromisoformat(p["end"]).date();require(end>=start,"Fechas inválidas.");m.update(start=start.isoformat(),end=end.isoformat(),requirement=string(p["requirement"]),minXP=num(p["minXP"]),validation=p.get("validation","Normal"))
        if m["validation"]=="Código QR":m["proofHash"]=hashlib.sha256(string(p["proof"]).encode()).hexdigest()
    elif a=="stage":
        require(fin,"Sin permiso.");v=user();ticket=string(p["ticket"],90);status=p["stage"];require(status in ["Estimada","Pendiente","Pagada"],"Estado inválido.")
        require(ticket not in d["commissions"],"La comisión ya fue conciliada.")
        q=Decimal(str(p["lots"]));require(q.is_finite() and 0<q<=100000 and q==q.quantize(Decimal(".01")),"Lotes inválidos.")
        old=d["pipeline"].get(ticket)
        if old:require(old["status"]!="Corregida" and old["user"]==v["id"] and Decimal(old["lots"])==q and old["status"]!=status,"Operación duplicada o inconsistente.")
        if status=="Pagada":commission(d,v,q,ticket)
        elif old:require(old["status"]=="Estimada" and status=="Pendiente","Transición inválida.")
        d["pipeline"][ticket]=dict(ticket=ticket,user=v["id"],lots=str(q),status=status,date=now(),gt=int(q*d["rates"][1]),refgt=int(q*d["rates"][2]))
    elif a=="program":
        require(admin,"Sin permiso.");cfg=d["program"]
        if p["key"]=="territory":
            vals=[x.strip().upper() for x in string(p["value"]).split(",")];require(all(x in COUNTRIES for x in vals),"Código territorial inválido.");cfg["countries"]=vals
        elif p["key"]=="risk":
            cfg["mid"]=num(p["mid"],1);cfg["large"]=num(p["large"],cfg["mid"]+1)
        elif p["key"]=="discounts":
            vals=[num(x,0,90) for x in p["value"].split(",")];require(len(vals)==6,"Indica seis porcentajes.");cfg["discounts"]=vals
        elif p["key"]=="methods":
            vals=[string(x,65) for x in p["value"].split(",")];require(1<=len(vals)<=10,"Métodos inválidos.");cfg["methods"]=vals
        elif p["key"]=="history":
            cfg["history"]=p.get("value")=="Sí"
            for account in d["users"].values():unlock(d,account)
        elif p["key"]=="cost":
            cfg["costAcquire"]=num(p["acquire"]);cfg["costRetain"]=num(p["retain"])
        else:raise ValueError("Opción inválida.")
    elif a=="legal":
        require(admin and p["title"] in LEGAL,"Sin permiso.");k=p["title"];d["legalVersions"].append(dict(title=k,version=latest(d)[k]+1,text=string(p["text"],5000),date=now()))
    elif a=="acceptLegal":
        u["accepted"]=latest(d);unlock(d,u);d["accept"].append(dict(user=actor,versions=u["accepted"],date=now()))
    elif a=="campaign":
        require(admin,"Sin permiso.");start=datetime.fromisoformat(p["start"]).date();end=datetime.fromisoformat(p["end"]).date();require(start<=end,"Fechas inválidas.")
        mid=p["mission"];require(any(x["id"]==mid and x["kind"]=="mission" for x in d["items"]),"Selecciona una misión financiada.")
        d["campaigns"].append(dict(id=uid(),title=string(p["title"]),description=string(p["description"],1500),active=True,start=start.isoformat(),end=end.isoformat(),multiplier=num(p["multiplier"],1,5),discount=num(p["discount"],0,90),mission=mid,members=[]))
    elif a in ("joinCampaign","toggleCampaign"):
        c=next((x for x in d["campaigns"] if x["id"]==key),None);require(c,"Campaña inexistente.")
        if a=="toggleCampaign":require(admin,"Sin permiso.");c["active"]=not c["active"]
        else:require(active(c) and actor not in c["members"],"Participación no disponible.");c["members"].append(actor)
    elif a=="protect":
        require(fin,"Sin permiso.");n=num(p["gt"],1);pending=sum(x["gt"] for x in d["reservePending"] if x["status"]=="En revisión");require(n<=d["buckets"][0]-pending,"Reserva disponible insuficiente.")
        d["reservePending"].append(dict(id=uid(),author=actor,gt=n,reason=string(p["reason"],600),plan=string(p["plan"],1000),status="En revisión",date=now()))
    elif a=="protectReview":
        require(fin,"Sin permiso.");r=next((x for x in d["reservePending"] if x["id"]==key),None);require(r and r["author"]!=actor and r["status"]=="En revisión","Requiere un segundo autorizador.")
        if p["decision"]=="Aprobar":
            d["buckets"][0]-=r["gt"];d["reserve"]-=r["gt"];r["status"]="Completado";d["reserveLog"].append(dict(user=actor,date=now(),text=r["reason"],src=0,dest="Uso excepcional",amount=r["gt"]))
        else:r["status"]="Rechazado"
        r["reviewer"]=actor
    elif a=="lesson":
        require(teach,"Sin permiso.");course=next((x for x in d["items"] if x["id"]==p["course"] and x["kind"]=="course"),None);require(course,"Curso inexistente.")
        url=p.get("url","");require(not url or urlsplit(url).scheme=="https","Enlace inválido.")
        d["lessons"].append(dict(id=uid(),course=course["id"],module=string(p["module"]),title=string(p["title"]),text=string(p["text"],10000),url=url))
    elif a=="lessonProgress":
        l=next((x for x in d["lessons"] if x["id"]==key),None);require(l and any(x["user"]==actor and x["item"]==l["course"] for x in d["enroll"]),"Primero inscríbete.")
        t=next((x for x in d["tracking"] if x["user"]==actor and x["lesson"]==key),None)
        if not t:t=dict(user=actor,lesson=key,seconds=0,done=False);d["tracking"].append(t)
        t.update(seconds=num(p.get("seconds",0),0,86400),done=t["done"] or p.get("done")=="Sí",date=now())
    elif a=="access":
        require(teach,"Sin permiso.");obj=next((i for i in d["items"] if i["id"]==key and (admin or i["kind"] in ("course","live"))),None);require(obj,"Contenido inexistente.")
        mode=p["mode"];require(mode in ["Libre","Por rango","VIP","Por invitación","Por misión"],"Modalidad inválida.")
        obj.update(access=mode,minXP=num(p["minXP"]),invite=[v.strip() for v in p.get("invite","").split(",")],mission=p.get("mission"),countries=[v.strip().upper() for v in p.get("countries","").split(",") if v.strip()])
    elif a=="vip":require(admin,"Sin permiso.");v=user();v["vip"]=not v.get("vip",False)
    elif a=="channel":
        require(admin,"Sin permiso.");c=p["channel"];require(c in ["Telegram","Correo electrónico","Web Push"],"Canal inválido.")
        d["workflows"].append(dict(date=now(),channel=c,status="Simulado",text=string(p["text"],1500)))
    else:return False
    audit(d,actor,a,str(p.get("reason") or key or a));return True

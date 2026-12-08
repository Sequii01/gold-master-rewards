from datetime import datetime,timedelta
from economy import *
def extended(d,u,a,p):
    admin=u["role"]=="superadmin";fin=admin or u["role"]=="finanzas";actor=u["id"];key=p.get("id");reason=p.get("reason","")
    if a=="manageMember":
        require(admin,"Sin permiso.");v=d["users"].get(p.get("user",""));require(v and v["role"]=="cliente","Miembro inválido.");string(reason,600)
        v["active"]=not v["active"];d["sessions"]={k:s for k,s in d["sessions"].items() if s["user"]!=v["id"]}
    elif a=="editItem":
        obj=next((i for i in d["items"] if i["id"]==key),None);require(obj and (admin or u["role"]=="instructor" and obj["kind"] in ("course","live")),"Sin permiso.")
        obj.update(title=string(p["title"]),description=string(p["description"],4000),category=string(p["category"]))
        if obj["kind"]=="product":obj.update(gt=num(p["gt"]),stock=num(p["stock"]))
    elif a=="orderStatus":
        require(admin,"Sin permiso.");o=next((o for o in d["orders"] if o["id"]==key),None);require(o and o["status"] in ("Confirmado","Preparando","Enviado"),"Pedido no disponible.");status=p["status"];require(status in ("Preparando","Enviado","Entregado"),"Estado inválido.");o["status"]=status;notice(d,o["user"],"Pedido · "+status)
    elif a=="attendance":
        require(admin or u["role"]=="instructor","Sin permiso.");v=d["users"].get(p["user"]);require(v,"Miembro inválido.")
        s=next((s for s in d["sessionsLive"] if s["user"]==v["id"] and s["item"]==key),None);require(s and not s.get("checked"),"Asistencia no disponible.");s["checked"]=True;xpcredit(d,v,150)
    elif a=="cancel":
        r=next((r for r in d["requests"] if r["id"]==key and r["user"]==actor),None);require(r and r["status"]=="Pendiente" and r["kind"] in ["Retiro","Transferencia"],"No se puede cancelar.")
        move(d,u,"Liberación por cancelación",r["gt"],-r["gt"],ref=key);r["status"]="Cancelado"
    elif a=="reserveMove":
        require(admin,"Sin permiso.");string(reason,600);i=num(p["source"],1,5);j=num(p["dest"],0,5);n=num(p["gt"],1);require(i!=j and d["buckets"][i]>=n,"Fondos no disponibles.");d["buckets"][i]-=n;d["buckets"][j]+=n
        d["reserveLog"].append(dict(date=now(),user=actor,text=reason,amount=n,src=i,dest=j))
    elif a=="reserveSweep":
        require(admin and datetime.now(RD).day==1,"El cierre se habilita el primer día del mes.");string(reason,600);n=num(p["gt"],1);require(n<=d["missionPool"],"Saldo comprometido o insuficiente.");d["missionPool"]-=n;d["buckets"][0]+=n;d["reserve"]+=n;d["reserveLog"].append(dict(date=now(),user=actor,text=reason,amount=n,src="Misiones",dest=0))
    else:return False
    audit(d,actor,a,reason or str(key));return True
def add_seed(d):
    from actions import run
    d["buckets"]=[d["reserve"]*x//100 for x in d["reserveSplit"]];d["reserveLog"]=[]
    for v in d["users"].values():
        d["resets"][v["id"]]=hashlib.sha256(seedpass("recovery-"+v["id"]).encode()).hexdigest()
        d["accept"].append(dict(user=v["id"],date=v["date"],version="1"))
    for x in d["items"]:
        if x["kind"]=="live":x["date"]=(datetime.now(RD)+timedelta(days=2)).isoformat(timespec="minutes")
    from programs import migrate
    migrate(d)
    product=next(i for i in d["items"] if i["kind"]=="product")
    course=next(i for i in d["items"] if i["kind"]=="course")
    live=next(i for i in d["items"] if i["kind"]=="live")
    for k,a,p in [("elena","buy",dict(cart={product["id"]:1})),("diego","withdraw",dict(gt=20000,method="USDT",extra="Sí")),("mateo","transfer",dict(gt=3000,user="alma")),("valeria","enroll",dict(id=course["id"])),("elena","enroll",dict(id=course["id"])),("elena","exam",dict(id=course["id"],answer="XP")),("andres","attend",dict(id=live["id"]))]:run(d,d["users"][k],a,p)
    for ix,(ticket,c) in enumerate(d["commissions"].items()):
        date=(datetime.now(RD)-timedelta(days=5-ix)).isoformat(timespec="seconds");c["date"]=date
        for tx in d["ledger"]:
            if tx["ref"]==ticket:tx["date"]=date
    d["ledger"].sort(key=lambda e:e["date"])

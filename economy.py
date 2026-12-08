"""Reglas de negocio de la demostración. Importes internos en milésimas de USD."""
import base64, hashlib, hmac, os, secrets, uuid
from datetime import datetime, timezone, timedelta
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

RD=ZoneInfo("America/Santo_Domingo")
RANKS=[("Bronce",1000,100),("Plata",3000,250),("Oro",7500,500),("Diamante",20000,750),("Élite",40000,1000),("Master Élite",100000,1500)]
ROLES=["superadmin","finanzas","instructor","cliente"]
def now(): return datetime.now(RD).isoformat(timespec="seconds")
def uid(): return uuid.uuid4().hex
def require(test,msg):
    if not test: raise ValueError(msg)
def num(value,minimum=0,maximum=10**11):
    try: n=int(str(value))
    except (TypeError,ValueError): raise ValueError("Introduce un número entero válido.")
    require(minimum<=n<=maximum,"Cantidad fuera del intervalo permitido.")
    return n
def string(value,limit=250):
    require(isinstance(value,str) and 0<len(value.strip())<=limit,"Revisa los campos obligatorios.")
    return value.strip()
def hashed(p,salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+"."+hashlib.scrypt(p.encode(),salt=salt.encode(),n=16384,r=8,p=1).hex()
def verify(p,h): return hmac.compare_digest(hashed(p,h.split(".")[0]),h)
def seedpass(key):
    return hmac.new(os.environ["DEMO_KEY"].encode(),key.encode(),hashlib.sha256).hexdigest()[:24]
def rank(x): return next((r for r in reversed(RANKS) if x>=r[1]),("Aspirante",0,0))
def notice(d,u,msg): d["notes"].insert(0,dict(id=uid(),user=u,text=msg,date=now()))
def audit(d,u,kind,reason): d["audit"].append(dict(id=uid(),user=u,kind=kind,text=reason,date=now()))
def member(d,key,name,email,pw,role="cliente",xp=0,ref=None):
    require(not any(v["email"]==email for v in d["users"].values()),"No se pudo registrar esta cuenta.")
    u=dict(id=key,name=name,email=email,pw=hashed(pw),role=role,xp=xp,monthXP=0,month=now()[:7],ref=ref,active=True,verified=False,opt=False,account="",ranking=False,balance=0,held=0,date=now(),terms="1",trained=False,ranks=[],code=key.upper())
    d["users"][key]=u
    return u
def move(d,u,kind,amount,hold=0,back=0,ref=None):
    require(u["balance"]+amount>=0 and u["held"]+hold>=0,"Saldo disponible insuficiente.")
    u["balance"]+=amount; u["held"]+=hold; d["backing"]+=back
    d["ledger"].append(dict(id=uid(),ref=ref or uid(),user=u["id"],kind=kind,gt=amount,held=hold,date=now()))
    notice(d,u["id"],kind+" · "+format(amount,",")+" GT")
def xpcredit(d,u,n):
    before=rank(u["xp"]); u["xp"]+=n
    month=now()[:7]; u["monthXP"]=(u["monthXP"] if u["month"]==month else 0)+n; u["month"]=month
    for name,threshold,_ in RANKS:
        if before[1]<threshold<=u["xp"]:
            u["ranks"].append(dict(name=name,date=now()))
            from controls import DEFAULT_AWARDS
            award=dict(zip((r[0] for r in RANKS),d.get("awardRules",DEFAULT_AWARDS)))[name]
            if award and d.get("buckets",[0,0])[1]>=award:
                d["buckets"][1]-=award;d["reserve"]-=award;move(d,u,"Premio de rango "+name,award,back=award)
                d["reserveLog"].append(dict(user=u["id"],date=now(),amount=award,text="Premio "+name,src=1,dest="Respaldo"))
            notice(d,u["id"],"Nuevo rango · "+name)
def eligible_ref(d,u):
    cfg=d.get("program",{})
    accepted=all(u.get("accepted",{}).get(x["title"],1)>=x["version"] for x in d.get("legalVersions",[]))
    historical=not cfg.get("history") or any(c["user"]==u["id"] for c in d["commissions"].values())
    return u["opt"] and u["trained"] and u["verified"] and accepted and historical

def commission(d,u,lots,ticket):
    require(ticket not in d["commissions"],"Esta operación ya fue conciliada.")
    require(u["opt"] and u["account"],"Primero activa cashback y vincula la cuenta simulada.")
    try: q=Decimal(str(lots))
    except InvalidOperation: raise ValueError("Lotaje inválido.")
    require(q.is_finite() and 0<q<=100000 and q==q.quantize(Decimal(".01")),"Lotaje inválido. Usa hasta dos decimales.")
    amounts=[int(q*v) for v in d["rates"]]
    require(sum(amounts)==int(q*30000),"La configuración generaría fracciones de GT.")
    retained,cash,refer,mission,reserve=amounts
    move(d,u,"Cashback confirmado",cash,back=cash,ref=ticket)
    parent=d["users"].get(u["ref"])
    if parent:
        unlocked=eligible_ref(d,parent)
        move(d,parent,"Referido confirmado",refer if unlocked else 0,0 if unlocked else refer,refer,ticket)
        if not unlocked: d["locks"].append(dict(user=parent["id"],gt=refer,ref=ticket))
    else: d["unassigned"]+=refer
    d["missionPool"]+=mission; d["reserve"]+=reserve
    if "buckets" in d:
        alloc=[reserve*x//100 for x in d["reserveSplit"]];alloc[0]+=reserve-sum(alloc)
        d["buckets"]=[x+y for x,y in zip(d["buckets"],alloc)]
        d["reserveLog"].append(dict(user=u["id"],date=now(),amount=reserve,text="Comisión "+ticket,src="Comisión",dest="Reserva"))
    d["commissions"][ticket]=dict(user=u["id"],lots=str(q),amounts=amounts,date=now(),status="Pagada y conciliada")
    unlock(d,u)
def unlock(d,u):
    if eligible_ref(d,u):
        for x in list(d["locks"]):
            if x["user"]==u["id"]:
                move(d,u,"Desbloqueo de referidos",x["gt"],-x["gt"],ref=x["ref"]); d["locks"].remove(x)
def item(kind,title,description,**fields):
    return dict(id=uid(),kind=kind,title=title,description=description,active=True,**fields)
def seed():
    d={k:[] for k in ["ledger","notes","audit","locks","items","claims","orders","requests","enroll","sessionsLive","posts","support","accept","receipts"]}
    d.update(users={},commissions={},sessions={},resets={},keys={},backing=0,reserve=0,missionPool=0,unassigned=0,rates=[25000,2000,1500,500,1000],settings=dict(store=True,cashback=True,transfers=True,withdraw=True,academy=True),expenses=0, reserveSplit=[40,18,15,12,9,6])
    for k,n,r in [("direccion","Dirección","superadmin"),("control","Control financiero","finanzas"),("docencia","Equipo académico","instructor")]:
        member(d,k,n,k+"@gmr.example",seedpass(k),r)
    names=["Alma Rivera","Diego Santos","Valeria Cruz","Mateo Reyes","Elena Ortiz","Andrés Luna"]
    keys=["alma","diego","valeria","mateo","elena","andres"]
    for i,(k,n) in enumerate(zip(keys,names)):
        u=member(d,k,n,k+"@gmr.example",seedpass(k),xp=[2850,7200,12000,28000,65000,108500][i],ref=keys[i-1] if i else None)
        u.update(opt=True,verified=True,trained=True,account="MT5-"+str(620100+i),monthXP=2000)
        u["ranks"]=[dict(name=r[0],date=now()) for r in RANKS if r[1]<=u["xp"]]
        commission(d,u,250,"GM-LOT-"+str(i+1))
    for t,desc,gt,xp in [("Tu primer paso","Lee la guía del programa y confirma que conoces la equivalencia del Gold Token.",100,150),("Encuentro de comunidad","Comparte una reflexión de la clase para revisión del equipo.",150,250),("Bitácora semanal","Describe un aprendizaje de esta semana.",500,500)]:
        m=item("mission",t,desc,gt=gt,xp=xp,stock=40,category="Educativa",mode="Automática" if gt==100 else "Manual",budget=gt*40); d["missionPool"]-=m["budget"];d["items"].append(m)
    for t,c,p,desc in [("Cuaderno de estrategia","Productos oficiales",4500,"Cuaderno de tapa rígida para registrar tus sesiones."),("Mentoría individual","Educación",12000,"Una sesión privada de planificación educativa."),("Pase Founders","Eventos",8000,"Acceso simulado al encuentro de la comunidad.")]:
        d["items"].append(item("product",t,desc,category=c,gt=p,stock=25))
    for t,cat,lesson in [("Fundamentos del Gold Token","Gold Master Rewards","Cada 1,000 GT equivalen a un dólar simulado. Los XP representan aprendizaje y participación."),("Tu bitácora de riesgo","Gestión de riesgo","Registra tus decisiones, el contexto y el resultado. El cashback depende de una comisión pagada y conciliada.")]:
        d["items"].append(item("course",t,lesson,category=cat,lesson=lesson,question="¿Qué unidad mide tu progreso educativo?",answer="XP",gt=0,xp=1000,file=None))
    d["items"].append(item("live","Laboratorio de recompensas","Clase práctica sobre el ecosistema.",date=(datetime.now(RD)+timedelta(days=2)).isoformat(timespec="minutes"),category="Clase gratuita",url=""))
    d["posts"].append(dict(id=uid(),title="Gold Master Founders",text="Te damos la bienvenida a la edición de demostración. Explora tu billetera, completa una misión y descubre la Academy.",active=True,date=now()))
    from extras import add_seed
    add_seed(d)
    return d

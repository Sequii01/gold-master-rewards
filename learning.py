"""Evaluación por porcentaje, accesos en directo y presupuestos educativos."""
from economy import *
from programs import gate
def init(d):
    d.setdefault("quizAttempts",[]);d.setdefault("invitations",[])
    for it in d["items"]:
        if it["kind"]=="course":
            it.setdefault("examParts",[dict(question=it["question"],answer=it["answer"])]);it.setdefault("passScore",100);it.setdefault("eduBudget",0);it.setdefault("eduGT",0)
        if it["kind"]=="live":it.setdefault("price",0)
def finish(d,u,obj,e,p):
    require(e and not e["done"],"Evaluación no disponible.")
    parts=obj.get("examParts") or [dict(question=obj["question"],answer=obj["answer"])]
    answers=[str(p.get("answer" if i==0 else "answer"+str(i),"")).strip().casefold() for i in range(len(parts))]
    pts=sum(x["answer"].strip().casefold()==a for x,a in zip(parts,answers));score=100*pts//len(parts);passed=score>=obj.get("passScore",100);e["attempts"]+=1
    e["score"]=score;d.setdefault("quizAttempts",[]).append(dict(user=u["id"],item=obj["id"],score=score,date=now(),passed=passed))
    if not passed:notice(d,u["id"],"Evaluación · "+str(score)+"%. Puedes repetirla.");return
    e.update(done=True,cert=uid(),finished=now());u["trained"]=True;xpcredit(d,u,obj["xp"])
    gt=obj.get("eduGT",0)
    if gt and obj.get("eduBudget",0)>=gt:
        obj["eduBudget"]-=gt;move(d,u,"Recompensa educativa",gt,back=gt,ref=e["cert"])
    elif gt:notice(d,u["id"],"Certificado emitido. Presupuesto de incentivos educativos agotado.")
    unlock(d,u);notice(d,u["id"],"Certificado emitido · "+obj["title"])
def act(d,u,a,p):
    teach=u["role"] in ("superadmin","instructor");admin=u["role"]=="superadmin";key=p.get("id")
    if a not in ["quizSetup","courseFunds","liveSetup","liveReview","quotePrice","quoteAccept","raffle"]:return False
    it=next((x for x in d["items"] if x["id"]==key),{})
    if a=="quizSetup":
        require(teach and it.get("kind")=="course","Sin permiso.");raw=string(p["lines"],4000).splitlines();require(1<=len(raw)<=12,"Usa entre una y doce preguntas.")
        pairs=[]
        for line in raw:
            require("|" in line,"Separa cada pregunta de la respuesta con |.");q,ans=line.split("|",1);pairs.append(dict(question=string(q),answer=string(ans)))
        it.update(examParts=pairs,passScore=num(p["score"],1,100),question=pairs[0]["question"],answer=pairs[0]["answer"])
    elif a=="courseFunds":
        require(admin and it.get("kind")=="course","Sin permiso.");gt=num(p["gt"],1);qty=num(p["stock"],1,5000);require(gt*qty<=d["missionPool"],"Fondo disponible insuficiente.")
        require(not it.get("eduBudget") or it.get("eduGT")==gt,"Hay compromisos vigentes con otro importe.");d["missionPool"]-=gt*qty;it["eduBudget"]=it.get("eduBudget",0)+gt*qty;it["eduGT"]=gt
    elif a=="liveSetup":
        require(teach and it.get("kind")=="live","Sin permiso.");it["price"]=num(p.get("price",0));record=p.get("record","");require(not record or record.startswith("https://"),"Usa HTTPS.");it["record"]=record;it["reviewQuestion"]=p.get("question","")[:250]
    elif a=="liveReview":
        r=next((x for x in d["sessionsLive"] if x["user"]==u["id"] and x["item"]==key and x.get("checked")),None);require(r and not r.get("review"),"Se requiere asistencia verificada.");r["review"]=string(p["text"],1000)
    elif a=="quotePrice":
        require(admin,"Sin permiso.");r=next((x for x in d["support"] if x["id"]==key and x["kind"]=="Cotización"),None);require(r and r["status"]!="Aceptada","Cotización inválida.");r.update(price=num(p["gt"],1),status="Cotizada",reply=string(p["text"],600));notice(d,r["user"],"Cotización disponible · "+str(r["price"])+" GT")
    elif a=="quoteAccept":
        r=next((x for x in d["support"] if x["id"]==key and x["kind"]=="Cotización" and x["user"]==u["id"] and x["status"]=="Cotizada"),None);require(r,"Cotización inválida.")
        require(d["settings"]["store"],"Store desactivada.");oid=uid();move(d,u,"Compra por cotización",-r["price"],back=-r["price"],ref=oid);r["status"]="Aceptada"
        d["orders"].insert(0,dict(id=oid,user=u["id"],gt=r["price"],lines=[dict(title=r["text"],qty=1,gt=r["price"])],status="Confirmado",date=now()))
    else:return False
    audit(d,u["id"],a,str(key));return True

from economy import *
from urllib.parse import urlsplit

def run(d,u,a,p):
    actor=u["id"]; admin=u["role"]=="superadmin"; finance=u["role"] in ("superadmin","finanzas"); teach=admin or u["role"]=="instructor"
    from programs import act,gate,deal,multiplier,latest
    from learning import act as edu_action,finish
    from controls import settings
    if settings(d,u,a,p):return
    from settlement import advance,product_options,settle_order
    settlements={"advanceWithdrawal":advance,"productOptions":product_options,"orderReview":settle_order}
    if a in settlements:
        settlements[a](d,u,p);return
    if act(d,u,a,p) or edu_action(d,u,a,p):return
    from extras import extended
    if extended(d,u,a,p):return
    key=p.get("id","")
    obj=next((i for i in d["items"] if i["id"]==key),{})
    if obj:gate(d,u,obj) if u["role"]=="cliente" else None
    if a in ("transfer","withdraw","buy","enroll","claim","topup"):
        require(u.get("country","DO") in d["program"]["countries"],"Función restringida en tu territorio.")
        require(u.get("accepted",{k:1 for k in latest(d)})==latest(d),"Revisa y acepta los documentos actualizados en Avisos.")
    def target():
        v=d["users"].get(p.get("user","").lower()); require(v and v["role"]=="cliente","Identificador de miembro inválido."); return v
    def enabled(k): require(d["settings"][k],"Función desactivada.")
    def amount(): return num(p.get("gt"),1)
    def request(kind,gt,**extra):
        row=dict(id=uid(),user=actor,kind=kind,gt=gt,status="Pendiente",date=now(),reviewers=[],**extra)
        d["requests"].insert(0,row); return row
    def fulfill(m,user):
        require(m["budget"]>=m["gt"],"Presupuesto agotado.")
        m["budget"]-=m["gt"];move(d,user,"Misión completada",m["gt"],back=m["gt"]);xpcredit(d,user,m["xp"]*multiplier(d,user,m["id"]))
    if a=="topup":
        gt=amount();move(d,u,"Adquisición simulada",gt,back=gt)
    elif a in ["transfer","withdraw"]:
        enabled("transfers" if a=="transfer" else "withdraw");gt=amount()
        if a=="transfer":
            dest=target();require(dest!=u,"Selecciona otro miembro.");r=request("Transferencia",gt,dest=dest["id"])
        else:
            require(gt>=20000,"El mínimo es 20,000 GT.");method=p.get("method");require(method in d["program"]["methods"],"Método inválido.")
            ordinary=datetime.now(RD).day==15 or (datetime.now(RD)+timedelta(days=1)).day==1
            require(ordinary or p.get("extra")=="Sí","Fuera de las fechas ordinarias debes elegir solicitud extraordinaria.")
            r=request("Retiro",gt,method=method,extra=not ordinary)
        move(d,u,"Bloqueo por "+r["kind"],-gt,gt,ref=r["id"])
    elif a=="review":
        r=next((v for v in d["requests"] if v["id"]==key),None)
        require(r and r["status"] in ("Pendiente","En revisión"),"Solicitud ya procesada.")
        require(finance and r["user"]!=actor and actor not in r["reviewers"],"Se requiere otro autorizador.")
        yes=p.get("decision")=="Aprobar"; usr=d["users"][r["user"]];gt=r["gt"];kind=r["kind"]
        r["reviewers"].append(actor);r["reason"]=string(p.get("reason"),600)
        if yes and (gt>=d["program"]["large"] or kind=="Ajuste GT") and len(r["reviewers"])<2:
            r["status"]="En revisión"
        else:
            if kind=="Retiro" and yes:
                r["status"]="Aprobado";r.setdefault("history",[]).append(dict(status="Aprobado",user=actor,date=now()))
                notice(d,usr["id"],"Retiro aprobado · pendiente de procesamiento");audit(d,actor,a,r["reason"]);return
            if kind in ("Retiro","Transferencia"):
                if yes:
                    move(d,usr,kind+" completado",0,-gt,-gt if kind=="Retiro" else 0,r["id"])
                    if kind=="Transferencia":move(d,d["users"][r["dest"]],"Transferencia recibida",gt,ref=r["id"])
                else:move(d,usr,"Liberación por rechazo",gt,-gt,ref=r["id"])
            if yes and kind=="Validación de misión":fulfill(next(i for i in d["items"] if i["id"]==r["item"]),usr)
            if yes and kind=="Ajuste GT":move(d,usr,"Ajuste autorizado",gt,back=gt,ref=r["id"])
            if yes and kind=="Código tardío":
                require(not usr["ref"],"Ya existe un referente.")
                parent=d["users"][r["dest"]];seen={usr["id"]}
                while parent:
                    require(parent["id"] not in seen,"Este referente crearía un ciclo.");seen.add(parent["id"]);parent=d["users"].get(parent["ref"])
                usr["ref"]=r["dest"]
            r["status"]="Completado" if yes else "Rechazado"; notice(d,usr["id"],kind+" · "+r["status"])
    elif a=="activate":
        enabled("cashback");account=string(p.get("account"),40);require(not any(v["id"]!=actor and v["account"].casefold()==account.casefold() for v in d["users"].values()),"La cuenta ya está vinculada.");u["account"]=account;u["opt"]=True;unlock(d,u)
    elif a=="ref":
        v=target();require(v!=u and not u["ref"],"Código duplicado o autorreferido.")
        parent=v
        while parent:
            require(parent!=u,"Este código crearía un ciclo.");parent=d["users"].get(parent["ref"])
        if datetime.now(RD)-datetime.fromisoformat(u["date"])>timedelta(days=7):request("Código tardío",0,dest=v["id"])
        else:u["ref"]=v["id"]
    elif a=="claim":
        require(obj.get("kind")=="mission" and obj["active"] and obj["stock"]>0,"Misión no disponible.")
        require(obj.get("start","0000")<=now()[:10]<=obj.get("end","9999") and u["xp"]>=obj.get("minXP",0),"Misión fuera de fecha o de rango.")
        if obj.get("validation")=="Código QR": require(hmac.compare_digest(obj["proofHash"],hashlib.sha256(str(p.get("proof","")).encode()).hexdigest()),"Código de asistencia inválido.")
        require(not any(x["user"]==actor and x["item"]==key for x in d["claims"]),"Ya participaste.")
        obj["stock"]-=1;d["claims"].append(dict(user=actor,item=key,date=now()))
        if obj["mode"]=="Manual":request("Validación de misión",obj["gt"],item=key,evidence=string(p.get("evidence"),1500))
        else:fulfill(obj,u)
    elif a=="buy":
        enabled("store"); lines=p.get("cart");require(isinstance(lines,dict) and 0<len(lines)<=50,"Carrito vacío.")
        total=0;detail=[];manual=False
        for iid,count in lines.items():
            prod=next((i for i in d["items"] if i["id"]==iid and i["kind"]=="product" and i["active"]),None); count=num(count,1,100)
            require(prod and prod["stock"]>=count,"Inventario insuficiente.");gate(d,u,prod);manual=manual or prod.get("manual",False);price=prod["gt"]*(100-max(deal(d,u),prod.get("promo",0)))//100;prod["stock"]-=count;total+=price*count;detail.append(dict(item=iid,title=prod["title"],qty=count,gt=price))
        if total>u["balance"] and p.get("fill")=="Sí":
            short=total-u["balance"];move(d,u,"Adquisición de GT faltantes",short,back=short)
        oid=uid()
        if manual:move(d,u,"Bloqueo por pedido",-total,total,ref=oid)
        else:move(d,u,"Compra en Store",-total,back=-total,ref=oid)
        d["orders"].insert(0,dict(id=oid,user=actor,gt=total,lines=detail,status="En revisión" if manual else "Confirmado",date=now()))
    elif a in ["enroll","exam"]:
        enabled("academy");require(obj.get("kind")=="course" and obj["active"],"Curso no disponible.")
        e=next((x for x in d["enroll"] if x["user"]==actor and x["item"]==key),None)
        if a=="enroll":
            require(not e,"Ya estás inscrito.")
            if obj["gt"]:move(d,u,"Matrícula Academy",-obj["gt"],back=-obj["gt"])
            d["enroll"].append(dict(user=actor,item=key,done=False,attempts=0,date=now()))
        else:
            finish(d,u,obj,e,p)
    elif a=="attend":
        require(obj.get("kind")=="live" and obj["active"] and not any(x["user"]==actor and x["item"]==key for x in d["sessionsLive"]),"Registro no disponible.")
        if obj.get("price"):move(d,u,"Matrícula Live",-obj["price"],back=-obj["price"])
        notice(d,actor,"Clase reservada · "+obj["title"]+" · "+obj["date"])
        d["sessionsLive"].append(dict(user=actor,item=key,date=now()))
    elif a in ("support","quote"):
        from media import save_image
        d["support"].append(dict(id=uid(),image=save_image(d,p.get("image")),user=actor,kind="Cotización" if a=="quote" else "Soporte",text=string(p.get("text"),1500),date=now(),status="Abierto"))
    elif a=="reply":
        require(admin,"Sin permiso.");row=next((x for x in d["support"] if x["id"]==key),None);require(row,"Solicitud inválida.")
        row.update(status="Respondido",reply=string(p.get("text"),1500));notice(d,row["user"],row["reply"])
    elif a=="publish":
        kind=p.get("kind");require((admin and kind in ["product","mission","course","live"]) or (teach and kind in ["course","live"]),"Sin permiso.")
        row=item(kind,string(p.get("title")),string(p.get("description"),4000),category=string(p.get("category")))
        if kind in ["product","mission","course"]:row["gt"]=num(p.get("gt",0))
        if kind in ["product","mission"]:row["stock"]=num(p.get("stock"),1)
        if kind in ["mission","course"]:row["xp"]=num(p.get("xp",0))
        if kind=="mission":
            row["budget"]=row["stock"]*row["gt"];require(d["missionPool"]>=row["budget"],"Financia el presupuesto antes de publicar.");d["missionPool"]-=row["budget"];row["mode"]=p.get("mode","Manual")
        if kind=="course":
            row.update(lesson=string(p.get("lesson"),10000),question=string(p.get("question")),answer=string(p.get("answer")),file=None)
            if p.get("file"):
                f=p["file"]; data=base64.b64decode(f["data"],validate=True);require(0<len(data)<=3*1024**2 and (data.startswith(b"%PDF-") or data.startswith(b"\x89PNG\r\n\x1a\n") or data.startswith(b"\xff\xd8\xff") or data[4:8]==b"ftyp"),"Archivo no admitido (PDF, MP4, PNG o JPEG, hasta 3 MB).")
                row["file"]=dict(data=f["data"],type="application/pdf" if data.startswith(b"%PDF") else "video/mp4" if data[4:8]==b"ftyp" else "image/png" if data.startswith(b"\x89") else "image/jpeg")
        if p.get("image"):
            from media import save_image
            row["image"]=save_image(d,p["image"])
        if kind=="live":
            url=p.get("url","");require(not url or urlsplit(url).scheme=="https","Usa un enlace HTTPS.");row.update(url=url,date=datetime.fromisoformat(p["date"]).isoformat())
        d["items"].append(row)
    elif a=="toggleItem":
        require(obj and (admin or teach and obj["kind"] in ("course","live")),"Sin permiso.");obj["active"]=not obj["active"]
    elif a=="commission":
        require(finance,"Sin permiso.");ticket=string(p.get("ticket"),100);v=target()
        pending=d["pipeline"].get(ticket)
        if pending:require(pending["user"]==v["id"] and pending["status"] in ("Estimada","Pendiente") and Decimal(pending["lots"])==Decimal(str(p["lots"])),"La comisión debe coincidir con el registro pendiente.")
        commission(d,v,p.get("lots"),ticket)
        if pending:pending["status"]="Pagada"
    elif a=="adjust":
        require(finance,"Sin permiso.");v=target();reason=string(p.get("reason"),600)
        if p.get("unit")=="XP":xpcredit(d,v,num(p.get("gt"),1))
        else:
            r=request("Ajuste GT",amount(),reason=reason);r["user"]=v["id"];r["reviewers"]=[actor];r["status"]="En revisión"
    elif a=="verify":
        require(admin,"Sin permiso.");v=target();v["verified"]=True;unlock(d,v)
    elif a=="settings":
        require(admin and key in d["settings"],"Sin permiso.");d["settings"][key]=not d["settings"][key]
    elif a=="rates":
        require(admin,"Sin permiso.");rates=[num(p[k],0,30000) for k in ("retained","cash","ref","mission","reserve")]
        require(sum(rates)==30000 and all(v%100==0 for v in rates),"El total debe ser 30,000 y cada partida múltiplo de 100.");d["rates"]=rates
    elif a=="announce":
        from media import save_image
        require(admin,"Sin permiso.");d["posts"].insert(0,dict(id=uid(),image=save_image(d,p.get("image")),publishAt=p.get("publishAt",""),title=string(p.get("title")),text=string(p.get("text"),2000),date=now(),active=True))
    elif a=="togglePost":
        require(admin,"Sin permiso.");r=next((x for x in d["posts"] if x["id"]==key),None);require(r,"Anuncio inexistente.");r["active"]=not r["active"]
    elif a=="ranking":u["ranking"]=not u["ranking"]
    elif a=="expense":
        require(finance,"Sin permiso.");d["expenses"]+=num(p["gt"],1);string(p["reason"],500)
    else:raise ValueError("Acción desconocida.")
    audit(d,actor,a,str(p.get("reason") or key or a)[:600])
    require(d["backing"]==sum(x["balance"]+x["held"] for x in d["users"].values()),"Error de conciliación.")

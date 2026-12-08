"""Liquidación simulada y reglas de aprobación de la tienda."""
from economy import audit, move, notice, now, num, require, string

def advance(d,u,p):
    require(u["role"] in ("superadmin","finanzas"),"Sin permiso.")
    r=next((x for x in d["requests"] if x["id"]==p["id"] and x["kind"]=="Retiro"),None)
    require(r and r["user"]!=u["id"] and r["status"] in ("Aprobado","Procesando"),"Retiro no disponible.")
    if r["status"]=="Aprobado":r["status"]="Procesando"
    else:
        move(d,d["users"][r["user"]],"Retiro completado",0,-r["gt"],-r["gt"],r["id"])
        r["status"]="Completado"
    r.setdefault("history",[]).append(dict(status=r["status"],user=u["id"],date=now()))
    notice(d,r["user"],"Retiro · "+r["status"]);audit(d,u["id"],"Liquidación simulada",r["id"])

def product_options(d,u,p):
    require(u["role"]=="superadmin","Sin permiso.")
    it=next((x for x in d["items"] if x["id"]==p["id"] and x["kind"]=="product"),None);require(it,"Producto inexistente.")
    it.update(manual=p.get("approval")=="Manual",featured=p.get("featured")=="Sí",promo=num(p.get("promo",0),0,90))
    audit(d,u["id"],"Condiciones del producto",it["id"])

def settle_order(d,u,p):
    require(u["role"]=="superadmin","Sin permiso.")
    order=next((x for x in d["orders"] if x["id"]==p["id"] and x["status"]=="En revisión"),None)
    require(order and order["user"]!=u["id"],"Pedido no disponible.");member=d["users"][order["user"]];gt=order["gt"]
    reason=string(p["reason"],500)
    if p["decision"]=="Aprobar":
        move(d,member,"Canje de Store aprobado",0,-gt,-gt,order["id"]);order["status"]="Confirmado"
    else:
        for line in order["lines"]:
            it=next(x for x in d["items"] if x["id"]==line["item"]);it["stock"]+=line["qty"]
        move(d,member,"Liberación por pedido rechazado",gt,-gt,ref=order["id"]);order["status"]="Rechazado"
    notice(d,member["id"],"Pedido · "+order["status"]);audit(d,u["id"],"Dictamen de pedido",reason)

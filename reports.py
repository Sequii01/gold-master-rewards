"""Resumen contable y comparación temporal, sin servicios externos."""
from collections import Counter
from datetime import datetime
from economy import RD,now
def comparison(d):
    months={}
    def month(date):
        return months.setdefault(date[:7],dict(lots=0,paid=0,retained=0,issued=0,used=0,retired=0,members=0))
    for c in d["commissions"].values():
        row=month(c["date"]);row["lots"]+=float(c["lots"]);row["paid"]+=sum(c["amounts"]);row["retained"]+=c["amounts"][0]
    for x in d["ledger"]:
        row=month(x["date"]);delta=x["gt"]+x["held"]
        if x["kind"] in ("Transferencia completado","Transferencia recibida"):continue
        if delta>0:row["issued"]+=delta
        if delta<0:row["retired" if x["kind"].startswith("Retiro") else "used"]-=delta
    for u in d["users"].values():
        if u["role"]=="cliente":month(u["date"])["members"]+=1
    return [dict(month=k,**v) for k,v in sorted(months.items())]
def education(d):
    l=d["ledger"];return dict(active=len({x["user"] for x in d["enroll"] if not x["done"]}),xp=sum(next((i.get("xp",0) for i in d["items"] if i["id"]==x["item"]),0) for x in d["enroll"] if x["done"]),gt=sum(x["gt"] for x in l if x["kind"]=="Recompensa educativa"),sales=-sum(x["gt"] for x in l if x["kind"]=="Matrícula Academy"),attendance=sum(bool(x.get("checked")) for x in d["sessionsLive"]),popular=Counter(x["item"] for x in d["enroll"]))

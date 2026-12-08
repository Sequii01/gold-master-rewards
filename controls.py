from economy import RANKS,num,require,now,audit,string
DEFAULT_AWARDS=[0,2500,10000,25000,100000,250000]
def settings(d,u,a,p):
    if a not in ("awardRules","reserveSplit","providerCorrection"):return False
    require(u["role"]=="superadmin","Sin permiso.")
    if a=="awardRules":
        vals=[num(x,0,1000000) for x in p["values"].split(",")];require(len(vals)==6,"Introduce un premio por rango.")
        d["awardRules"]=vals
    elif a=="reserveSplit":
        vals=[num(x,0,100) for x in p["values"].split(",")];require(len(vals)==6 and sum(vals)==100,"Se requieren seis porcentajes que sumen 100.")
        d["reserveSplit"]=vals
    else:
        t=string(p["ticket"]);r=d["pipeline"].get(t);require(r and t not in d["commissions"],"Solo se pueden corregir registros sin conciliar.")
        require(r["status"]!="Corregida","Esta operación ya fue corregida.");r["oldStatus"]=r["status"];r["status"]="Corregida";r["correction"]=string(p["reason"],800);r["updated"]=now()
    audit(d,u["id"],a,string(p["reason"],800));return True

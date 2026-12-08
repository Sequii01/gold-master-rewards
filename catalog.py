"""Contenido ficticio inicial. Migración aditiva de una sola ejecución."""
from datetime import datetime,timedelta
from economy import item,uid,now,RD

def populate(d):
    if d.get("catalogRevision",0)>=1:return
    d["catalogRevision"]=1
    for i,k in enumerate(("alma","diego","valeria","mateo","elena","andres")):
        if k in d["users"]:d["users"][k]["portrait"]=i
    products=[x for x in d["items"] if x["kind"]=="product"]
    for x in products:
        cells={"Cuaderno de estrategia":6,"Mentoría individual":7,"Pase Founders":8}
        if x["title"] in cells:x.update(art=cells[x["title"]],featured=True)
    for title,cat,gt in [("Teclado compacto","Tecnología",32000),("Acceso VIP mensual","Membresías VIP",18000),("Tarjeta educativa","Tarjetas de regalo",10000),("Visita al estudio","Experiencias",40000),("Escapada de aprendizaje","Viajes",180000),("Colección de insignias","Premios especiales",28000)]:
        d["items"].append(item("product",title,"Recompensa de demostración del catálogo Gold Master RD.",category=cat,gt=gt,stock=10,manual=cat in ("Viajes","Experiencias")))
    courses=[
        ("Primeros pasos en una cuenta de práctica","Trading desde cero","Distingue el saldo, la actividad y el historial de una cuenta de práctica.","¿Qué cuenta usamos aquí?","Práctica"),
        ("Organiza un registro de operaciones","Trading avanzado","Documenta fecha, símbolo, volumen y motivo de cada decisión ficticia.","¿Qué campo identifica el instrumento?","Símbolo"),
        ("Diario de decisiones","Psicología del trading","Escribe el contexto y las emociones antes de revisar un resultado simulado.","¿Qué documento recoge tus reflexiones?","Diario"),
        ("Lee tu estado de cuenta ficticio","Vantage","Relaciona usuario, cuenta y ticket en un informe de ejemplo.","¿Qué identificador distingue la operación?","Ticket"),
        ("Conoce el historial de MT5","MetaTrader 5","Identifica el instrumento y el volumen en un registro de práctica.","¿Qué campo expresa el tamaño de la operación?","Volumen"),
        ("Invitaciones responsables","Referidos y marketing responsable","Explica que la demostración es ficticia y respeta la decisión de quien recibe la invitación.","¿Cuántos niveles reconoce el programa?","Uno"),
        ("Presupuesto de la comunidad","Educación financiera","Distingue el presupuesto disponible del comprometido antes de publicar una misión.","¿Qué presupuesto ya está asignado?","Comprometido"),
        ("Clase de bienvenida","Clases grabadas","Repasa el recorrido de una misión desde la inscripción hasta el libro de movimientos.","¿Dónde consultas los GT registrados?","Billetera")]
    for title,cat,lesson,q,ans in courses:
        d["items"].append(item("course",title,lesson,category=cat,lesson=lesson,question=q,answer=ans,gt=0,xp=1000,file=None))
    for course in [x for x in d["items"] if x["kind"]=="course"]:
        for title,txt in [("Conceptos y contexto",course["lesson"]),("Aplicación en la plataforma","Revisa la explicación anterior, localiza el concepto en el panel y completa la evaluación del curso.")]:
            d["lessons"].append(dict(id=uid(),course=course["id"],module="Ruta inicial",title=title,text=txt,url=""))
    for cat,title,gt,xp in [("Diaria","Revisa tu bitácora",50,100),("Semanal","Comparte tu aprendizaje semanal",500,500),("Mensual","Balance de aprendizaje del mes",1000,2000),("Comunitaria","Participa en el foro de bienvenida",100,150),("Marketing autorizado","Comparte la pieza autorizada",50,100),("Extraordinaria","Asiste al encuentro Founders",150,250),("Exclusiva por rango","Mesa de miembros Oro",150,250)]:
        count=12;budget=count*gt
        if budget>d["missionPool"]:continue
        d["missionPool"]-=budget;d["items"].append(item("mission",title,"Envía una breve evidencia de tu participación para que el equipo la revise.",category=cat,gt=gt,xp=xp,stock=count,budget=budget,mode="Manual",minXP=7500 if cat=="Exclusiva por rango" else 0))

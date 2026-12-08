"use strict";
let adminTab="",draftKind="course";
const tabNames={overview:"Indicadores",people:"Miembros",review:"Solicitudes",finance:"Finanzas",catalog:"Contenido",academy:"Estadísticas educativas",marketing:"Comunicados",support:"Soporte",config:"Configuración",audit:"Auditoría"};
function adminPage(){
const u=state.user,superuser=u.role==="superadmin",fin=superuser||u.role==="finanzas",teacher=superuser||u.role==="instructor";
const tabs=superuser?Object.keys(tabNames):fin?["overview","people","review","finance","audit"]:["catalog","academy"];
if(!tabs.includes(adminTab))adminTab=tabs[0];let body="";
if(adminTab==="overview"||adminTab==="finance"){
 const sums=state.commissions.reduce((s,x)=>s.map((v,i)=>v+x.amounts[i]),[0,0,0,0,0]);let total=sums.reduce((a,b)=>a+b,0);
 body=metrics([["Comisiones recibidas",usd(total)],["Retenido antes de gastos",usd(sums[0])],["Rentabilidad estimada",usd(sums[0]-state.expenses)],["Respaldo de GT",usd(state.backing)],["Fondo de reserva",usd(state.reserve)],["Misiones sin comprometer",usd(state.pool)]])+panel("Distribución por comisión pagada",table(["Partida","Total simulado"],["Empresa","Cashback","Referidos","Misiones","Reserva"].map((k,i)=>[k,usd(sums[i])])))
 if(adminTab==="finance")body+=panel("Reserva empresarial",table(["Categoría","Distribución","Asignación teórica"],["Reserva protegida","Premios de rango","Sorteos","Campañas","Eventos","Plataforma"].map((k,i)=>[k,state.reserveSplit[i]+"%",usd(state.buckets[i])])))+'<div class="grid">'+panel("Conciliar comisión simulada",form("commission",input("user","ID del miembro")+input("ticket","ID único de operación")+input("lots","Lotes elegibles pagados","number"),"Simular recepción"))+panel("Registrar gasto operativo",form("expense",input("gt","Importe en milésimas de USD","number")+input("reason","Justificación"),"Registrar gasto"))+'</div>'+panel("Simulador financiero",form("scenario",input("members","Miembros","number",100)+input("lots","Lotes mensuales por miembro","number",15)+input("cost","Gastos mensuales en USD","number",0)+input("growth","Crecimiento mensual (%)","number",0),"Calcular escenario")+'<div id="scenario"></div>')
}
if(adminTab==="people")body=panel("Directorio de miembros",state.users.map(v=>'<p>'+esc(v.name)+' · '+esc(v.id)+' '+button("Ver perfil","profile",v.id)+'</p>').join(""))+panel("Ajuste con justificación",form("adjust",input("user","ID del miembro")+select("unit","Unidad",["XP","GT"])+input("gt","Cantidad positiva","number")+area("reason","Justificación"),"Registrar ajuste"))+(superuser?panel("Verificación ficticia",form("verify",input("user","ID del miembro"),"Marcar como verificado")):"");
if(adminTab==="review")body=state.requests.length?state.requests.map(x=>panel(x.kind+" · "+x.status,'<p>'+esc(x.user)+' · '+fmt(x.gt)+' GT · '+esc(x.id)+'</p><p>'+esc(x.reason||x.evidence||x.method||"")+'</p>'+(['Pendiente','En revisión'].includes(x.status)?form("review",select("decision","Decisión",["Aprobar","Rechazar"])+input("reason","Justificación"),"Confirmar decisión",x.id):""))).join(""):panel("Solicitudes","<p>No hay solicitudes pendientes.</p>");
if(adminTab==="catalog"){
 let types=superuser?["course","live","mission","product"]:["course","live"];if(!types.includes(draftKind))draftKind=types[0];const labels={course:"Curso",live:"Clase en vivo",mission:"Misión",product:"Producto"};
 let f=input("title","Nombre")+area("description","Descripción")+input("category","Categoría");
 if(draftKind!=="live")f+=input("gt",draftKind==="mission"?"Recompensa GT":"Precio GT","number",0);
 if(["product","mission"].includes(draftKind))f+=input("stock","Cupo o inventario","number",10);
 if(["course","mission"].includes(draftKind))f+=input("xp","Recompensa XP","number",150);
 if(draftKind==="course")f+=area("lesson","Contenido de la lección")+input("question","Pregunta de evaluación")+input("answer","Respuesta correcta")+'<label>Material opcional · máximo 3 MB<input type="file" name="attachment" accept=".pdf,.mp4,.png,.jpg,.jpeg"></label>';
 if(draftKind==="mission")f+=select("mode","Validación",["Manual","Automática"]);
 if(draftKind==="live")f+=input("date","Fecha y hora RD","datetime-local")+input("url","Enlace Zoom opcional","url","",false);
 body=panel("Publicar contenido",'<div class="tabgroup">'+types.map(t=>button(labels[t],"kind",t)).join("")+'</div><h3>'+labels[draftKind]+'</h3>'+form("publish",f,"Publicar "+labels[draftKind].toLowerCase()))+panel("Contenido publicado",state.items.filter(x=>types.includes(x.kind)).map(x=>'<p>'+esc(x.title)+' · '+(x.active?"Activo":"Inactivo")+' '+button(x.active?"Desactivar":"Activar","toggleItem",x.id)+'</p>').join(""))
}
if(adminTab==="academy")body=metrics([["Inscripciones",state.enroll.length],["Cursos aprobados",state.enroll.filter(e=>e.done).length],["Certificados",state.enroll.filter(e=>e.cert).length],["Evaluaciones realizadas",state.enroll.reduce((n,e)=>n+e.attempts,0)],["Reservas de clase",state.sessionsLive.length],["Finalización",Math.round(100*state.enroll.filter(e=>e.done).length/Math.max(1,state.enroll.length))+"%"]])+panel("Actividad educativa",table(["Miembro","Curso","Estado","Intentos"],state.enroll.map(e=>[e.user,state.items.find(i=>i.id===e.item)?.title,e.done?"Completado":"En curso",e.attempts])));
if(adminTab==="marketing")body=panel("Publicar anuncio emergente",form("announce",input("title","Título")+area("text","Mensaje"),"Publicar anuncio"))+state.posts.map(x=>panel(x.title,'<p>'+esc(x.text)+'</p>'+button(x.active?"Desactivar":"Activar","togglePost",x.id))).join("");
if(adminTab==="support")body=state.support.length?state.support.map(x=>panel(x.kind+" · "+x.status,'<p>'+esc(x.user)+' · '+esc(x.text)+'</p>'+form("reply",area("text","Respuesta al miembro"),"Responder",x.id))).join(""):panel("Soporte","<p>Sin tickets abiertos.</p>");
if(adminTab==="config")body=panel("Funciones de demostración",Object.entries(state.settings).map(([k,v])=>'<p>'+esc(({store:"Tienda",cashback:"Cashback",transfers:"Transferencias",withdraw:"Retiros",academy:"Academia"})[k])+' · '+(v?"Activa":"Inactiva")+' '+button(v?"Desactivar":"Activar","settings",k)+'</p>').join(""))+panel("Distribución futura por lote",'<p>Milésimas de USD. Los cinco conceptos deben sumar 30,000.</p>'+form("rates",["retained","cash","ref","mission","reserve"].map((k,i)=>input(k,["Empresa","Cashback","Referidos","Misiones","Reserva"][i],"number",state.rates[i])).join(""),"Guardar configuración"))+panel("Restaurar demostración",'<p>Restablece los datos ficticios y cierra todas las sesiones. Se perderán los cambios posteriores a la carga inicial.</p>'+form("restore",input("confirm","Escribe RESTAURAR")+input("password","Contraseña de administración","password"),"Restaurar datos iniciales"));
if(adminTab==="audit")body=panel("Registro administrativo y operativo",table(["Fecha RD","Actor","Acción","Detalle"],[...state.audit].reverse().map(x=>[displayDate(x.date),x.user,x.kind,x.text])));
if(adminTab==="finance"&&superuser)body+=panel("Redistribuir reserva disponible",form("reserveMove",select("source","Origen (1 rangos, 2 sorteos, 3 campañas, 4 eventos, 5 plataforma)",[1,2,3,4,5])+select("dest","Destino (0 reserva protegida)",[0,1,2,3,4,5])+input("gt","Importe en milésimas de USD","number")+input("reason","Justificación"),"Redistribuir"))+panel("Historial de reserva",table(["Fecha RD","Concepto","Importe"],state.reserveLog.map(x=>[displayDate(x.date),x.text,usd(x.amount)])));
if(adminTab==="people"&&superuser)body+=panel("Estado de acceso",form("manageMember",input("user","ID del miembro")+input("reason","Motivo de activación o suspensión"),"Cambiar estado de acceso"));
if(adminTab==="catalog")body+=panel("Editar publicaciones",state.items.filter(x=>superuser||["course","live"].includes(x.kind)).map(x=>'<details><summary>'+esc(x.title)+'</summary>'+form("editItem",input("title","Nombre","text",x.title)+input("description","Descripción","text",x.description)+input("category","Categoría","text",x.category)+(x.kind==="product"?input("gt","Precio GT","number",x.gt)+input("stock","Inventario","number",x.stock):""),"Guardar edición",x.id)+'</details>').join(""));
if(adminTab==="catalog"&&superuser)body+=panel("Entrega de pedidos",state.orders.map(x=>form("orderStatus",'<p>'+esc(x.user)+" · "+esc(x.id.slice(0,10))+" · "+esc(x.status)+'</p>'+select("status","Estado",["Preparando","Enviado","Entregado"]),"Actualizar pedido",x.id)).join(""));
if(adminTab==="academy")body+=panel("Verificar asistencia",state.sessionsLive.map(x=>x.checked?'<p>'+esc(x.user)+' · Asistencia verificada</p>':form("attendance",'<input type="hidden" name="user" value="'+esc(x.user)+'"><p>'+esc(x.user)+' · '+esc(state.items.find(i=>i.id===x.item)?.title)+'</p>',"Confirmar asistencia",x.item)).join(""));
return '<div class="tabgroup">'+tabs.map(t=>button(tabNames[t],"adminTab",t)).join("")+'</div>'+body}
async function mutate(action,data={}){await api("action",{...data,action,nonce:crypto.randomUUID()});await refresh();msg("Cambios guardados.")}
document.addEventListener("input",e=>{if(e.target.id==="search")document.querySelectorAll(".product").forEach(p=>p.hidden=!p.dataset.search.includes(e.target.value.toLowerCase()))});
document.addEventListener("click",async e=>{let b=e.target.closest("[data-cmd]");if(!b)return;let {cmd,id}=b.dataset;
try{
if(cmd==="close"){modal.close();return}
if(cmd==="recover"){auth("recover");return}
if(cmd==="menu"){document.querySelector(".sidebar").classList.toggle("open");return}
if(cmd==="logout"){await api("logout",{});location.replace("/login");return}
if(cmd==="nav"){section=id;history.replaceState(null,"","/app#"+encodeURIComponent(id));draw();window.scrollTo(0,0);return}
if(cmd==="adminTab"){adminTab=id;draw();return}
if(cmd==="kind"){draftKind=id;draw();return}
if(cmd==="add"||cmd==="remove"){cart[id]=(cart[id]||0)+(cmd==="add"?1:-1);if(cart[id]<=0)delete cart[id];draw();msg("Carrito actualizado.");return}
if(cmd==="profile"){let v=state.users.find(x=>x.id===id);dialog(v.name,table(["Campo","Valor"],[["ID",v.id],["Correo",v.email],["Rango",rankOf(v)[0]],["Cuenta",v.account],["Verificado",v.verified?"Sí":"No"],["GT disponibles",fmt(v.balance)],["Bloqueados",fmt(v.held)],["XP",fmt(v.xp)],["Referente",v.ref||"—"]])+ledger(state.ledger.filter(x=>x.user===id)));return}
if(cmd==="confirmTransfer"){let payload=JSON.parse(b.dataset.id);b.disabled=true;await mutate("transfer",payload);modal.close();return}
b.disabled=true;await mutate(cmd,{id})
}catch(err){msg(err.message);b.disabled=false}});
modal.addEventListener("close",async()=>{if(modal.dataset.popup){delete modal.dataset.popup;state.popup=false;try{await api("dismiss",{})}catch(err){msg(err.message)}}});
document.addEventListener("submit",async e=>{e.preventDefault();let f=e.target;let a=f.dataset.action;if(!a)return;let submit=f.querySelector('[type="submit"]');if(submit.disabled)return;submit.disabled=true;let p=Object.fromEntries(new FormData(f));p.id=f.dataset.id;
try{
if(["register","login","recover"].includes(a)){p.terms=p.terms==="on";let result=await api(a,p);if(result.recovery){dialog("Guarda tu código de recuperación",'<p>Lo necesitarás para restablecer la contraseña.</p><p><code>'+esc(result.recovery)+'</code></p><a class="gold" href="/app">Entrar al panel</a>')}else location.replace("/app");return}
if(a==="restore"){await api("restore",p);location.replace("/login");return}
if(a==="scenario"){let m=Number(p.members),lots=Number(p.lots),cost=Number(p.cost),g=Number(p.growth)/100;let arr=Array.from({length:12},(_,i)=>{let l=m*lots*(1+g)**i;return [i+1,fmt(l),usd(l*30000),usd(l*(30000-state.rates[0])),usd(l*state.rates[4]),usd(l*state.rates[0]-cost*1000)]});document.querySelector("#scenario").innerHTML=table(["Mes","Lotes","Comisión","Programa","Reserva","Retenido menos gastos"],arr);return}
if(a==="transfer"){dialog("Confirmar transferencia",'<p>Se bloquearán '+esc(fmt(p.gt))+' GT para '+esc(p.user)+' hasta la revisión administrativa.</p>'+button("Confirmar solicitud","confirmTransfer",JSON.stringify(p)));return}
if(a==="publish"){p.kind=draftKind;const file=p.attachment;delete p.attachment;if(file?.size){if(file.size>3145728)throw Error("El archivo supera los 3 MB.");p.file={data:await new Promise((resolve,reject)=>{let reader=new FileReader();reader.onload=()=>resolve(reader.result.split(",")[1]);reader.onerror=reject;reader.readAsDataURL(file)})}}}
if(a==="buy")p.cart=cart;
await mutate(a,p);if(a==="buy"){cart={};draw()}
}catch(err){let box=f.querySelector(".error");if(box)box.textContent=err.message;else msg(err.message)}finally{submit.disabled=false}});
(async()=>{let route=location.pathname;if(route==="/app"){section=decodeURIComponent(location.hash.slice(1))||"Resumen";try{await refresh()}catch(e){root.textContent=e.message}}else auth(route==="/registro"?"registro":"login")})();

"use strict";
const titles={Billetera:"Saldo, solicitudes y movimientos",Cashback:"Programa de devolución por lotes conciliados",Referidos:"Tu comunidad de referidos directos",Misiones:"Actividades y recompensas disponibles",Carrera:"Tu recorrido de Bronce a Master Élite",Academy:"Cursos y rutas de aprendizaje",Live:"Calendario de clases y encuentros",Store:"Catálogo de recompensas",Avisos:"Comunicados y actividad de tu cuenta",Perfil:"Datos del miembro y seguridad",Soporte:"Atención al miembro",Admin:"Centro de inteligencia empresarial"};
const navIcon=k=>k==="Perfil"?'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg>':icon(k);
function bottomNav(nav){
 const quick=["Resumen","Billetera","Misiones","Academy"];
 return '<nav class="dock" aria-label="Navegación rápida">'+quick.map(k=>'<button data-cmd="nav" data-id="'+k+'" aria-current="'+(k===section?'page':'false')+'">'+icon(k)+(k==="Resumen"?"Inicio":k)+'</button>').join("")+'<button data-cmd="menu">'+icon("Admin")+'Más</button></nav>';
}
function lead(k){
 if(k==="Resumen")return '<div class="quick">'+["Billetera","Misiones","Academy","Store"].map(n=>'<button data-cmd="nav" data-id="'+n+'">'+icon(n)+n+'</button>').join("")+'</div>';
 if(k==="Carrera")return '<div class="rankstrip memberRanks"><div class="badges">'+state.ranks.map(([n,xp],i)=>'<div><img src="/v2-rank'+i+'.webp" alt=""><b>'+esc(n)+'</b><small>'+fmt(xp)+' XP</small></div>').join("")+'</div></div>';
 return '<div class="moduleIntro">'+navIcon(k)+'<span>'+esc(titles[k]||k)+'</span></div>';
}
let businessDays=30;
function businessView(){
 const end=new Date().toLocaleDateString("sv-SE",{timeZone:"America/Santo_Domingo"});
 const midnight=Date.parse(end+"T00:00:00-04:00"),day=86400000;
 const bins=Array(businessDays*2).fill(0),parts=[0,0,0,0,0];
 for(const c of state.commissions){
  const age=Math.floor((midnight-Date.parse(c.date.slice(0,10)+"T00:00:00-04:00"))/day);
  if(age<0||age>=bins.length)continue;
  bins[bins.length-age-1]+=c.amounts.reduce((a,b)=>a+b,0);
  if(age<businessDays)c.amounts.forEach((v,i)=>parts[i]+=v);
 }
 const prev=bins.slice(0,businessDays).reduce((a,b)=>a+b,0),current=bins.slice(businessDays),total=parts.reduce((a,b)=>a+b,0);
 const bar=current.map((v,i)=>{let date=new Date(midnight-(businessDays-1-i)*day).toISOString().slice(0,10);return '<button data-point="'+date+' · '+esc(usd(v))+'" aria-label="'+date+' · '+esc(usd(v))+'"><i style="height:'+Math.max(1,100*v/Math.max(1,...current))+'%"></i></button>'}).join("");
 return '<section class="intel"><header><div><small>COMISIONES CONCILIADAS</small><h2>'+usd(total)+'</h2></div><label>Período<select id="period">'+[7,30,90].map(n=>'<option value="'+n+'" '+(businessDays===n?'selected':'')+'>'+n+' días</option>').join("")+'</select></label></header><p>Período anterior · '+usd(prev)+'</p><div class="spark">'+bar+'</div><output id="point">Selecciona un día para consultar su importe.</output><div class="alloc">'+parts.map((v,i)=>'<div><small>'+["Empresa","Cashback","Referidos","Misiones","Reserva"][i]+'</small><b>'+usd(v)+'</b><progress value="'+v+'" max="'+(total||1)+'"></progress></div>').join("")+'</div></section>'+metrics([["Miembros",state.users.filter(u=>u.role==="cliente").length],["Solicitudes en revisión",state.requests.filter(r=>["Pendiente","En revisión"].includes(r.status)).length],["Reserva acumulada",usd(state.reserve)]]);
}
document.addEventListener("change",e=>{if(e.target.id==="period"){businessDays=Number(e.target.value);draw()}});
for(const event of ["focusin","pointerover","click"])document.addEventListener(event,e=>{let p=e.target.closest("[data-point]");if(p)document.querySelector("#point").textContent=p.dataset.point});
function memberChart(values){
 const peak=Math.max(1,...values);
 return '<div class="spark memberSpark">'+values.map((v,i)=>{
  const date=new Date(Date.now()-(6-i)*86400000).toLocaleDateString("es-DO",{timeZone:"America/Santo_Domingo",day:"numeric",month:"short"});
  return '<button data-point="'+esc(date)+' · '+fmt(v)+' GT" aria-label="'+esc(date)+' · '+fmt(v)+' GT"><i style="height:'+Math.max(1,v*100/peak)+'%"></i></button>';
 }).join("")+'</div><output id="point">Selecciona un día para ver sus entradas de GT.</output>';
}

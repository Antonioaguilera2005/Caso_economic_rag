"use strict";
const $ = id => document.getElementById(id);
let session = null, busy = false, config = null;
const states = {respondida:"Con evidencias",parcial:"Respuesta parcial",sin_evidencia:"Evidencia insuficiente",aclaracion:"Hace falta concretar"};
const labels = {disponible:"Disponible",dato_ausente:"Dato ausente",pendiente_revision:"Pendiente de revisión",sin_registro_en_corpus:"Sin registro"};
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
function showError(message){$("error").textContent=message;$("error").classList.remove("hidden");}
async function request(path,data){const r=await fetch(path,{method:data?"POST":"GET",headers:data?{"Content-Type":"application/json"}:{},body:data?JSON.stringify(data):undefined});const j=await r.json();if(!r.ok){if(j.presupuesto)$("cost").textContent=money(j.presupuesto.coste_o_reserva_usd);throw Object.assign(new Error(j.error||"No se pudo completar la solicitud."),{presupuesto:j.presupuesto});}return j;}
function link(parent,label,url){try{const u=new URL(url);if(!["http:","https:"].includes(u.protocol))return;const a=node("a",label,"source-link");a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";parent.append(a);}catch{}}
function money(value){return Number(value||0).toLocaleString("es-ES",{minimumFractionDigits:4,maximumFractionDigits:6})+" USD";}
function lock(value){busy=value;$("send").disabled=value;$("new-chat").disabled=value;$("question").disabled=value;$("working").classList.toggle("hidden",!value);}
async function createSession(){if(session)return;session=await request("/api/sesion",{autorizar_api:$("allow-api").checked,presupuesto_usd:$("budget").value});$("budget").disabled=true;$("allow-api").disabled=true;for(const [id,f] of [["export-md","md"],["export-json","json"]])$(id).href="/api/exportar?sesion="+session.id+"&formato="+f;}
function renderAnswer(r){
  const article=node("article",undefined,"message answer"),head=node("div",undefined,"answer-head");
  head.append(node("span","LA MEMORIA ECONÓMICA","answer-label"),node("span",states[r.estado]||r.estado,"badge "+(r.estado==="parcial"?"partial":r.estado==="sin_evidencia"?"empty":"")));article.append(head);
  const evidenceBox=node("div"),used=new Set();
  function openEvidence(id){const d=evidenceBox.querySelector('[data-id="'+id+'"]');if(d){d.open=true;d.scrollIntoView({behavior:"smooth",block:"nearest"});}}
  if(["sin_evidencia","aclaracion"].includes(r.estado)){article.append(node("div",r.respuesta,"notice"));}
  else{
    for(const a of r.redaccion.afirmaciones){const c=node("div",undefined,"claim");c.append(node("p",a.texto));for(const id of new Set(a.citas.map(x=>x.evidencia_id))){used.add(id);const b=node("button","Fuente "+id,"cite");b.type="button";b.addEventListener("click",()=>openEvidence(id));c.append(b);}article.append(c);}
    if(r.estado==="parcial")article.append(node("div","No dispongo de evidencia suficiente para responder: "+r.redaccion.faltante,"notice"));
  }
  for(const q of r.consultas){const r0=q.resultado,s=r0.serie,d=node("section",undefined,"dataset");d.append(node("h3",(s.indicador_nombre||s.indicador_codigo)+" · "+(s.territorio_nombre||s.territorio_codigo)),node("p",(r0.fuente.titulo||r0.fuente.fuente_id)+" · Unidad: "+s.unidad+(s.anio_base?" · Base: "+s.anio_base:""),"meta"));
    const comp=s.metadatos_complementarios||{};
    if(comp.metodo_unidad||comp.advertencia_interpretacion)d.append(node("div",comp.advertencia_interpretacion,"notice"));
    const table=node("table"),thead=node("thead"),tr=node("tr");for(const text of ["Periodo","Valor original","Estado","Referencia"])tr.append(node("th",text));thead.append(tr);table.append(thead);const tbody=node("tbody");
    for(const f of r0.resultados){const row=node("tr");for(const text of [f.periodo,f.valor?f.valor.replaceAll(".",","):"—",labels[f.estado_resultado]||f.estado_resultado,f.registro_id||"—"])row.append(node("td",text));tbody.append(row);
      for(const n of f.contexto_comparabilidad||[]){const nr=node("tr"),td=node("td",n.descripcion);td.colSpan=4;nr.append(td);tbody.append(nr);}}
    table.append(tbody);const wrap=node("div",undefined,"table-wrap");wrap.append(table);d.append(wrap);
    if(q.cambio)d.append(node("p","Diferencia entre extremos: "+q.cambio.diferencia.replaceAll(".",",")+" "+q.cambio.unidad_diferencia,"meta"));
    const notes=node("details"),sum=node("summary","Notas y documentación de la serie");notes.append(sum);for(const n of r0.advertencias||[])notes.append(node("p",n));for(const p of comp.procedencia_unidad||[])link(notes,p.titulo||("Documentación · página "+p.pagina),p.url+(p.pagina?"#page="+p.pagina:""));d.append(notes);article.append(d);
  }
  for(const e of r.evidencias){if(!used.has(e.evidencia_id))continue;const detail=node("details");detail.dataset.id=e.evidencia_id;detail.append(node("summary","Evidencia "+e.evidencia_id+" · "+e.tipo));for(const ref of e.referencias)link(detail,(ref.titulo||ref.fuente_id)+" · "+(ref.ubicacion_inicial||ref.ubicacion||"consulta reproducible"),ref.url_origen);detail.append(node("pre",e.texto));evidenceBox.append(detail);}article.append(evidenceBox);
  const foot=node("div",undefined,"answer-foot"),copy=node("button","Copiar respuesta completa","copy");copy.type="button";copy.addEventListener("click",async()=>{try{await navigator.clipboard.writeText(r.respuesta);copy.textContent="Copiada";setTimeout(()=>copy.textContent="Copiar respuesta completa",1800);}catch{showError("No se pudo copiar. Puedes descargar la respuesta completa.");}});foot.append(node("span",r.segundos+" s · Consulta conservada"),copy);article.append(foot);$("messages").append(article);$("exports").classList.remove("hidden");$("cost").textContent=money(r.presupuesto.coste_o_reserva_usd);article.scrollIntoView({behavior:"smooth",block:"start"});
}
$("question-form").addEventListener("submit",async event=>{event.preventDefault();if(busy)return;const pregunta=$("question").value.trim();if(!pregunta)return;$("error").classList.add("hidden");lock(true);let elapsed=0;$("elapsed").textContent="0 s";const timer=setInterval(()=>$("elapsed").textContent=(++elapsed)+" s",1000);try{await createSession();$("welcome").classList.add("hidden");$("messages").append(node("div",pregunta,"message question-bubble"));$("question").value="";const r=await request("/api/preguntar",{sesion:session.id,pregunta,solicitud:crypto.randomUUID()});renderAnswer(r);}catch(error){showError("La consulta no se ha completado. "+error.message);}finally{clearInterval(timer);lock(false);$("question").focus();}});
$("question").addEventListener("keydown",event=>{if(event.key==="Enter"&&!event.shiftKey){event.preventDefault();$("question-form").requestSubmit();}});
document.querySelectorAll("[data-question]").forEach(button=>button.addEventListener("click",()=>{$("question").value=button.dataset.question;$("question").focus();}));
$("new-chat").addEventListener("click",()=>{if(busy)return;session=null;$("messages").replaceChildren();$("welcome").classList.remove("hidden");$("error").classList.add("hidden");$("exports").classList.add("hidden");$("budget").disabled=false;$("allow-api").disabled=!config?.permite_api;$("cost").textContent="0,0000 USD";$("question").value="";$("question").focus();});
request("/api/config").then(c=>{config=c;$("budget").max=c.presupuesto_maximo_usd;if(Number($("budget").value)>Number(c.presupuesto_maximo_usd))$("budget").value=c.presupuesto_maximo_usd;$("allow-api").disabled=!c.permite_api;if(!c.permite_api)$("mode-note").textContent="Esta ejecución reutiliza respuestas guardadas. Las preguntas nuevas necesitan iniciar el servidor con API habilitada.";}).catch(e=>showError(e.message));

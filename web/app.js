"use strict";
const $=id=>document.getElementById(id);
let session=null,busy=false;
const states={respondida:"Con evidencias",parcial:"Respuesta parcial",sin_evidencia:"Evidencia insuficiente",aclaracion:"Necesito concretar"};
const labels={disponible:"Disponible",dato_ausente:"Dato ausente",pendiente_revision:"Pendiente de revisión",sin_registro_en_corpus:"Sin registro"};
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined&&text!==null)n.textContent=text;if(cls)n.className=cls;return n;}
function showError(message){$("error").textContent=message;$("error").classList.remove("hidden");}
async function request(path,data){const r=await fetch(path,{method:data?"POST":"GET",headers:data?{"Content-Type":"application/json"}:{},body:data?JSON.stringify(data):undefined});const j=await r.json();if(!r.ok)throw Object.assign(new Error(j.error||"No se pudo completar la consulta."),{tipo:j.tipo});return j;}
function link(parent,label,url){try{const u=new URL(url);if(!["http:","https:"].includes(u.protocol))return;const a=node("a",label,"source-link");a.href=u.href;a.target="_blank";a.rel="noopener noreferrer";parent.append(a);}catch{}}
function lock(value){busy=value;for(const id of ["send","new-chat","question"])$(id).disabled=value;$("working").classList.toggle("hidden",!value);}
async function createSession(){if(session)return;session=await request("/api/sesion",{});for(const[id,format]of[["export-md","md"],["export-json","json"]])$(id).href="/api/exportar?sesion="+session.id+"&formato="+format;}
function renderAnswer(r){
  const article=node("article",undefined,"message answer"),head=node("div",undefined,"answer-head");
  head.append(node("span","m","mini-icon"),node("span","Memoria económica","answer-label"),node("span",states[r.estado]||r.estado,"badge "+(["parcial","sin_evidencia"].includes(r.estado)?"partial":"")));article.append(head);
  const evidenceBox=node("details",undefined,"sources"),used=new Set(),evidenceDetails=new Map();
  function openEvidence(id){const detail=evidenceDetails.get(id);if(detail){evidenceBox.open=true;detail.open=true;detail.scrollIntoView({behavior:"smooth",block:"nearest"});}}
  if(["sin_evidencia","aclaracion"].includes(r.estado))article.append(node("div",r.respuesta,"notice"));
  else{
    for(const a of r.redaccion.afirmaciones){const claim=node("div",undefined,"claim");claim.append(node("p",a.texto));for(const id of new Set(a.citas.map(c=>c.evidencia_id))){used.add(id);const b=node("button","Fuente "+id.replace(/^E0*/,""),"cite");b.type="button";b.addEventListener("click",()=>openEvidence(id));claim.append(b);}article.append(claim);}
    if(r.estado==="parcial")article.append(node("div","No dispongo de evidencia suficiente para responder: "+r.redaccion.faltante,"notice"));
  }
  for(const q of r.consultas){const result=q.resultado,s=result.serie,d=node("section",undefined,"dataset"),comp=s.metadatos_complementarios||{};
    d.append(node("h3",(s.indicador_nombre||comp.dimensiones?.na_item?.etiqueta||s.indicador_codigo)+" · "+(s.territorio_nombre||s.territorio_codigo||"Ámbito publicado")),node("p",result.fuente.titulo+" · Unidad: "+(comp.unidad_etiqueta||s.unidad||"No verificada")+(s.anio_base?" · Base: "+s.anio_base:""),"meta"));
    if(comp.advertencia_interpretacion)d.append(node("div",comp.advertencia_interpretacion,"notice"));
    const table=node("table"),thead=node("thead"),header=node("tr");for(const t of["Periodo","Valor original","Estado","Referencia"])header.append(node("th",t));thead.append(header);table.append(thead);const tbody=node("tbody");
    for(const f of result.resultados){const row=node("tr");for(const t of[f.periodo,f.valor!==null&&f.valor!==undefined&&f.valor!==""?String(f.valor).replaceAll(".",","):"—",labels[f.estado_resultado]||f.estado_resultado,f.registro_id||"—"])row.append(node("td",t));tbody.append(row);
      for(const note of f.contexto_comparabilidad||[]){const nr=node("tr"),td=node("td",note.descripcion);td.colSpan=4;nr.append(td);tbody.append(nr);}}
    table.append(tbody);const wrap=node("div",undefined,"table-wrap");wrap.append(table);
    if(result.resultados.length>8){const dataDetails=node("details");dataDetails.append(node("summary","Ver las "+result.resultados.length+" observaciones"),wrap);d.append(dataDetails);}else d.append(wrap);
    if(q.cambio)d.append(node("p","Diferencia entre extremos: "+q.cambio.diferencia.replaceAll(".",",")+" "+q.cambio.unidad_diferencia,"meta"));
    const notes=node("details");notes.append(node("summary","Definición, notas y documentación"));for(const n of result.advertencias||[])notes.append(node("p",n));for(const p of comp.procedencia_unidad||[])link(notes,p.titulo||("Documentación · página "+p.pagina),p.url+(p.pagina?"#page="+p.pagina:""));d.append(notes);article.append(d);
  }
  if(used.size){evidenceBox.append(node("summary","Fuentes y evidencias · "+used.size));for(const e of r.evidencias){if(!used.has(e.evidencia_id))continue;const detail=node("details"),reference=e.referencias[0]||{};detail.append(node("summary","Fuente "+e.evidencia_id.replace(/^E0*/,"")+" · "+(reference.titulo||e.titulo||"Evidencia citada")));for(const ref of e.referencias)link(detail,(ref.titulo||ref.fuente_id)+" · "+(ref.ubicacion_inicial||ref.ubicacion||"Documento original"),ref.url_origen);detail.append(node("pre",e.texto));evidenceDetails.set(e.evidencia_id,detail);evidenceBox.append(detail);}article.append(evidenceBox);}
  const foot=node("div",undefined,"answer-foot"),copy=node("button","Copiar respuesta completa","copy");copy.type="button";copy.addEventListener("click",async()=>{try{await navigator.clipboard.writeText(r.respuesta);copy.textContent="Copiada";setTimeout(()=>copy.textContent="Copiar respuesta completa",1800);}catch{showError("No se pudo copiar. Puedes descargar la conversación completa.");}});foot.append(node("span",r.segundos+" s · Respuesta conservada"),copy);article.append(foot);$("messages").append(article);$("exports").classList.remove("hidden");article.scrollIntoView({behavior:"smooth",block:"start"});
}
$("question-form").addEventListener("submit",async event=>{event.preventDefault();if(busy)return;const pregunta=$("question").value.trim();if(!pregunta)return;$("error").classList.add("hidden");lock(true);let elapsed=0;$("elapsed").textContent="0 s";const timer=setInterval(()=>$("elapsed").textContent=(++elapsed)+" s",1000);try{await createSession();$("welcome").classList.add("hidden");$("messages").append(node("div",pregunta,"message question-bubble"));$("question").value="";renderAnswer(await request("/api/preguntar",{sesion:session.id,pregunta,solicitud:crypto.randomUUID()}));}catch(error){showError(error.tipo==="saldo_insuficiente"?error.message:"La consulta no se ha completado. "+error.message);}finally{clearInterval(timer);lock(false);$("question").focus();}});
$("question").addEventListener("keydown",event=>{if(event.key==="Enter"&&!event.shiftKey){event.preventDefault();$("question-form").requestSubmit();}});
document.querySelectorAll("[data-question]").forEach(button=>button.addEventListener("click",()=>{$("question").value=button.dataset.question;$("question").focus();}));
$("new-chat").addEventListener("click",()=>{if(busy)return;session=null;$("messages").replaceChildren();$("welcome").classList.remove("hidden");$("error").classList.add("hidden");$("exports").classList.add("hidden");$("question").value="";$("question").focus();});
request("/api/config").catch(error=>showError("No se pudo conectar con la aplicación. "+error.message));

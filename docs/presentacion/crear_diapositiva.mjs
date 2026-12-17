import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
const root=process.cwd();
const runtime=(await fs.readFile(path.join(process.env.USERPROFILE,'.cache/codex-runtimes/codex-primary-runtime/selected-framework'),'utf8')).trim();
const modules=path.join(runtime,'dependencies/node/node_modules');
process.env.RUNTIME_NODE_MODULES=modules;process.env.RUNTIME_NODE=path.join(runtime,'dependencies/node/bin/node.exe');
process.env.RUNTIME_BIN_DIR=path.join(runtime,'dependencies/bin');process.env.RUNTIME_PYTHON=path.join(runtime,'dependencies/python/python.exe');
const req=createRequire(path.join(modules,'__runtime__.cjs'));
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(req.resolve('@oai/artifact-tool')).href);
const skill=path.join(process.env.USERPROFILE,'.codex/plugins/cache/openai-primary-runtime/presentations/26.1215.10338/skills/presentations');
const {resolvePresentationFont,makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const font=resolvePresentationFont(),build=path.join(root,'tmp/presentacion_propia'),out=path.join(root,'docs/presentacion');
const stem=process.argv[2]||'arquitectura_rag_propia';if(!/^[a-z0-9_]+$/.test(stem))throw Error('Nombre inválido');
await fs.mkdir(build,{recursive:true});await fs.mkdir(out,{recursive:true});
const p=Presentation.create({slideSize:{width:1280,height:720}}),s=p.slides.add();s.background.fill='#FFFFFF';
const c={ink:'#172F43',muted:'#506577',line:'#A5B6C2',teal:'#1B5262',pale:'#F0EAE0',purple:'#B16B45',lavender:'#F6EBDC',coral:'#CE8557',gold:'#E9B850',navy:'#193E4D',ice:'#F7F3ED'};
const invisible={style:'solid',fill:'none',width:0};let serial=0;const name=v=>`${v} ${++serial}`;
function box(label,x,y,w,h,fill='#FFFFFF',stroke='#D1DEE5',radius=10){return s.shapes.add({name:name(label),geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,borderRadius:radius,line:{style:'solid',fill:stroke,width:1.2}})}
function txt(label,value,x,y,w,h,size=17,color=c.ink,bold=false,align='left'){
 const t=s.shapes.add({name:name(label),geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:invisible});
 t.text=value;t.text.style={fontFamily:font,fontSize:`${size}pt`,color,bold,alignment:align,verticalAlignment:'middle',insets:0,autoFit:'none'};return t;
}
function line(label,x1,y1,x2,y2,color=c.line,width=2,dashed=false){return s.shapes.add({name:name(label),geometry:'line',position:{left:Math.min(x1,x2),top:Math.min(y1,y2),width:Math.abs(x2-x1),height:Math.abs(y2-y1),verticalFlip:(x2-x1)*(y2-y1)<0},fill:'none',line:{style:dashed?'dashed':'solid',fill:color,width}})}
function dot(label,x,y,w,h,fill,stroke='none',width=1.5){return s.shapes.add({name:name(label),geometry:'ellipse',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:stroke,width}})}
function poly(label,points,fill,stroke='none',width=1){
 const xs=points.map(v=>v[0]),ys=points.map(v=>v[1]),x=Math.min(...xs),y=Math.min(...ys),w=Math.max(...xs)-x,h=Math.max(...ys)-y;
 return s.shapes.add({name:name(label),geometry:'custom',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:stroke,width},customPaths:[{width:w,height:h,commands:[{moveTo:{x:points[0][0]-x,y:points[0][1]-y}},...points.slice(1).map(v=>({lineTo:{x:v[0]-x,y:v[1]-y}})),{close:{}}]}]});
}
function arrow(a,b,fromSide='right',toSide='left',kind='straight',color=c.line){return s.shapes.connect(a,b,{kind,fromSide,toSide,line:{style:'solid',fill:color,width:1.8},tail:{type:'triangle',width:'sm',length:'sm'}})}
function freeArrow(x1,y1,x2,y2,color=c.line){return s.shapes.add({name:name('Flecha'),geometry:'connector',kind:'straight',position:{left:Math.min(x1,x2),top:Math.min(y1,y2),width:Math.abs(x2-x1),height:Math.abs(y2-y1),verticalFlip:(x2-x1)*(y2-y1)<0},line:{style:'solid',fill:color,width:1.5},tail:{type:'triangle',width:'sm',length:'sm'}})}
function docs(x,y){box('Hoja posterior',x+18,y,40,47,'#E7F1F4',c.teal,3);box('Hoja intermedia',x+9,y+6,40,47,'#D6EAE3',c.teal,3);box('Hoja frontal',x,y+12,40,47,'#FFFFFF',c.teal,3);for(let i=0;i<4;i++)line('Renglón',x+8,y+24+i*7,x+31,y+24+i*7,i? '#82ADA3':c.coral,2)}
function db(x,y,color=c.teal){box('Cilindro cuerpo',x,y+8,54,34,'#D9ECE7',color,0);dot('Base cilindro',x,y+32,54,18,'#D9ECE7',color);dot('Anillo cilindro',x,y+17,54,18,'none',color);dot('Tapa cilindro',x,y,54,18,'#FFFFFF',color)}
function cube(x,y,size=17,tone=c.teal){
 const pale=tone===c.purple?'#E2DAEF':'#CAE9DF',dark=tone===c.purple?'#69518F':'#147365';
 poly('Cubo superior',[[x,y],[x+size,y-8],[x+2*size,y],[x+size,y+8]],pale);
 poly('Cubo izquierdo',[[x,y],[x+size,y+8],[x+size,y+28],[x,y+20]],tone);
 poly('Cubo derecho',[[x+size,y+8],[x+2*size,y],[x+2*size,y+20],[x+size,y+28]],dark);
}
function vector(x,y,tone=c.teal){for(let i=0;i<4;i++)for(let j=0;j<(i===1?3:i===3?2:1);j++)cube(x+i*26,y-j*13+i*3,11,tone)}
function chunks(x,y){for(let r=0;r<2;r++){box('Fragmento',x,y+r*27,128,20,'#EDF4F6','#B1C6CF',3);box('Solape',x+(r?0:111),y+r*27,17,20,'#F1B794','none',2);for(let i=0;i<5;i++)line('Tokens',x+24+i*16,y+7+r*27,x+32+i*16,y+7+r*27,'#91B1BF',2)}line('Repetición',x+138,y+10,x+138,y+37,c.coral,1.5);line('Repetición',x+128,y+10,x+138,y+10,c.coral,1.5);freeArrow(x+138,y+37,x+130,y+37,c.coral)}
function chat(x,y){box('Bocadillo fondo',x+24,y+4,48,31,'#DCECE8','#91B9AF',8);box('Bocadillo principal',x,y+16,56,32,'#FFFFFF',c.teal,8);poly('Cola bocadillo',[[x+12,y+46],[x+12,y+56],[x+24,y+46]],'#FFFFFF',c.teal);for(let i=0;i<3;i++)dot('Punto chat',x+13+i*13,y+29,5,5,c.teal)}
function magnifier(x,y){for(let i=0;i<5;i++)for(let j=0;j<3;j++)dot('Punto índice',x+i*16,y+j*14,4,4,'#B6D1DA');dot('Lupa',x+17,y-5,35,35,'#FFFFFF',c.teal,3);line('Mango lupa',x+46,y+24,x+65,y+44,c.teal,5)}
function merge(x,y){for(let r=0;r<3;r++){box('Lista izquierda',x,y+r*13,23,8,['#CFDFD9','#EBBAA6','#DBD2EC'][r],'none',2);box('Lista derecha',x+40,y+r*13,23,8,['#EBBAA6','#DBD2EC','#CFDFD9'][r],'none',2)}line('Entrada fusión',x+12,y+40,x+32,y+51,c.line,1.5);line('Entrada fusión',x+51,y+40,x+32,y+51,c.line,1.5);box('Paquete fusionado',x+19,y+50,27,9,c.teal,'none',2)}
function robot(x,y){line('Antena',x+24,y,x+24,y+8,c.purple,2);dot('Antena punta',x+21,y-5,6,6,c.purple);box('Modelo',x,y+9,48,34,'#E3DCEE',c.purple,8);dot('Ojo',x+11,y+20,7,7,c.purple);dot('Ojo',x+31,y+20,7,7,c.purple);line('Sonrisa',x+15,y+35,x+34,y+35,c.purple,2);line('Oreja',x-4,y+20,x-4,y+32,c.purple,3);line('Oreja',x+52,y+20,x+52,y+32,c.purple,3)}
function shield(x,y){poly('Escudo',[[x,y],[x+24,y-6],[x+48,y],[x+45,y+28],[x+24,y+46],[x+3,y+28]],'#D8EDE5',c.teal,1.7);line('Revisión',x+12,y+18,x+21,y+27,c.teal,3);line('Revisión',x+21,y+27,x+36,y+9,c.teal,3)}
function step(x,label,detail,icon){const b=box('Etapa '+label,x,377,182,138,c.ice);icon(x+57,389);txt('Panel heading '+label,label,x+9,449,164,29,18,c.ink,true,'center');txt('Detalle '+label,detail,x+9,479,164,32,12.5,c.muted,false,'center');return b}


s.background.fill='#FCFAF6';
txt('Title','Del JSON a una respuesta con fuentes',40,24,1120,53,31.5,c.ink,true);
txt('Subtitle','La memoria económica',42,82,800,27,17,c.muted);
txt('Autor','Antonio Aguilera',1020,86,220,24,12,c.muted,false,'right');
txt('Panel heading Corpus','EL CORPUS',40,123,282,24,12,c.muted,true);
txt('Panel heading Recuperación','RECUPERACIÓN HÍBRIDA',375,123,550,24,12,c.muted,true);
txt('Panel heading Generación','GENERACIÓN',1000,123,240,24,12,c.muted,true);

const corpus=box('Biblioteca consolidada',40,158,282,190,'#FFFFFF','#DED7CC',5);
box('Lomo del archivo',40,158,7,190,c.coral,'none',1);docs(61,188);
txt('Panel heading JSON','JSON maestro',131,178,180,30,19,c.ink,true);
txt('Volumen del JSON','5,8 GB',131,212,180,47,29,c.ink,true);
txt('Contenido del JSON','103 fuentes',131,266,180,25,15,c.muted);
txt('Tipos de fuente','PDF, TXT, CSV y Excel',61,306,245,24,13,c.muted);

const numerica=box('Colección de series',40,374,282,108,'#EAF1F0','#D2DEDC',5);db(61,402);
txt('Panel heading Series','Series',131,385,179,26,17,c.ink,true);
txt('Observaciones numéricas','12,6 M',131,414,179,39,25,c.ink,true);
txt('Unidad del recuento','observaciones en SQLite',131,452,179,23,11.5,c.muted);

const indice=box('Preparación documental',375,158,550,160,'#FFFFFF','#DED7CC',5);
txt('Panel heading Índice','Índices de textos y fichas',395,169,510,29,18,c.ink,true);
txt('Frecuencia del troceado','Al incorporar o actualizar fuentes',395,200,510,24,13,c.muted);
chunks(395,243);
txt('Cortes y solape','600 tokens máx.\nHasta 80 de solape',570,232,330,47,15,c.ink);
txt('Modelo del índice','text-embedding-3-large',570,283,330,23,12.5,c.muted);
arrow(corpus,indice,'right','left','elbow',c.coral);

const sem=box('Búsqueda semántica',398,357,430,126,'#EAF1F0','#D2DEDC',5);
// Vector dibujado como una matriz de componentes, con corchetes editables.
for(const side of [0,1]){const x=416+side*64;line('Corchete vector',x,377,x,437,c.teal,2);line('Corchete vector',x,377,x+(side?-7:7),377,c.teal,2);line('Corchete vector',x,437,x+(side?-7:7),437,c.teal,2)}
for(let i=0;i<4;i++)for(let j=0;j<4;j++)dot('Componente del vector',428+i*12,385+j*12,5,5,(i+j)%3===0?c.coral:'#7EA5A5');
txt('Panel heading Semántica','Por significado',512,366,302,31,19,c.ink,true);
txt('Distancia y dimensiones','Coseno, 3.072 dimensiones',512,401,302,24,13,c.muted);
txt('Vectores del índice','12.116 vectores multilingües',512,431,302,22,12.5,c.muted);
txt('Modelo compartido','Pregunta y textos: mismo modelo',512,457,302,22,12,c.muted);
arrow(indice,sem,'bottom','top','elbow',c.line);

const lex=box('Búsqueda léxica',398,513,430,94,'#F9EEDF','#E6D6C1',5);
txt('Términos ilustrativos','PIB\n1973',416,527,77,64,18,c.purple,true,'center');
txt('Panel heading Léxica','Por palabras',512,523,302,31,19,c.ink,true);
txt('Método léxico','BM25 + glosario bilingüe',512,561,302,27,13,c.muted);

const pregunta=box('Pregunta del usuario',40,548,282,110,'#FFFFFF',c.coral,14);
txt('Panel heading Pregunta','Tu pregunta',61,557,235,29,18,c.ink,true);
txt('Ejemplo de pregunta','¿Por qué hubo\nestanflación?',61,593,235,53,16,c.muted);
line('Entrada consulta',322,603,353,603,c.coral,2);line('Consulta bifurcada',353,409,353,603,c.coral,2);
freeArrow(353,409,398,409,c.coral);freeArrow(353,560,398,560,c.coral);
txt('Idioma de consulta','Español o inglés',40,515,282,24,12.5,c.muted);

const fusion=box('Reunión de evidencias',858,423,120,112,'#EBD3B7','#CFA879',8);
for(let i=2;i>=0;i--)box('Hoja del paquete',887+i*5,436-i*4,47,24,['#FFFFFF','#E7D7C2','#F3E6D6'][i],'#B38B5E',2);
txt('Panel heading RRF','RRF',865,465,106,29,19,c.ink,true,'center');
txt('Constante RRF','k = 60',865,500,106,23,12.5,c.ink,false,'center');
arrow(sem,fusion,'right','left','elbow',c.line);arrow(lex,fusion,'right','left','elbow',c.line);
txt('Límite de contexto','12 o 16\npasajes máx.',851,550,133,47,12,c.muted,false,'center');
txt('Límite de candidatos','Hasta 100 candidatos por cada vía',398,621,430,24,12.5,c.muted);
txt('Regla de fusión','RRF suma 1 / (60 + puesto) por cada lista',398,652,570,24,13,c.muted);

box('Columna de respuesta',1000,158,240,500,c.navy,c.navy,16);
txt('Panel heading Respuesta','Redacción',1018,174,205,29,20,'#FFFFFF',true);
txt('Paquete de evidencias','Pasajes + cifras de las series',1018,212,205,25,11.5,'#D8E5E9');
// La vía numérica aporta datos al mismo paquete sin buscar cifras por similitud.
db(1020,256,c.coral);txt('Motor numérico','SQL + Decimal',1087,254,137,28,12.5,'#FFFFFF',true);
txt('Ámbito de los datos','País, periodo y unidad',1018,308,205,24,12,'#D8E5E9');
const modelo=box('LLM único',1018,352,204,132,c.navy,c.navy,2);robot(1096,361);
txt('Panel heading Modelo','gpt-6.2-sol',1020,412,200,26,16.5,'#FFFFFF',true,'center');
txt('Funciones del modelo','Interpreta y selecciona\nRedacta con evidencias',1020,444,200,40,12.5,'#D8E5E9',false,'center');
arrow(fusion,modelo,'right','left','elbow',c.coral);
const salida=box('Respuesta y controles',1019,511,202,124,'#FFFFFF','#FFFFFF',4);
txt('Panel heading Citas','Citas y cifras',1033,522,174,27,16,c.ink,true);
txt('Responsable del control','Validación por código',1033,557,174,25,12,c.muted);
txt('Citas ilustrativas','[E01]   [E02]',1033,597,174,25,15,c.purple,true);
arrow(modelo,salida,'bottom','top','straight','#D6E4E8');
txt('Honestidad','Si falta respaldo, explica el límite o pide aclaración',40,693,1200,23,13,c.muted);

const cues=[
 '0:00–0:15. El diagrama parte de mi propio corpus. El JSON maestro ocupa unos 5,8 GB y conserva contenido, procedencia y unidades de 103 fuentes. Las series reúnen unos 12,6 millones de observaciones.',
 '0:15–0:35. El índice documental se prepara al incorporar o actualizar las fuentes. El corte respeta párrafos y frases, con un máximo de 600 tokens y hasta 80 de solape. El naranja representa texto repetido. No corto otra vez todo el corpus en cada pregunta ni aplico un avance fijo de 520 tokens.',
 '0:35–0:55. Los textos y las fichas usan text-embedding-3-large. Tengo 12.116 vectores de 3.072 dimensiones. Una pregunta utiliza el mismo modelo para poder comparar sus componentes. La representación multilingüe permite relacionar consultas en español con textos en inglés.',
 '0:55–1:20. La pregunta alimenta dos búsquedas. El coseno recupera significado y BM25 conserva nombres y términos exactos. RRF combina sus posiciones sumando 1 dividido entre 60 más el puesto. Considera hasta 100 candidatos por vía antes de seleccionar el contexto.',
 '1:20–1:40. Para cifras, la ruta es SQLite y cálculos Decimal, conservando país, periodo y unidad. El modelo no busca una cifra aproximada por semejanza. Recibe un paquete limitado de pasajes y datos, no el JSON completo.',
 '1:40–2:00. El mismo gpt-6.2-sol interpreta la petición, selecciona pasajes y redacta. El código comprueba citas y cifras. Si faltan pruebas, el sistema explica qué queda sin respaldar o pide aclaración. Esto no sustituye la revisión crítica de las explicaciones causales.',
 'El esquema agrupa funciones: hay recuperación inicial antes de interpretar y una ampliación acotada posterior. El límite es 12 pasajes y 5.000 tokens para hasta tres objetivos, o 16 pasajes y 9.000 tokens para consultas más amplias. No hay un umbral universal de coseno. El ejemplo de pregunta y los identificadores E01/E02 son ilustrativos, no una respuesta real. La vía numérica y el bloque de preparación se representan con sus almacenes sin detallar todas sus conexiones para no cruzar líneas.'
];
const sources=[
 'Datos propios: data/resumen_mejoras_generales_040.json, versión del 17/12/2026. JSON de 5.794.964.745 bytes (5,8 GB decimales), 103 fuentes y 12.562.840 observaciones (12,6 millones). No se cuentan todas como observaciones homogéneas ni como millones de textos vectorizados.',
 'Índice: data/indexes/control_indice_semantico.json. 12.116 vectores de 3.072 componentes. Modelo text-embedding-3-large. Datos de preparación y motor verificados el 17/12/2026.',
 'Troceado: scripts/fragmentacion.py, scripts/construir_fragmentos.py y docs/06_fragmentacion_documental.md. Tokenizador cl100k_base, máximo 600 tokens y hasta 80 de solape. Los parámetros no se han demostrado óptimos.',
 'Recuperación: scripts/busqueda_semantica.py y scripts/busqueda_local.py. Coseno normalizado y BM25, RRF k=60, ventana=100. Las fichas acercan series al buscador, las cifras originales se consultan mediante SQLite.',
 'Orquestación: scripts/rag_economico.py, scripts/llm_rag.py, scripts/consulta_series.py, scripts/calculos_usuario.py y prompts/responder.txt. Un solo LLM para interpretación, selección y redacción. No hay navegación web durante las respuestas.',
 'Diseño original para este proyecto: archivo documental, matriz de componentes, términos exactos y paquete de evidencias. La fotografía aportada orienta el nivel de información, sin reproducir su composición, gráfico de puntos o tres listas de RRF.'
];
s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});
const candidate=path.join(build,stem+'_candidato.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);const finalPath=path.join(out,stem+'.pptx');
await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath,pythonExecutable:process.env.RUNTIME_PYTHON,integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),requestedSlideCount:1,explicitTotalSlideCount:1,requiredNativeTableOwnerSlides:[],requiredNativeChartOwnerSlides:[],layoutArgs:['--expected-slide-size-emu','12192000,6858000','--cover-role','none'],coverOmissionRequestQuote:'la presentacion que tiene que ser de una sola diapositiva',fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:path.join(build,stem+'_validacion.json')});
const reopened=await PresentationFile.importPptx(await FileBlob.load(finalPath));const png=await reopened.export({slide:reopened.slides.getItem(0),format:'png',scale:1.5});
await fs.writeFile(path.join(out,stem+'.png'),new Uint8Array(await png.arrayBuffer()));await fs.writeFile(path.join(build,stem+'_layout.json'),await(await reopened.slides.getItem(0).export({format:'layout'})).text());await fs.writeFile(path.join(build,stem+'_notas.json'),JSON.stringify({cues,sources,font},null,2));
console.log(JSON.stringify({finalPath,slideCount:reopened.slides.items.length,font}));

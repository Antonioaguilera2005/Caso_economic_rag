import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';

const root=process.cwd();
const runtime=(await fs.readFile(path.join(process.env.USERPROFILE,'.cache/codex-runtimes/codex-primary-runtime/selected-framework'),'utf8')).trim();
const modules=path.join(runtime,'dependencies/node/node_modules');
process.env.RUNTIME_NODE_MODULES=modules;
process.env.RUNTIME_NODE=path.join(runtime,'dependencies/node/bin/node.exe');
process.env.RUNTIME_BIN_DIR=path.join(runtime,'dependencies/bin');
process.env.RUNTIME_PYTHON=path.join(runtime,'dependencies/python/python.exe');
const req=createRequire(path.join(modules,'__runtime__.cjs'));
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(req.resolve('@oai/artifact-tool')).href);
const skill=path.join(process.env.USERPROFILE,'.codex/plugins/cache/openai-primary-runtime/presentations/26.1215.10338/skills/presentations');
const {resolvePresentationFont,makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const font=resolvePresentationFont();
const build=path.join(root,'tmp/presentacion_arquitectura');
const out=path.join(root,'docs/presentacion');
const stem=process.argv[2]||'arquitectura_rag';
if(!/^[a-z0-9_]+$/.test(stem))throw Error('Nombre de salida inválido');
await fs.mkdir(build,{recursive:true});await fs.mkdir(out,{recursive:true});
const presentation=Presentation.create({slideSize:{width:1280,height:720}});
const slide=presentation.slides.add();slide.background.fill='#FFFFFF';
const c={ink:'#182C3A',muted:'#526577',line:'#AEBCC5',green:'#116C5C',light:'#EDF6F3',purple:'#65508E',lavender:'#F2EEF8'};
const invisible={style:'solid',fill:'none',width:0};
function box(name,x,y,w,h,fill='#FFFFFF',stroke='#CBD6DC',r=12){return slide.shapes.add({name,geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,borderRadius:r,line:{style:'solid',fill:stroke,width:1.5}})}
function text(name,value,x,y,w,h,size=18,color=c.ink,bold=false,align='left'){
 const s=slide.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:invisible});
 s.text=value;s.text.style={fontFamily:font,fontSize:`${size}pt`,color,bold,alignment:align,verticalAlignment:'middle',insets:0,autoFit:'none'};return s;
}
function line(name,x1,y1,x2,y2,color=c.line,width=2){return slide.shapes.add({name,geometry:'line',position:{left:Math.min(x1,x2),top:Math.min(y1,y2),width:Math.abs(x2-x1),height:Math.abs(y2-y1),verticalFlip:y2<y1},fill:'none',line:{style:'solid',fill:color,width}})}
function arrow(a,b,fromSide='right',toSide='left',kind='straight',color=c.line){return slide.shapes.connect(a,b,{kind,fromSide,toSide,line:{style:'solid',fill:color,width:2},tail:{type:'triangle',width:'sm',length:'sm'}})}
function docIcon(x,y,color=c.green){box('Icono hoja trasera',x+8,y,30,38,'none',color,2);box('Icono hoja',x,y+7,30,38,'#FFFFFF',color,2);for(let i=0;i<3;i++)line('Renglón documento',x+7,y+18+i*8,x+23,y+18+i*8,color,2)}
function dbIcon(x,y,color=c.green){
 box('Icono base cuerpo',x,y+7,42,30,'none',color,0);
 for(const dy of[0,14,28])slide.shapes.add({name:'Icono base anillo',geometry:'ellipse',position:{left:x,top:y+dy,width:42,height:14},fill:dy===0?'#FFFFFF':'none',line:{style:'solid',fill:color,width:2}});
}
function vectors(x,y){for(let i=0;i<3;i++)for(let j=0;j<3;j++)slide.shapes.add({name:'Icono vector',geometry:'ellipse',position:{left:x+i*13,top:y+j*13,width:5,height:5},fill:c.green,line:invisible});}
function step(x,label,sub,role='code',icon=''){
 const fill=role==='llm'?c.lavender:role==='answer'?c.ink:'#F6F8F9',color=role==='answer'?'#FFFFFF':c.ink;
 const b=box('Etapa '+label,x,452,144,122,fill,role==='llm'?'#CABDDE':role==='answer'?c.ink:'#D7E0E5');
 text('Rol '+label,role==='llm'?'LLM':role==='answer'?'SALIDA':role==='user'?'ENTRADA':'CÓDIGO',x+12,463,120,18,10.5,role==='answer'?'#C6DAE4':role==='llm'?c.purple:c.muted,true);
 text('Panel heading '+label,label,x+12,494,120,28,18,color,true);
 text('Detalle '+label,sub,x+12,529,120,35,12.5,role==='answer'?'#D7E7EF':c.muted);
 return b;
}

text('Title','La memoria económica',48,34,950,58,36,c.ink,true);
text('Subtitle','Arquitectura RAG para historia económica',50,97,950,33,18,c.muted);
text('Nombre del proyecto','Antonio Aguilera',1010,44,220,28,13,c.muted,false,'right');
text('Panel heading Preparación','1  PREPARACIÓN DE LOS DATOS',50,153,700,25,13,c.green,true);

const sources=box('Fuentes',48,202,186,147,'#FFFFFF');docIcon(65,218);
text('Panel heading Fuentes','Fuentes',65,274,150,29,20,c.ink,true);
text('Formatos','PDF y TXT\nCSV y Excel',65,306,154,36,12.5,c.muted);
const json=box('JSON',284,202,186,147,'#FFFFFF');text('Icono JSON','{ }',303,211,85,50,28,c.green,true);
text('Panel heading JSON','JSON',301,274,157,29,20,c.ink,true);
text('Procedencia','Origen y unidades',301,311,155,22,12,c.muted);
arrow(sources,json);
const indices=box('Almacenes locales',524,188,708,174,c.light,'#BFD5CD');
arrow(json,indices);
vectors(546,207);dbIcon(936,206);
text('Panel heading Índice','Índice documental',544,257,340,31,20,c.ink,true);
text('Método del índice','BM25 + embeddings',544,293,350,28,17,c.green);
text('Tokenización','600 tokens, solape 80, 3.072 dimensiones',544,330,358,20,11.5,c.muted);
line('Separación de almacenes',914,211,914,341,'#C8DBD4',1);
text('Panel heading Datos','Base numérica',936,257,270,31,20,c.ink,true);
text('Método numérico','SQLite + cálculos',936,293,270,28,17,c.green);
text('Garantía de definición','País, periodo y unidad',936,330,270,20,11.5,c.muted);

text('Panel heading Consulta','2  EN CADA PREGUNTA',50,399,450,24,13,c.green,true);
text('Modelo único','Un único LLM: gpt-6.2-sol',782,400,450,24,13,c.purple,false,'right');
const nodes=[
 step(48,'Pregunta','Con historial','user'),
 step(221,'Interpreta','Intención y alcance','llm'),
 step(394,'Recupera','Híbrida + SQL'),
 step(567,'Evidencia','Pasajes y datos'),
 step(740,'Redacta','Con las evidencias','llm'),
 step(913,'Valida','Citas y cifras'),
 step(1086,'Responde','Con fuentes','answer')
];
for(let i=0;i<nodes.length-1;i++)arrow(nodes[i],nodes[i+1]);
// Los dos almacenes alimentan la recuperación; recorrido ortogonal en el hueco entre filas.
arrow(indices,nodes[2],'bottom','top','elbow',c.green);
text('Estados de salida','Respuesta sustentada, parcial o evidencia insuficiente',48,623,1184,37,22,c.ink,true,'center');
text('Control de honestidad','Si falta respaldo, lo declara desde el principio',48,668,1184,24,15,c.muted,false,'center');

const cues=[
 '0:00–0:15. Este proyecto responde preguntas sobre historia económica a partir de documentos y series que he incorporado previamente. La idea del RAG es buscar evidencia antes de redactar.',
 '0:15–0:35. La fila superior se prepara una vez. Extraigo los formatos originales y los consolido en un JSON que conserva la procedencia. Así puedo volver de una respuesta al documento o registro original.',
 '0:35–0:55. A partir de ahí hay dos vías. Para textos y fichas genero fragmentos de hasta 600 tokens con 80 de solapamiento y embeddings de 3.072 dimensiones. Las observaciones numéricas se consultan en SQLite, conservando país, periodo y unidad.',
 '0:55–1:20. En cada pregunta, el mismo LLM interpreta qué se pide. El código combina búsqueda por palabras con similitud semántica y, si hacen falta cifras, ejecuta consultas y cálculos reproducibles. Existe una primera recuperación antes de la interpretación y una ampliación documental acotada. El diagrama resume ese recorrido.',
 '1:20–1:40. El modelo recibe un paquete acotado de evidencias y redacta con referencias. Uso un único modelo de lenguaje por API para interpretar, seleccionar pasajes y redactar. El modelo de embeddings representa los textos para la búsqueda.',
 '1:40–2:00. El código comprueba citas y cifras antes de mostrar la respuesta. Puede contestar, declarar qué parte queda sin respaldo, abstenerse o pedir aclaración. Estas comprobaciones no prueban por sí solas que toda explicación causal sea correcta. Por eso también reviso las respuestas y evalúo las carencias.'
];
const sourcesNotes=[
 'Arquitectura implementada: README.md, scripts/rag_economico.py, scripts/llm_rag.py y scripts/consulta_series.py, revisión 17 de diciembre de 2026.',
 'Índice y parámetros: data/resumen_recarga_final.json, docs/06_fragmentacion_documental.md y docs/26_recarga_y_validacion_final.md. 3.072 dimensiones corresponden a text-embedding-3-large, no al LLM.',
 'Los formatos y el JSON conservan originales y procedencia. Los millones de valores no se envían completos al LLM. La aplicación no navega por internet al responder.',
 'Referencias visuales: fotografías aportadas por el usuario de los diagramas de sus compañeros. Se conserva la separación entre preparación y consulta, con un diseño nuevo y menos texto.'
];
slide.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources:sourcesNotes});
const candidate=path.join(build,stem+'_candidato.pptx');
await(await PresentationFile.exportPptx(presentation)).save(candidate);
const finalPath=path.join(out,stem+'.pptx');
await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath,pythonExecutable:process.env.RUNTIME_PYTHON,
 integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),
 layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),
 requestedSlideCount:1,explicitTotalSlideCount:1,requiredNativeTableOwnerSlides:[],requiredNativeChartOwnerSlides:[],
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--cover-role','none'],
 coverOmissionRequestQuote:'la presentacion que tiene que ser de una sola diapositiva',
 fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:path.join(build,stem+'_validacion.json')});
const reopened=await PresentationFile.importPptx(await FileBlob.load(finalPath));
const png=await reopened.export({slide:reopened.slides.getItem(0),format:'png',scale:1.5});
await fs.writeFile(path.join(out,stem+'.png'),new Uint8Array(await png.arrayBuffer()));
await fs.writeFile(path.join(build,'layout.json'),await(await reopened.slides.getItem(0).export({format:'layout'})).text());
await fs.writeFile(path.join(build,'notas.json'),JSON.stringify({cues,sources:sourcesNotes,font},null,2));
console.log(JSON.stringify({finalPath,slideCount:reopened.slides.items.length,font}));

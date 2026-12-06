'use strict';
const $=id=>document.getElementById(id);
let me=null,seq=0;
function node(tag,text,cls){const x=document.createElement(tag);x.textContent=text;if(cls)x.className=cls;return x;}
async function request(path,method='GET',body){const options={method,credentials:'same-origin',cache:'no-store'};if(body){options.headers={'Content-Type':'application/json'};options.body=JSON.stringify(body)}const r=await fetch(path,options);if(!r.ok)throw Error(String(r.status));return r.json();}
function signedOut(){seq++;me=null;$('dashboard').hidden=true;$('login').hidden=false;$('content').replaceChildren();$('nav').replaceChildren();$('identity').textContent='';$('code').value='';}
async function show(section){const id=++seq;const paths={modules:'/api/modules',review:'/api/review',activity:'/api/admin/activity',manage:'/api/admin/overview',finance:'/api/finance/presets'};const content=$('content');content.replaceChildren(node('p','Cargando…'));for(const button of $('nav').children)button.setAttribute('aria-current',String(button.dataset.section===section));try{const d=await request(paths[section]);if(id!==seq||!me)return;if(d.fictional!==true)throw Error('invalid');content.replaceChildren();if(section==='modules'){const grid=node('div','','grid');for(const m of d.modules){if(m.operations_enabled!==false)throw Error('invalid');const card=node('article','','card');card.append(node('h3',m.name),node('p',m.description),node('small','Operaciones deshabilitadas'));grid.append(card)}content.append(grid)}else if(section==='review'){const card=node('article','','card');card.append(node('h2','Revisión de demostración'));for(const x of d.review)card.append(node('p',x));content.append(card)}else if(section==='finance'){renderFinance(d,content,id)}else if(section==='manage'){renderManage(d,content,id)}else{const card=node('article','','card');card.append(node('h2','Actividad de la beta'));for(const x of d.events)card.append(node('p',new Date(x.created*1000).toLocaleString('es-ES')+' · '+x.alias+' · '+x.action,'event'));content.append(card)}}catch(e){if(id!==seq)return;if(e.message==='401'){signedOut();return}content.replaceChildren(node('p','Sección no disponible.'))}}
async function enter(){const d=await request('/api/me');if(d.fictional!==true||d.financial_operations_enabled!==false)throw Error('invalid');me=d;$('login').hidden=true;$('dashboard').hidden=false;$('identity').textContent=d.alias+' · '+d.role;$('nav').replaceChildren();const sections=[['modules','Departamentos','view_demo'],['review','Revisión','review_demo'],['activity','Administración','inspect_activity'],['manage','Control de acceso','manage_demo'],['finance','Simulador económico','simulate_finance']];for(const [id,title,permission] of sections){if(!d.permissions.includes(permission))continue;const b=node('button',title);b.dataset.section=id;b.addEventListener('click',()=>show(id));$('nav').append(b)}await show('modules')}
$('form').addEventListener('submit',async e=>{e.preventDefault();const button=$('form').querySelector('button');button.disabled=true;$('error').textContent='';try{await request('/api/login','POST',{code:$('code').value});$('code').value='';await enter()}catch(e){$('error').textContent='Invitación no válida, expirada o temporalmente bloqueada.'}finally{button.disabled=false}});
$('logout').addEventListener('click',async()=>{try{await request('/api/logout','POST');signedOut()}catch(e){$('content').replaceChildren(node('p','No se pudo cerrar la sesión. Inténtalo de nuevo.'))}});
enter().catch(()=>signedOut());

function renderManage(d,content,id){
  if(d.financial_operations_enabled!==false||!Array.isArray(d.members)||!Array.isArray(d.modules))throw Error('invalid');
  const invite=node('article','','card'),members=node('article','','card'),modules=node('article','','card');
  const feedback=node('p','');feedback.setAttribute('role','status');
  const role=document.createElement('select');role.setAttribute('aria-label','Rol de invitación');
  for(const [value,title] of [['viewer','Usuario'],['operator','Operador']]){const opt=node('option',title);opt.value=value;role.append(opt)}
  const create=node('button','Generar invitación');create.type='button';
  let pending=false;
  async function action(path,body,after){if(pending)return;pending=true;feedback.textContent='Procesando…';try{const result=await request(path,'POST',body);if(seq!==id||!me)return;after(result)}catch(e){if(seq===id){if(e.message==='401'){signedOut();return}feedback.textContent='Acción rechazada. Comprueba los permisos.'}}finally{pending=false}}
  create.addEventListener('click',()=>action('/api/admin/invitations',{role:role.value},result=>{
    invite.querySelectorAll('.invite-result').forEach(x=>x.remove());
    const code=node('p',result.code,'invite-result');code.setAttribute('role','status');
    invite.append(node('p','Código de un solo uso · 15 minutos. No lo compartas fuera de este laboratorio.','invite-result'),code);
    feedback.textContent='Invitación creada: '+result.alias+'. Cambia de sección para actualizar la lista.';
  }));
  invite.append(node('h2','Invitaciones de prueba'),node('p','Solo roles de usuario y operador. No permite crear administradores.'),role,create,feedback);
  members.append(node('h2','Accesos de prueba'));
  if(!d.members.length)members.append(node('p','No hay accesos de prueba.'));
  for(const m of d.members){const line=node('div','','event admin-row');line.append(node('span',m.alias+' · '+(m.active?'Sesión activa':m.pending?'Invitación pendiente':'Inactivo')));if(m.active||m.pending){const b=node('button','Revocar','secondary');b.addEventListener('click',()=>{if(confirm('¿Revocar este acceso de prueba?'))action('/api/admin/revoke',{alias:m.alias},()=>show('manage'))});line.append(b)}members.append(line)}
  modules.append(node('h2','Visibilidad de departamentos'),node('p','Solo modifica el catálogo informativo. Las operaciones reales permanecen bloqueadas.'));
  for(const m of d.modules){if(m.operations_enabled!==false)throw Error('invalid');const line=node('div','','event admin-row');line.append(node('span',m.name+' · '+(m.visible?'Visible':'Oculto')));const b=node('button',m.visible?'Ocultar':'Mostrar','secondary');b.addEventListener('click',()=>action('/api/admin/visibility',{name:m.name,visible:!m.visible},()=>show('manage')));line.append(b);modules.append(line)}
  content.append(invite,members,modules);
}

function renderFinance(d,content,id){
  const card=node('article','','card'), output=node('div','','finance-output');
  const controls=node('div','','finance-fields'), pick=document.createElement('select');
  pick.setAttribute('aria-label','Escenario económico');
  for(const [k,v] of [['base','Base'],['optimistic','Optimista'],['adverse','Adverso']]){const opt=node('option',v);opt.value=k;pick.append(opt)}
  const defs=[['initial_cash','Capital inicial propio (€)',100,0,1000000000],['monthly_volume','Volumen inicial mensual de campañas (€)',100,0,1000000000],['growth_bps','Crecimiento mensual (%)',100,-50,50],['fee_bps','Comisión neta sobre campañas exitosas (%)',100,0,100],['refund_bps','Devoluciones (%)',100,0,100],['processor_bps','Coste de procesamiento sobre volumen (%)',100,0,100],['monthly_subscriptions','Suscripciones facturadas al mes (€)',100,0,1000000000],['subscription_default_bps','Suscripciones no cobradas (%)',100,0,100],['fixed_costs','Gastos fijos mensuales (€)',100,0,1000000000],['reserve_months','Meses de reserva objetivo',1,0,12],['months','Horizonte (meses)',1,1,36]];
  const fields={};const form=document.createElement('form');form.className='finance-form';
  for(const [key,label,scale,min,max] of defs){const l=node('label',label);const input=document.createElement('input');input.type='number';input.required=true;input.min=min;input.max=max;input.step=1/scale;input.name=key;l.append(input);fields[key]=input;controls.append(l)}
  function reset(){const preset=d.presets[pick.value];for(const [key,,scale] of defs)fields[key].value=preset[key]/scale}
  pick.addEventListener('change',()=>{reset();output.replaceChildren()});reset();
  const button=node('button','Calcular escenario');button.type='submit';form.append(controls,button);
  card.append(node('h2','Simulador económico de HumanBridge'),node('p','Supuestos ficticios y modificables. Las campañas se liquidan al mes siguiente. Los fondos pendientes del cliente están separados del capital propio. No es una previsión de inversión ni un modelo de crédito real.'),pick,form);
  content.append(card,output);
  const euro=n=>new Intl.NumberFormat('es-ES',{style:'currency',currency:'EUR'}).format(n/100);
  form.addEventListener('submit',async e=>{e.preventDefault();button.disabled=true;output.replaceChildren(node('p','Calculando…'));try{
    const body={};for(const [k,,scale] of defs)body[k]=Math.round(Number(fields[k].value)*scale);
    const result=await request('/api/finance/simulate','POST',body);
    if(seq!==id||!me)return;
    if(result.fictional!==true||result.financial_operations_enabled!==false)throw Error('invalid');
    const summary=node('article','','card'),a=result.summary;
    summary.append(node('h2','Resultado del escenario'),node('p','Capital propio final: '+euro(a.final_cash)),node('p','Necesidad máxima de financiación: '+euro(a.peak_funding_gap)),node('p','Reserva objetivo: '+euro(a.reserve_target)),node('p','Primer mes bajo reserva: '+(a.first_below_reserve===null?'Ninguno':a.first_below_reserve)),node('p','Primer mes con déficit: '+(a.first_negative_month===null?'Ninguno':a.first_negative_month)),node('p','Fondos ficticios de clientes pendientes (no utilizables): '+euro(a.final_client_pending)));
    const wrap=node('div','','finance-scroll'),table=document.createElement('table'),thead=document.createElement('thead'),header=document.createElement('tr');
    for(const text of ['Mes','Volumen','Ingresos propios','Gastos propios','Saldo propio','Fondos clientes'])header.append(node('th',text));
    thead.append(header);table.append(thead);const tbody=document.createElement('tbody');
    for(const r of result.months){const tr=document.createElement('tr');for(const text of [String(r.month),euro(r.volume),euro(r.income),euro(r.costs),euro(r.closing_cash),euro(r.client_end)])tr.append(node('td',text));tbody.append(tr)}
    table.append(tbody);wrap.append(table);summary.append(wrap,node('p','No incluye IVA, impuestos, financiación, CAPEX ni pérdidas por préstamos. Los saldos negativos son déficit teórico, no autorización para seguir operando.'));
    output.replaceChildren(summary);
  }catch(e){if(seq===id){if(e.message==='401'){signedOut();return}output.replaceChildren(node('p','No se pudo calcular. Revisa los datos.'))}}finally{button.disabled=false}});
}

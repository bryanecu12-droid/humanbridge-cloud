'use strict';
const $=id=>document.getElementById(id);
function el(tag,txt){const x=document.createElement(tag);x.textContent=txt;return x;}
const money=n=>new Intl.NumberFormat('es-ES',{style:'currency',currency:'EUR'}).format(n/100);
async function load(){try{
const r=await fetch('/api/v1/demo/snapshot');if(!r.ok)throw Error();const d=await r.json();if(d.source!=='postgresql'||d.fictional!==true||d.financial_operations_enabled!==false)throw Error();
$('status').textContent='Datos ficticios obtenidos de PostgreSQL · Acceso de solo lectura';
const labels={information:'Información',local_test:'Prueba local',restricted:'Restringido'};
for(const m of d.modules){const card=el('article','');card.className='module';card.append(el('h3',m.title),el('p',labels[m.demo_state]||'No habilitado'));$('departments').append(card)}
for(const c of d.campaigns){const card=el('article','');card.className='module';const p=document.createElement('progress');p.max=c.goal_cents;p.value=c.simulated_cents;p.setAttribute('aria-label','Progreso ficticio');card.append(el('h3',c.title),el('p',money(c.simulated_cents)+' simulados / '+money(c.goal_cents)),p,el('p','Ejemplo ficticio · Sin aportaciones'));$('campaigns').append(card)}
}catch(e){$('status').textContent='Base de datos no disponible. No se muestran datos inventados.'}}
load();

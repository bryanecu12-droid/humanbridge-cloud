'use strict';
const status=document.getElementById('status'), list=document.getElementById('partners');
const labels={legal:'Jurídico',technical:'Tecnología',social:'Impacto social',property:'Inmobiliario',security:'Seguridad',payments:'Pagos'};
function element(tag,value,cls){const node=document.createElement(tag);node.textContent=value;if(cls)node.className=cls;return node;}
async function load(){try{
const r=await fetch('/api/v1/demo/partners');if(!r.ok)throw Error();const d=await r.json();if(d.fictional!==true||d.commercial_enabled!==false||!Array.isArray(d.partners))throw Error();
list.replaceChildren();for(const p of d.partners){const card=element('article','','module');card.append(element('span',labels[p.category]||'Ejemplo','eyebrow'),element('h3',p.title),element('p',p.scope),element('p','Entidad ficticia · No disponible'));list.append(card)}
status.textContent='Datos ficticios de PostgreSQL · '+d.partners.length+' categorías';
}catch(e){status.textContent='Directorio no disponible. No se muestran colaboradores inventados fuera de la base de datos.'}}
load();

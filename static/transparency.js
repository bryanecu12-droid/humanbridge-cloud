'use strict';
const labels={registration:'Registro de usuarios',payments:'Pagos',donations:'Donaciones reales',lending:'Préstamos',investment:'Inversiones',property_transactions:'Operaciones inmobiliarias',custody:'Custodia',wallet_connections:'Conexiones de cartera',token_issuance:'Emisión de tokens',trading:'Intercambio y trading',commercial_requests:'Solicitudes comerciales',external_ai:'IA externa'};
async function load(){const status=document.getElementById('status'),list=document.getElementById('gates');
try{const r=await fetch('/api/v1/compliance/status');if(!r.ok)throw Error();const d=await r.json();if(d.mode!=='information_only'||d.legal_approval!==false||d.independent_audit_completed!==false||d.financial_operations_enabled!==false||Object.keys(d.gates).length!==Object.keys(labels).length||Object.keys(labels).some(k=>d.gates[k]!==false))throw Error();
for(const [k,v] of Object.entries(labels)){const card=document.createElement('article');card.className='module';const h=document.createElement('h3');h.textContent=v;const p=document.createElement('p');p.textContent='Deshabilitado';card.append(h,p);list.append(card)}
status.textContent='Prototipo informativo · Operaciones reales bloqueadas';}catch(e){list.replaceChildren();status.textContent='Estado no verificable. No se ofrecen operaciones.'}}
load();

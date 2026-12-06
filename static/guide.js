'use strict';
const $=id=>document.getElementById(id);
const copy={
es:['Volver al portal','Guía educativa de HumanBridge. Selecciona una pregunta.','Respuestas predefinidas. No es IA generativa. No utiliza OpenAI ni Claude y no solicita datos personales.','Preguntas','GUÍA LOCAL','¿Qué quieres conocer?','Selecciona una pregunta para consultar la explicación.','Guía no disponible.'],
en:['Back to portal','HumanBridge educational guide. Choose a question.','Prewritten answers. Not generative AI. No OpenAI or Claude calls, and no personal data requested.','Questions','LOCAL GUIDE','What would you like to learn?','Choose a question to read its explanation.','Guide unavailable.'],
pt:['Voltar ao portal','Guia educativo HumanBridge. Escolha uma pergunta.','Respostas predefinidas. Não é IA generativa. Sem chamadas OpenAI ou Claude e sem pedidos de dados pessoais.','Perguntas','GUIA LOCAL','O que quer conhecer?','Escolha uma pergunta para consultar a explicação.','Guia indisponível.']};
let revision=0;
async function load(topic){const rev=++revision,lang=$('lang').value,t=copy[lang];document.documentElement.lang=lang;
['back','intro','notice','topics-title','label'].forEach((id,i)=>{$(id).textContent=t[i]});
$('question').textContent=t[5];$('answer').textContent=t[6];$('status').textContent='';$('topics').replaceChildren();
try{const p=new URLSearchParams({lang});if(topic)p.set('topic',topic);const r=await fetch('/api/v1/guide?'+p);if(!r.ok)throw Error();const d=await r.json();if(rev!==revision)return;
if(d.engine!=='local_curated'||d.external_ai_enabled!==false||d.financial_operations_enabled!==false)throw Error();
d.topics.forEach(x=>{const b=document.createElement('button');b.type='button';b.textContent=x.question;b.setAttribute('aria-pressed',String(x.id===topic));b.addEventListener('click',()=>load(x.id));$('topics').append(b)});
if(topic){$('question').textContent=d.topics.find(x=>x.id===topic).question;$('answer').textContent=d.answer}
}catch(e){if(rev===revision)$('status').textContent=t[7]}}
$('lang').addEventListener('change',()=>load());const initial=new URLSearchParams(location.search).get('lang');if(Object.hasOwn(copy,initial))$('lang').value=initial;load();

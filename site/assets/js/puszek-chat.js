(function(){
"use strict";
if(window.__puszekChat)return;window.__puszekChat=true;
var script=document.currentScript;
var endpoint=window.PUSZEK_ENDPOINT||(script&&script.dataset&&script.dataset.endpoint)||"https://puszek.glaeron.workers.dev";
// Cloudflare Turnstile (człowiek/bot): Site Key jest publiczny. Wpisz go tu
// albo ustaw window.PUSZEK_TURNSTILE_SITEKEY / data-turnstile-sitekey.
// Pusty = Turnstile wyłączony, czat działa jak dotychczas.
var TURNSTILE_SITEKEY="0x4AAAAAAHN2iZm3K1rAZXU1";
var turnstileSitekey=window.PUSZEK_TURNSTILE_SITEKEY||(script&&script.dataset&&script.dataset.turnstileSitekey)||TURNSTILE_SITEKEY;
var lang=(document.documentElement.lang||"pl").slice(0,2);
if(!["pl","en","ru"].includes(lang))lang="pl";
var T={
pl:{name:"Puszek",open:"Zapytaj Puszka",sub:"Pomocnik Cartesian School",hello:"Cześć! Jestem Puszek. Zapytaj o lekcję, ćwiczenie albo kurs — podpowiem krok po kroku.",placeholder:"Napisz pytanie…",send:"Wyślij",sleep:"Puszek jeszcze śpi — pomocnik nie jest jeszcze włączony.",error:"Coś poszło nie tak. Spróbuj jeszcze raz za chwilę.",turnstile:"Potwierdź, że jesteś człowiekiem, i wyślij pytanie jeszcze raz.",sug:["Dlaczego -7 // 2 daje -4?","Od czego zacząć kurs?","Jak działa pętla for?"]},
en:{name:"Puszek",open:"Ask Puszek",sub:"Cartesian School assistant",hello:"Hi! I'm Puszek. Ask about a lesson, exercise or course — I'll guide you step by step.",placeholder:"Type your question…",send:"Send",sleep:"Puszek is still asleep — the assistant is not enabled yet.",error:"Something went wrong. Please try again in a moment.",turnstile:"Please confirm you are human and send your question again.",sug:["Why does -7 // 2 give -4?","Where should I start?","How does a for loop work?"]},
ru:{name:"Пушок",open:"Спросить Пушка",sub:"Помощник Cartesian School",hello:"Привет! Я Пушок. Спроси об уроке, упражнении или курсе — подскажу шаг за шагом.",placeholder:"Напиши вопрос…",send:"Отправить",sleep:"Пушок ещё спит — помощник пока не включён.",error:"Что-то пошло не так. Попробуй ещё раз через минуту.",turnstile:"Подтверди, что ты человек, и отправь вопрос ещё раз.",sug:["Почему -7 // 2 даёт -4?","С чего начать курс?","Как работает цикл for?"]}}[lang];
var css=document.createElement("link");css.rel="stylesheet";css.href="/assets/css/puszek-chat.css";document.head.appendChild(css);
var root=document.createElement("div");root.className="puszek-chat";
root.innerHTML='<section class="puszek-panel" hidden aria-label="'+T.name+'"><header class="puszek-head"><img src="/assets/img/logo-sphere.png" alt=""><div><strong>'+T.name+'</strong><small></small></div><button class="puszek-close" aria-label="×">×</button></header><div class="puszek-messages" aria-live="polite"></div><div class="puszek-suggestions"></div><div class="puszek-turnstile" hidden></div><form class="puszek-form"><textarea rows="1" maxlength="1200"></textarea><button type="submit"></button></form></section><button class="puszek-launcher"><img src="/assets/img/logo-sphere.png" alt=""><span></span></button>';
document.body.appendChild(root);
var panel=root.querySelector(".puszek-panel"),msgs=root.querySelector(".puszek-messages"),form=root.querySelector("form"),input=root.querySelector("textarea"),send=form.querySelector("button"),history=[];
root.querySelector(".puszek-head small").textContent=T.sub;
root.querySelector(".puszek-launcher span").textContent=T.open;
input.placeholder=T.placeholder;send.textContent=T.send;
function esc(s){return s.replace(/[&<>"']/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]})}
function rich(s){return esc(s).replace(/\[([^\]]+)\]\((https:\/\/(?:www\.)?cartesianschool\.org\/[^)\s]+)\)/g,'<a href="$2" target="_blank" rel="noopener">$1</a>').replace(/(^|\s)(https:\/\/(?:www\.)?cartesianschool\.org\/[^\s<]+)/g,'$1<a href="$2" target="_blank" rel="noopener">$2</a>')}
function add(text,who){var d=document.createElement("div");d.className="puszek-msg "+who;d.innerHTML=rich(text);msgs.appendChild(d);msgs.scrollTop=msgs.scrollHeight;return d}
add(T.hello,"bot");
var sug=root.querySelector(".puszek-suggestions");
T.sug.forEach(function(q){var b=document.createElement("button");b.type="button";b.textContent=q;b.onclick=function(){input.value=q;form.requestSubmit()};sug.appendChild(b)});
var tsBox=root.querySelector(".puszek-turnstile"),tsWidget=null,tsToken="",tsWaiters=[],tsLoading=null;
function tsSettle(token){tsToken=token||"";var w=tsWaiters;tsWaiters=[];w.forEach(function(fn){fn(tsToken)})}
function tsReset(){tsToken="";if(tsWidget!==null&&window.turnstile){try{window.turnstile.reset(tsWidget)}catch(e){}}}
function tsRender(){if(!turnstileSitekey||tsWidget!==null||!window.turnstile)return;tsBox.hidden=false;tsWidget=window.turnstile.render(tsBox,{sitekey:turnstileSitekey,appearance:"interaction-only",language:lang,callback:function(t){tsSettle(t)},"expired-callback":function(){tsToken="";tsReset()},"error-callback":function(){tsSettle("")}})}
function tsLoad(){if(!turnstileSitekey)return Promise.resolve(false);if(window.turnstile){tsRender();return Promise.resolve(true)}if(!tsLoading){tsLoading=new Promise(function(resolve){var s=document.createElement("script");s.src="https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";s.async=true;s.defer=true;s.onload=function(){tsRender();resolve(true)};s.onerror=function(){tsLoading=null;resolve(false)};document.head.appendChild(s)})}return tsLoading}
function tsGetToken(){if(!turnstileSitekey)return Promise.resolve("");if(tsToken)return Promise.resolve(tsToken);return tsLoad().then(function(ok){if(!ok)return"";if(tsToken)return tsToken;return new Promise(function(resolve){tsWaiters.push(resolve);setTimeout(function(){resolve(tsToken)},120000)})})}
root.querySelector(".puszek-launcher").onclick=function(){panel.hidden=!panel.hidden;if(!panel.hidden){input.focus();tsLoad()}};
root.querySelector(".puszek-close").onclick=function(){panel.hidden=true};
input.addEventListener("keydown",function(e){if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();form.requestSubmit()}});
form.onsubmit=async function(e){e.preventDefault();var q=input.value.trim();if(!q||send.disabled)return;input.value="";sug.hidden=true;add(q,"user");send.disabled=true;var wait=add("…","bot");
try{var token=await tsGetToken();
if(turnstileSitekey&&!token){wait.textContent=T.turnstile;tsReset()}
else{var r=await fetch(endpoint,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:q,history:history.slice(-8),lang:lang,page:location.pathname,turnstileToken:token})});
var data=await r.json().catch(function(){return{}});
wait.innerHTML=rich(data.reply||(data.code==="sleeping"?T.sleep:data.code==="turnstile"?T.turnstile:T.error));
if(data.reply){history.push({role:"user",content:q},{role:"assistant",content:data.reply})}}
}catch(err){wait.textContent=T.error}finally{tsReset();send.disabled=false;msgs.scrollTop=msgs.scrollHeight;input.focus()}};
})();

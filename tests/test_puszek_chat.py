import json, os, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_widget_and_api_files_exist():
    js=(ROOT/"site/assets/js/puszek-chat.js").read_text(encoding="utf-8")
    assert "Zapytaj Puszka" in js and "https://puszek.glaeron.workers.dev" in js and "logo-sphere.png" in js
    # po rusku Пушок (nie Пушек), także w nagłówku; launcher w dopełniaczu zostaje
    assert 'name:"Пушок"' in js and "Я Пушок" in js and "Спросить Пушка" in js and "Пушек" not in js
    assert (ROOT/"site/assets/css/puszek-chat.css").exists()
    # strony kursu/lekcji ładują widżet przez wspólny nav.js
    assert "puszek-chat.js" in (ROOT/"site/assets/js/nav.js").read_text(encoding="utf-8")
    assert (ROOT/"api/puszek.js").exists()
def test_system_prompt_rules():
    core=(ROOT/"api/_puszek-core.js").read_text(encoding="utf-8")
    for phrase in ["Puszek","Пушок (nie Пушек)","Siergej Sobolewski","o-autorze.html","about-author.html","ob-avtore.html","bezpłatny kurs","„Python od zera”","po rusku","krok po kroku"]:
        assert phrase in core
def test_mock_and_sleeping_and_limits():
    script="""
const {handle}=require('./api/_puszek-core');
(async()=>{
 console.log(JSON.stringify(await handle({message:'Cześć',lang:'pl'},{ip:'a',env:{}})));
 console.log(JSON.stringify(await handle({message:'Cześć',lang:'pl'},{ip:'b',env:{PUSZEK_MOCK:'1'}})));
 console.log(JSON.stringify(await handle({message:'x'.repeat(1201)},{ip:'c',env:{PUSZEK_MOCK:'1'}})));
})();
"""
    out=subprocess.check_output(["node","-e",script],cwd=ROOT,text=True)
    rows=[json.loads(x) for x in out.strip().splitlines()]
    assert rows[0]["status"]==503 and rows[0]["json"]["code"]=="sleeping"
    assert rows[1]["status"]==200
    assert rows[2]["status"]==413

def test_gemini_provider_mock():
    script="""
const {handle}=require('./api/_puszek-core');
(async()=>{
 let seen=null;
 const fetchImpl=async(url,opts)=>{seen={url,headers:opts.headers,body:JSON.parse(opts.body)};
  return {ok:true,json:async()=>({candidates:[{content:{parts:[{text:'Cześć, tu Puszek!'}]}}]})};}
 const r=await handle({message:'Cześć',lang:'pl',history:[{role:'assistant',content:'Hej'}]},
  {ip:'gemini-test',env:{PUSZEK_PROVIDER:'gemini',GOOGLE_API_KEY:'test-key'},fetchImpl});
 console.log(JSON.stringify({r,url:seen.url,hasKey:seen.headers['x-goog-api-key']==='test-key',
  roles:seen.body.contents.map(c=>c.role),hasSystem:!!seen.body.systemInstruction}));
 // bez klucza Gemini Puszek śpi
 console.log(JSON.stringify(await handle({message:'Cześć',lang:'pl'},{ip:'gemini-sleep',env:{PUSZEK_PROVIDER:'gemini'}})));
})();
"""
    out=subprocess.check_output(["node","-e",script],cwd=ROOT,text=True)
    rows=[json.loads(x) for x in out.strip().splitlines()]
    assert rows[0]["r"]["status"]==200 and "Puszek" in rows[0]["r"]["json"]["reply"]
    assert "generativelanguage.googleapis.com" in rows[0]["url"] and "gemini-2.5-flash:generateContent" in rows[0]["url"]
    assert rows[0]["hasKey"] and rows[0]["hasSystem"] and rows[0]["roles"]==["model","user"]
    assert rows[1]["status"]==503

def test_groq_and_openrouter_providers_mock():
    script="""
const {handle}=require('./api/_puszek-core');
(async()=>{
 for(const cfg of [
  {provider:'groq',env:{PUSZEK_PROVIDER:'groq',GROQ_API_KEY:'test-groq'}},
  {provider:'openrouter',env:{PUSZEK_PROVIDER:'openrouter',OPENROUTER_API_KEY:'test-or'}},
 ]){
  let seen=null;
  const fetchImpl=async(url,opts)=>{seen={url,headers:opts.headers,body:JSON.parse(opts.body)};
   return {ok:true,json:async()=>({choices:[{message:{content:'Cześć, tu Puszek!'}}]})};}
  const r=await handle({message:'Cześć',lang:'pl',history:[{role:'assistant',content:'Hej'}]},
   {ip:cfg.provider+'-test',env:cfg.env,fetchImpl});
  console.log(JSON.stringify({provider:cfg.provider,r,url:seen.url,
   auth:seen.headers.Authorization,model:seen.body.model,
   roles:seen.body.messages.map(m=>m.role)}));
  // bez klucza Puszek śpi (503), nie woła API
  console.log(JSON.stringify({provider:cfg.provider,
   sleep:await handle({message:'Cześć',lang:'pl'},{ip:cfg.provider+'-sleep',env:{PUSZEK_PROVIDER:cfg.provider}})}));
 }
})();
"""
    out=subprocess.check_output(["node","-e",script],cwd=ROOT,text=True)
    rows=[json.loads(x) for x in out.strip().splitlines()]
    groq, groq_sleep, orr, or_sleep = rows
    assert groq["r"]["status"]==200 and "Puszek" in groq["r"]["json"]["reply"]
    assert groq["url"]=="https://api.groq.com/openai/v1/chat/completions"
    assert groq["auth"]=="Bearer test-groq" and groq["model"]=="llama-3.3-70b-versatile"
    assert groq["roles"]==["system","assistant","user"]
    assert groq_sleep["sleep"]["status"]==503
    assert orr["r"]["status"]==200 and "Puszek" in orr["r"]["json"]["reply"]
    assert orr["url"]=="https://openrouter.ai/api/v1/chat/completions"
    assert orr["auth"]=="Bearer test-or" and orr["model"].endswith(":free")
    assert orr["roles"]==["system","assistant","user"]
    assert or_sleep["sleep"]["status"]==503

def test_cloudflare_worker_mock():
    js=(ROOT/"site/assets/js/puszek-chat.js").read_text(encoding="utf-8")
    assert "window.PUSZEK_ENDPOINT" in js and "data" in js  # endpoint konfigurowalny
    worker=(ROOT/"cloudflare/puszek-worker/src/index.js").read_text(encoding="utf-8")
    for phrase in ["Пушок (nie Пушек)","Siergej Sobolewski","o-autorze.html","about-author.html","ob-avtore.html","bezpłatny kurs","„Python od zera”","po rusku","krok po kroku",
                   "https://cartesianschool.org","https://www.cartesianschool.org"]:
        assert phrase in worker
    assert 'binding = "AI"' in (ROOT/"cloudflare/puszek-worker/wrangler.toml").read_text(encoding="utf-8")
    script="""
import {handleRequest, parseKnowledge} from './cloudflare/puszek-worker/src/index.js';
const knowledge=`- Dzielenie floor — https://cartesianschool.org/pl/chapters/rozdzial-05/05-08.html
  Dzielenie floor dla liczb ujemnych, operator // i reszta %.`;
const fetchImpl=async()=>({ok:true,text:async()=>knowledge});
let seen=null;
const env={AI:{run:async(model,opts)=>{seen={model,opts};return {response:'Cześć, tu Puszek!'};}}};
const post=(origin,body,ip)=>new Request('https://puszek.example.workers.dev/',{method:'POST',
 headers:{'Content-Type':'application/json',Origin:origin,'CF-Connecting-IP':ip},body:JSON.stringify(body)});
// preflight: dozwolony i obcy origin
let r=await handleRequest(new Request('https://x/',{method:'OPTIONS',headers:{Origin:'https://cartesianschool.org'}}),env,fetchImpl);
console.log(JSON.stringify({preflight:r.status,acao:r.headers.get('Access-Control-Allow-Origin')}));
r=await handleRequest(new Request('https://x/',{method:'OPTIONS',headers:{Origin:'https://evil.example'}}),env,fetchImpl);
console.log(JSON.stringify({preflightEvil:r.status}));
// normalna odpowiedź z kontekstem lekcji
r=await handleRequest(post('https://www.cartesianschool.org',{message:'dzielenie floor ujemne',lang:'pl'},'1.1.1.1'),env,fetchImpl);
console.log(JSON.stringify({status:r.status,body:await r.json(),model:seen.model,
 roles:seen.opts.messages.map(m=>m.role),
 systemHasLink:seen.opts.messages[0].content.includes('05-08.html'),
 systemRules:seen.opts.messages[0].content.includes('bezpłatny kurs')}));
// obcy origin, za długie pytanie, brak bindingu AI
r=await handleRequest(post('https://evil.example',{message:'Cześć'},'2.2.2.2'),env,fetchImpl);
console.log(JSON.stringify({evil:r.status}));
r=await handleRequest(post('https://cartesianschool.org',{message:'x'.repeat(1201)},'3.3.3.3'),env,fetchImpl);
console.log(JSON.stringify({tooLong:r.status}));
r=await handleRequest(post('https://cartesianschool.org',{message:'Cześć'},'4.4.4.4'),{},fetchImpl);
console.log(JSON.stringify({sleeping:r.status,body:await r.json()}));
console.log(JSON.stringify({parsed:parseKnowledge(knowledge).length}));
r=await handleRequest(post('https://cartesianschool.org',{message:'Kim jest autor kursów?',lang:'pl'},'5.5.5.5'),env,fetchImpl);
console.log(JSON.stringify({authorStatus:r.status,
 authorInSystem:seen.opts.messages[0].content.includes('Siergej Sobolewski'),
 authorLink:seen.opts.messages[0].content.includes('o-autorze.html')}));
"""
    out=subprocess.check_output(["node","--input-type=module","-e",script],cwd=ROOT,text=True)
    rows=[json.loads(x) for x in out.strip().splitlines()]
    assert rows[0]=={"preflight":204,"acao":"https://cartesianschool.org"}
    assert rows[1]["preflightEvil"]==403
    assert rows[2]["status"]==200 and "Puszek" in rows[2]["body"]["reply"]
    assert rows[2]["model"].startswith("@cf/") and rows[2]["roles"]==["system","user"]
    assert rows[2]["systemHasLink"] and rows[2]["systemRules"]
    assert rows[3]["evil"]==403 and rows[4]["tooLong"]==413
    assert rows[5]["sleeping"]==503 and rows[5]["body"]["code"]=="sleeping"
    assert rows[6]["parsed"]==1
    assert rows[7]["authorStatus"]==200 and rows[7]["authorInSystem"] and rows[7]["authorLink"]

def test_turnstile_mock():
    js=(ROOT/"site/assets/js/puszek-chat.js").read_text(encoding="utf-8")
    # widżet: opcjonalny, sitekey konfigurowalny, interaction-only, token w POST
    for phrase in ["window.PUSZEK_TURNSTILE_SITEKEY","TURNSTILE_SITEKEY",
                   "challenges.cloudflare.com/turnstile/v0/api.js",
                   'appearance:"interaction-only"',"turnstileToken:token",
                   "expired-callback","error-callback"]:
        assert phrase in js
    worker=(ROOT/"cloudflare/puszek-worker/src/index.js").read_text(encoding="utf-8")
    assert "TURNSTILE_SECRET" in worker and "turnstile/v0/siteverify" in worker
    core=(ROOT/"api/_puszek-core.js").read_text(encoding="utf-8")
    assert "TURNSTILE_SECRET" in core and "turnstile/v0/siteverify" in core
    # Worker: sekret + dobry token = 200; sekret + brak/zły token = 403;
    # bez sekretu i bez tokenu działa jak dziś (200)
    script="""
import {handleRequest} from './cloudflare/puszek-worker/src/index.js';
const knowledge=`- Dzielenie floor — https://cartesianschool.org/pl/chapters/rozdzial-05/05-08.html
  Dzielenie floor dla liczb ujemnych.`;
let aiCalls=0, verifySeen=null;
const fetchImpl=async(url,opts)=>{
 if(String(url).includes('siteverify')){
  const form=opts.body; verifySeen={secret:form.get('secret'),response:form.get('response'),remoteip:form.get('remoteip')};
  return {ok:true,json:async()=>({success:form.get('response')==='good-token'})};
 }
 return {ok:true,text:async()=>knowledge};
};
const env={AI:{run:async()=>{aiCalls++;return {response:'Cześć, tu Puszek!'};}},TURNSTILE_SECRET:'test-secret'};
const post=(body,ip)=>new Request('https://puszek.example.workers.dev/',{method:'POST',
 headers:{'Content-Type':'application/json',Origin:'https://cartesianschool.org','CF-Connecting-IP':ip},
 body:JSON.stringify(body)});
let r=await handleRequest(post({message:'Cześć',lang:'pl',turnstileToken:'good-token'},'10.0.0.1'),env,fetchImpl);
console.log(JSON.stringify({good:r.status,body:await r.json(),verifySeen,aiCalls}));
r=await handleRequest(post({message:'Cześć',lang:'pl'},'10.0.0.2'),env,fetchImpl);
console.log(JSON.stringify({missing:r.status,body:await r.json(),aiCalls}));
r=await handleRequest(post({message:'Cześć',lang:'pl',turnstileToken:'bad-token'},'10.0.0.3'),env,fetchImpl);
console.log(JSON.stringify({bad:r.status,body:await r.json(),aiCalls}));
const {TURNSTILE_SECRET,...envNoSecret}=env;
r=await handleRequest(post({message:'Cześć',lang:'pl'},'10.0.0.4'),envNoSecret,fetchImpl);
console.log(JSON.stringify({noSecret:r.status,body:await r.json(),aiCalls}));
"""
    out=subprocess.check_output(["node","--input-type=module","-e",script],cwd=ROOT,text=True)
    rows=[json.loads(x) for x in out.strip().splitlines()]
    assert rows[0]["good"]==200 and "Puszek" in rows[0]["body"]["reply"]
    assert rows[0]["verifySeen"]=={"secret":"test-secret","response":"good-token","remoteip":"10.0.0.1"}
    assert rows[1]["missing"]==403 and rows[1]["body"]["code"]=="turnstile"
    assert rows[2]["bad"]==403 and rows[2]["body"]["code"]=="turnstile"
    assert rows[3]["noSecret"]==200 and "Puszek" in rows[3]["body"]["reply"]
    # AI wołane tylko dla dobrego tokenu i bez sekretu, nie dla odrzuconych
    assert rows[0]["aiCalls"]==1 and rows[1]["aiCalls"]==1 and rows[2]["aiCalls"]==1 and rows[3]["aiCalls"]==2
    # api/_puszek-core: to samo zachowanie
    script="""
const {handle}=require('./api/_puszek-core');
(async()=>{
 const fetchImpl=async(url,opts)=>{
  if(String(url).includes('siteverify'))
   return {ok:true,json:async()=>({success:opts.body.get('response')==='good-token'})};
  throw new Error('unexpected fetch '+url);
 };
 const env={PUSZEK_MOCK:'1',TURNSTILE_SECRET:'test-secret'};
 console.log(JSON.stringify(await handle({message:'Cześć',lang:'pl',turnstileToken:'good-token'},{ip:'ts-good',env,fetchImpl})));
 console.log(JSON.stringify(await handle({message:'Cześć',lang:'pl'},{ip:'ts-missing',env,fetchImpl})));
 console.log(JSON.stringify(await handle({message:'Cześć',lang:'pl',turnstileToken:'bad-token'},{ip:'ts-bad',env,fetchImpl})));
 console.log(JSON.stringify(await handle({message:'Cześć',lang:'pl'},{ip:'ts-nosecret',env:{PUSZEK_MOCK:'1'},fetchImpl})));
})();
"""
    out=subprocess.check_output(["node","-e",script],cwd=ROOT,text=True)
    rows=[json.loads(x) for x in out.strip().splitlines()]
    assert rows[0]["status"]==200
    assert rows[1]["status"]==403 and rows[1]["json"]["code"]=="turnstile"
    assert rows[2]["status"]==403 and rows[2]["json"]["code"]=="turnstile"
    assert rows[3]["status"]==200

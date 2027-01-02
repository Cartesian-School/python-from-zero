import json, os, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_widget_and_api_files_exist():
    js=(ROOT/"site/assets/js/puszek-chat.js").read_text(encoding="utf-8")
    assert "Zapytaj Puszka" in js and "/api/puszek" in js and "logo-sphere.png" in js
    assert (ROOT/"site/assets/css/puszek-chat.css").exists()
    assert (ROOT/"api/puszek.js").exists()
def test_system_prompt_rules():
    core=(ROOT/"api/_puszek-core.js").read_text(encoding="utf-8")
    for phrase in ["Puszek","bezpłatny kurs","„Python od zera”","po rusku","krok po kroku"]:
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

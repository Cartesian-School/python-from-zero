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

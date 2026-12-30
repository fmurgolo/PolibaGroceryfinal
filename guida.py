"""Guida passo-passo con timer (UC7 / PassoCottura), tutta lato browser."""
import json, re
HTML = """<style>body{margin:0;font-family:Nunito,system-ui,sans-serif;text-align:center;color:#1f2a1c}
#c{border:2px solid #e8eee2;border-radius:24px;padding:18px;background:#fff}#c.fine{background:#ffe9a8;animation:l .6s 6 alternate}
@keyframes l{to{background:#ffb4a2}}#t{font-size:52px;font-weight:800}p{font-size:18px;min-height:44px}#in{font-size:14px;color:#5b6b78;min-height:20px}
button{border:0;border-radius:99px;padding:11px 18px;margin:3px;font-weight:800;background:#eef3e8;cursor:pointer}
.v{background:#002B49;color:#fff}</style><div id=c><b id=n></b><p id=x></p><div id=in></div><div id=t></div>
<button class=v id=go>Avvia</button><button id=pa>Pausa</button><button id=re>Reset</button><br>
<button id=pr>← Indietro</button><button id=nx>Avanti →</button></div><script>
const P=__P__,$=id=>document.getElementById(id);let i=0,r=0,h=null,end=0,au;
const stop=()=>{clearInterval(h);h=null};
const draw=()=>{$('t').textContent=P[i].sec?String(r/60|0).padStart(2,'0')+':'+String(r%60).padStart(2,'0'):'👩‍🍳'};
function load(){if(!P.length)return;stop();r=P[i].sec;$('n').textContent='Passo '+(i+1)+' di '+P.length;$('x').textContent=P[i].testo;$('in').textContent=P[i].ingr||'';$('c').className='';['go','pa','re'].forEach(b=>$(b).hidden=!P[i].sec);draw()}
function beep(){[0,.4,.8].forEach(d=>{const o=au.createOscillator();o.connect(au.destination);o.frequency.value=880;o.start(au.currentTime+d);o.stop(au.currentTime+d+.25)})}
$('go').onclick=()=>{if(h||!r)return;au=au||new AudioContext();au.resume();$('c').className='';end=Date.now()+r*1000;
h=setInterval(()=>{r=Math.max(0,Math.round((end-Date.now())/1000));draw();if(!r){stop();$('c').className='fine';$('x').textContent='⏰ Tempo scaduto!';beep()}},250)};
$('pa').onclick=stop;$('re').onclick=load;$('pr').onclick=()=>{if(i){i--;load()}};$('nx').onclick=()=>{if(i<P.length-1){i++;load()}};load();</script>"""

def collega_ingredienti(passi: list[dict], etichette: dict[str, str]) -> list[dict]:
    """Aggiunge a ogni passaggio gli ingredienti nominati nel testo. etichette = {ingrediente: scritta}."""
    def nominato(ing: str, testo: str) -> bool:
        radice = ing if len(ing) <= 4 else ing[:-1]      # "patate" trova anche "patata"
        return "tutti gli ingredienti" in testo or bool(re.search(rf"\b{re.escape(radice)}", testo))
    return [{**p, "ingr": " · ".join(e for ing, e in etichette.items() if nominato(ing, p["testo"].lower()))} for p in passi]

def html_guida(passi: list[dict]) -> str:
    return HTML.replace("__P__", json.dumps(passi).replace("<", "\\u003c"))

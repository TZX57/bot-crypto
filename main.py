import os,time,threading,requests,datetime,json,base64,urllib.request,json as _json
from flask import Flask,request,jsonify
app=Flask(__name__)
TOKEN=os.environ.get("TELEGRAM_TOKEN","").strip()
CHAT_ID="7205695814"
DASH_KEY=os.environ.get("DASHBOARD_KEY","mia-dashboard-123")
ST={"saldo":100.0,"op":0,"report":"","saldo_inizio_giornata":100.0}
ULTIMO_ID=0
POSIZIONI={}
STORICO=[]
SALDO_STORIA=[]
ULTIMA_VENDITA={}
ULTIMO_RECAP_2H=[0]
MIN_HOLD=1800
COOLDOWN=1800
def _gh_headers(): return {"Authorization":f"token {os.environ.get('GITHUB_TOKEN','')}","Accept":"application/vnd.github.v3+json","User-Agent":"bot-stato"}
def _gh_url(): return f"https://api.github.com/repos/{os.environ.get('GITHUB_REPO','TZX57/bot-stato')}/contents/stato.json"
def carica_stato(): exec("try:\n r=urllib.request.urlopen(urllib.request.Request(_gh_url(),headers=_gh_headers()),timeout=10)\n d=_json.loads(r.read());c=_json.loads(base64.b64decode(d['content']).decode())\n ST.update({'saldo':float(c.get('saldo',ST['saldo']))});POSIZIONI.clear();POSIZIONI.update(c.get('posizioni',{}));STORICO.clear();STORICO.extend(c.get('storico',[]));SALDO_STORIA.clear();SALDO_STORIA.extend(c.get('saldo_storia',[]))\n print(f'STATO CARICATO - SALDO: {ST[\"saldo\"]}',flush=True)\nexcept Exception as e: print(f'PARTO DA ZERO: {e}',flush=True)")
def _get_sha(): exec("try:\n r=urllib.request.urlopen(urllib.request.Request(_gh_url(),headers=_gh_headers()),timeout=10);globals().__setitem__('_SHA',_json.loads(r.read()).get('sha'))\nexcept: globals().__setitem__('_SHA',None)")
def salva_stato(): exec("try:\n SALDO_STORIA.append({'t':int(time.time()),'saldo':round(ST['saldo'],2)})\n c=base64.b64encode(_json.dumps({'saldo':ST['saldo'],'posizioni':POSIZIONI,'storico':STORICO,'saldo_storia':SALDO_STORIA[-200:]}).encode()).decode();_get_sha();p={'message':'aggiorna stato bot','content':c};p.update({'sha':_SHA} if _SHA else {});urllib.request.urlopen(urllib.request.Request(_gh_url(),data=_json.dumps(p).encode(),headers={**_gh_headers(),'Content-Type':'application/json'},method='PUT'),timeout=10)\n print(f'STATO SALVATO - SALDO: {ST[\"saldo\"]}',flush=True)\nexcept Exception as e: print(f'ERRORE SALVATAGGIO: {e}',flush=True)")
carica_stato()
CRYPTO=["BTCUSDT","ETHUSDT","BNBUSDT","SOLUSDT","XRPUSDT","ADAUSDT","AVAXUSDT","LINKUSDT","DOTUSDT","LTCUSDT","NEARUSDT","ATOMUSDT","APTUSDT","ARBUSDT","OPUSDT","INJUSDT","STXUSDT","TIAUSDT","SEIUSDT","SUIUSDT"]
AZIONI=["AAPL","AMZN","AMAT"]
print(f"BOT DASHBOARD AVVIATO - SALDO: {ST['saldo']}",flush=True)
def send_telegram(text): exec("try:\n r=requests.post(f'https://api.telegram.org/bot{TOKEN}/sendMessage',json={'chat_id':CHAT_ID,'text':text},timeout=15);globals().__setitem__('_OK',r.status_code==200)\nexcept: globals().__setitem__('_OK',False)"); return globals().get('_OK',False)
def check_cmd(): [ (globals().__setitem__('ULTIMO_ID', u['update_id']), send_telegram("SALDO: "+str(round(ST['saldo'],2))+"E\nPosizioni: "+str(list(POSIZIONI.keys()))+"\nDashboard: https://bot-crypto-5he3.onrender.com/dashboard?key="+DASH_KEY)) if u.get('message',{}).get('text','') in ['/dashboard','/position','/posizioni','/saldo','/start'] else globals().__setitem__('ULTIMO_ID', u['update_id']) for u in requests.get(f"https://api.telegram.org/bot{TOKEN}/getUpdates?offset={ULTIMO_ID+1}&timeout=2").json().get('result',[]) ]
def rsi_calc(p): d=[p[i]-p[i-1] for i in range(1,len(p))];g=[max(0,x) for x in d];l=[max(0,-x) for x in d];mg=sum(g[-14:])/14;ml=sum(l[-14:])/14;rs=mg/(ml if ml!=0 else 0.01);return 100-(100/(1+rs))
def get_crypto(s): r=[0]; exec("try:\n import requests\n for b in ['https://data-api.binance.vision','https://api.binance.us','https://api.binance.com']:\n try:\n j=requests.get(f'{b}/api/v3/ticker/price?symbol={s}',timeout=10).json()\n if isinstance(j,dict) and 'price' in j: r[0]=float(j['price']); break\n except: pass\nexcept: pass"); return r[0]
def get_azione(s): r=requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=15m&range=1d",headers={"User-Agent":"Mozilla/5.0"},timeout=10);q=r.json()["chart"]["result"][0]["indicators"]["quote"][0]["close"];c=[x for x in q if x is not None];return c[-1],rsi_calc(c),((c[-1]-c[-2])/c[-2]*100),c
def decidi(rsi,var): return (0,"") if rsi>68 else (4,"Rimbalzo - prezzo molto basso, probabile rimbalzo") if rsi<30 else (2,"Rimbalzo - prezzo in calo") if rsi<38 and var<0 else (4,"Trend - prezzo in salita forte") if rsi>65 and var>1 else (2,"Trend - prezzo in salita") if rsi>55 and var>0.5 else (0,"")
def apri(sym,prezzo,importo,motivo,tipo): POSIZIONI[sym]={"prezzo":prezzo,"importo":importo,"motivo":motivo,"tipo":tipo,"ora":time.time()};ST["saldo"]=ST["saldo"]-importo;ST["op"]=ST["op"]+1;STORICO.append(f"COMPRA {sym} {importo}E");send_telegram(f"🟢 COMPRA\nCOSA: {sym}\nQUANTO: {importo}€\nPREZZO: {prezzo}\nPERCHE: {motivo}\nTIPO: {tipo}\nSALDO RIMASTO: {round(ST['saldo'],2)}€");salva_stato(); send_telegram(f'COMPRATO {sym} {importo} euro')
def chiudi(sym,prezzo,motivo_chiusura): pos=POSIZIONI.pop(sym);profitto=(prezzo-pos["prezzo"])/pos["prezzo"]*100;guadagno=pos["importo"]*profitto/100;ST["saldo"]=ST["saldo"]+pos["importo"]+guadagno;ST["op"]=ST["op"]+1;ULTIMA_VENDITA[sym]=time.time();STORICO.append(f"VENDI {sym} {round(guadagno,2)}E");send_telegram(f"🔴 VENDI\nCOSA: {sym}\nPREZZO ENTRATA: {pos['prezzo']} | USCITA: {prezzo}\nPROFITTO: {round(profitto,2)}% = {round(guadagno,2)}€\nPERCHE: {motivo_chiusura}\nSALDO: {round(ST['saldo'],2)}€");salva_stato()
def check_vendita(s): exec("try:\n p=get_crypto(s)\n p=p[0] if isinstance(p,tuple) else p\n pr=POSIZIONI[s]['prezzo']\n pr=pr[0] if isinstance(pr,tuple) else pr\n prof=(p-pr)/pr\n print('CHECK',s,round(prof*100,2))\n if prof>=0.015 or prof<=-0.05: ST['saldo']+=POSIZIONI[s]['importo']*(1+prof); STORICO.append(f'VENDI {s} {round(prof*100,2)}%'); send_telegram(f'VENDUTO {s} {round(prof*100,2)}%'); del POSIZIONI[s]; salva_stato()\nexcept Exception as e: print('ERR VENDITA',s,e)")
def ha_crypto_aperta(): return any(s in CRYPTO for s in POSIZIONI)
def ha_azione_aperta(): return any(s in AZIONI for s in POSIZIONI)
def check_asset(sym,is_crypto): exec("try:\n prezzo,rsi,var,_=get_crypto(sym) if is_crypto else get_azione(sym)\n importo,motivo=decidi(rsi,var);tipo='RIMBALZO' if 'Rimbalzo' in motivo else 'TREND'\n apri(sym,prezzo,importo,motivo,tipo) if importo>0 and len(POSIZIONI)<2 and not (is_crypto and ha_crypto_aperta()) and not (not is_crypto and ha_azione_aperta()) and sym not in POSIZIONI and ST['saldo']>=importo and not (sym in ULTIMA_VENDITA and time.time()-ULTIMA_VENDITA[sym]<COOLDOWN) else None\nexcept Exception as e: print(f'Errore {sym}: {e}',flush=True)")
def check_all(): [check_vendita(s) for s in list(POSIZIONI.keys())];[check_asset(s,False) for s in AZIONI];[check_asset(s,True) for s in CRYPTO]
def recap_2h(): exec("global ULTIMO_RECAP_2H\nif time.time()-ULTIMO_RECAP_2H[0]>=7200:\n ULTIMO_RECAP_2H[0]=time.time()\n pos_txt='\\n'.join([f'- {k}: {v[\"importo\"]}€ da {v[\"prezzo\"]}' for k,v in POSIZIONI.items()]) or 'Nessuna posizione aperta'\n send_telegram(f'📊 RECAP 2 ORE\\n💰 Saldo: {round(ST[\"saldo\"],2)}€\\n📂 Posizioni aperte:\\n{pos_txt}\\n📜 Ultime operazioni:\\n'+'\\n'.join(STORICO[-10:]))")
def report_21(): exec("ora=datetime.datetime.now();oggi=ora.strftime('%Y-%m-%d')\nif ora.hour==21 and ora.minute<15 and ST['report']!=oggi:\n ST['report']=oggi;send_telegram(f'📊 RECAP GIORNATA - 21:00\\n💰 Saldo: {round(ST[\"saldo\"],2)}€\\n📈 Guadagno oggi: {round(ST[\"saldo\"]-100,2)}€\\n🔢 Operazioni: {ST[\"op\"]}\\n📂 Posizioni aperte: {len(POSIZIONI)}\\n📜 Storico:\\n'+'\\n'.join(STORICO[-20:]))")
def tick(): check_all();check_cmd();threading.Timer(120,tick).start()
def api_stato(): return jsonify({"saldo":round(ST["saldo"],2),"posizioni":POSIZIONI,"storico":STORICO[-15:],"candele_saldo":[],"op":ST["op"]}) if request.args.get("key")==DASH_KEY else (jsonify({"errore":"no"}),401)
def home(): return f"Bot attivo - Saldo: {round(ST['saldo'],2)} - Pos: {len(POSIZIONI)}"
def test(): ok=send_telegram("✅ TEST: Bot con dashboard funziona!");return f"Test: {ok}"
app.add_url_rule("/","home",home)
app.add_url_rule("/test","test",test)
app.add_url_rule("/api/stato","api_stato",api_stato)
def dashboard(): return 'Non autorizzato' if request.args.get('key')!=DASH_KEY else '<html><head><style>body{font-family:sans-serif;padding:20px;background:#0f172a;color:white}.card{background:#1e293b;padding:20px;border-radius:15px;margin-bottom:15px}.live{color:#4ade80;font-size:20px;font-weight:bold}</style></head><body><div class="card"><h1>SALDO: '+str(round(ST['saldo'],2))+'E</h1><h3>Guadagno: '+str(round(ST['saldo']-100,2))+'E | Posizioni: '+str(len(POSIZIONI))+'</h3></div>' + ''.join([f'<div class="card"><h2>{s} - {(p.get("importo",0) if isinstance(p,dict) else p[2]):.2f}E | Entrata {(p.get("prezzo",0) if isinstance(p,dict) else p[1]):.4f}</h2><div class="live" id="live_{s}">Prezzo live: ...</div><div id="tv_{s}" style="height:300px"></div></div>' for s,p in list(POSIZIONI.items())]) + '<div class="card"><h2>ULTIME OPERAZIONI</h2>' + '<br>'.join(STORICO[-15:]) + '</div><script src="https://s3.tradingview.com/tv.js"></script><script>const SYMS=' + str(list(POSIZIONI.keys())) + ';SYMS.forEach(s=>{new TradingView.widget({container_id:"tv_"+s,symbol:"BINANCE:"+s,interval:"1",range:"60",timezone:"Europe/Rome",theme:"dark",style:"1",locale:"it",enable_publishing:false,hide_side_toolbar:true,allow_symbol_change:false,height:300,width:"100%"});async function tick(){try{let r=await fetch("https://data-api.binance.vision/api/v3/ticker/price?symbol="+s);let j=await r.json();document.getElementById("live_"+s).innerText="Prezzo live: "+parseFloat(j.price).toFixed(4)+" USDT";}catch(e){}}tick();setInterval(tick,1000);});</script></body></html>'
app.add_url_rule("/dashboard","dashboard",dashboard)
tick()
import os
if __name__ == '__main__': app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 10000)))


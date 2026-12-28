# Başmaq 30 • Python 3.8+ • Run only on a trusted local network
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import socket, json, time, threading, secrets, math
rooms = {}
lan_url = ''
lock = threading.Lock()
def player(a):
    return dict(n=str(a['n']).strip()[:12] or 'Qonaq', f=int(a['f'])%12,
                token=secrets.token_hex(16), seen=time.monotonic(), u=[0,0], a=[])
def update(a):
    now=time.monotonic()
    for k in list(rooms):
        if now-rooms[k]['p'][0]['seen']>45:
            del rooms[k]
    op=a['op']
    code=str(a.get('code',''))
    if op=='create':
        if len(rooms)>=60: raise ValueError('Otaq limiti dolub.')
        while True:
            code=''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
            if code not in rooms: break
        rooms[code]=dict(p=[],game=int(a['game'])%30,mode='lobby',round=0,g=None)
    if code not in rooms: raise ValueError('Kod səhvdir və ya otaq bağlanıb.')
    r=rooms[code]
    ps=r['p']
    if r['mode']=='lobby':ps[1:]=[p for p in ps[1:] if now-p['seen']<15]
    if op in ('create','join'):
        if r['mode']!='lobby':raise ValueError('Raund gedir. Otağa qayıdanda qoşul.')
        if len(ps)>=6:raise ValueError('Otaq doludur.')
        x=player(a)
        ps.append(x)
        return dict(code=code,index=len(ps)-1,game=r['game'],token=x['token'],url=lan_url)
    i=next((i for i,p in enumerate(ps) if p['token'] and secrets.compare_digest(p['token'],str(a.get('token','')))),None)
    if i is None:raise ValueError('Otağa yenidən daxil ol.')
    if op=='leave':
        if not i:del rooms[code]
        elif r['mode']=='lobby':ps.pop(i)
        else:ps[i].update(token='',seen=-100,u=[0,0],a=[])
        return {}
    p=ps[i]
    p['seen']=now
    if not i:
        mode=a['mode']
        if mode not in ('lobby','play','result'):raise ValueError('Rejim səhvdir')
        if mode=='play' and r['mode']=='lobby' and len(a['g']['p'])!=len(ps):
            return {'restart':True}
        r.update(mode=mode,game=int(a['game'])%30,round=int(a['round']))
        if mode=='lobby':r['g']=None
        elif 'g' in a:r['g']=a['g']
    if r['mode']=='play' and a['round']==r['round']:
        p['u']=[max(-1,min(1,float(v))) for v in a['u'][:2]]
        p['a']=[[int(j),int(k)] for j,k in a['actions'][-12:] if -1<=k<=15]
    else:p.update(u=[0,0],a=[])
    return dict(index=i,mode=r['mode'],round=r['round'],game=r['game'],
          g=None if i==0 else r['g'],members=[dict(n=b['n'],f=b['f']) for b in ps],
          inputs=[] if i else [dict(u=b['u'],a=b['a']) if now-b['seen']<1.2 else dict(u=[0,0],a=[]) for b in ps])
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,data,status=200,mime='text/plain'):
        b=data.encode()
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(b)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith('/favicon'):return self.send('',204)
        self.send(page,200,'text/html')
    def do_POST(self):
        if self.path!='/game' or self.headers.get_content_type()!='application/json':return self.send('Xəta',400)
        if self.headers.get('Origin','http://'+self.headers['Host'])!='http://'+self.headers['Host']:return self.send('Xəta',403)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<48000:raise ValueError('Paket ölçüsü')
            a=json.loads(self.rfile.read(size))
            with lock:out=json.dumps(update(a),ensure_ascii=False,separators=(',',':'),allow_nan=False)
        except ValueError as e:return self.send(str(e)[:100],400)
        except Exception:return self.send('Məlumat alınmadı',400)
        self.send(out,200,'application/json')
page=r'''<!doctype html>
<html lang="az"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="theme-color" content="#110f20"><title>BAŞMAQ! • 30 oyun</title>
<style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}body{margin:0;color:#faf8ff;background:#110f20 radial-gradient(ellipse at 80% 0,#2d1e4f,transparent 680px) no-repeat;min-height:100vh;font:600 15px/1.4 system-ui,sans-serif}button,input,select{font:inherit;color:inherit;border:none;min-width:0}button,select{cursor:pointer;touch-action:manipulation}button{background:#2c2742;border:1px solid #ffffff16;border-radius:15px;padding:12px 16px;font-weight:800;transition:transform .15s,background .16s}button:active{transform:scale(.95)}button:disabled{opacity:.48;cursor:auto}button:focus-visible,input:focus{outline:3px solid #7cd9ff}input,select{border-radius:13px;background:#17142a;padding:12px;border:1px solid #ffffff25;width:100%}main,header{width:min(1060px,93%);margin:auto}header,.row,.between{display:flex;align-items:center;gap:10px}.between,header{justify-content:space-between}header{padding:18px 0}main{padding-bottom:42px}.logo{font-size:23px;font-weight:1000;font-style:italic;letter-spacing:-1px;background:transparent;padding:0;border:none}.logo b{color:#d6ff52}.dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:#7afece;margin-right:6px}.top{font-size:12px;color:#c5bbdf}h1,h2,h3,p{margin:0}p{color:#c3bfd6;font-weight:500}h1,h2,h3{line-height:1.1;letter-spacing:-.045em}h2{font-size:25px}h3{font-size:20px}.mini{font-weight:850;font-size:11px;letter-spacing:1.6px;text-transform:uppercase}.lime,.violet,.pink{background:#daff54;color:#161227;box-shadow:0 4px #899c33}.violet{background:#9363ff;box-shadow:0 4px #613ac1;color:white}.pink{background:#ff83b6;box-shadow:0 4px #af447d}.wide{width:100%}.primary{padding:15px 20px;font-size:16px}.panel{background:#201c34;border:1px solid #ffffff16;border-radius:25px;padding:22px;display:grid;gap:16px}.center{max-width:530px;margin:18px auto;text-align:center}.hero{isolation:isolate;position:relative;overflow:hidden;border-radius:28px;background:linear-gradient(115deg,#6733e1,#9c69ff);padding:36px;box-shadow:inset 0 1px 0 #ffffff50}.hero:after{content:"";position:absolute;inset:0;background:radial-gradient(#ffffff32 1.5px,transparent 1.8px) 0 0/15px 15px;z-index:-2;opacity:.6}.hero h1{font-size:clamp(42px,6.2vw,76px);font-weight:1000;line-height:.96;letter-spacing:-.065em;margin:15px 0 23px;text-shadow:0 4px #4a2698}.hero em{color:#dbff57}.art{position:absolute;height:108%;width:50%;right:0;top:0;z-index:-1;animation:bob 5s ease-in-out infinite}@keyframes bob{50%{transform:translateY(-6px) rotate(2deg)}}.badge{display:inline-block;border-radius:30px;background:#241d47;color:#fff;padding:6px 12px}.actions{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:16px 0 30px}.actions button{text-align:left;display:flex;align-items:center;gap:13px;padding:18px;background:#251f3b;border-radius:20px}.actions i{background:#443361;border-radius:14px;padding:9px;font-style:normal;font-size:24px}.actions b{margin-left:auto;font-size:20px}.actions small{display:block;font-size:12px;color:#bdb5d2;font-weight:500}.tabs{display:flex;gap:7px;overflow:auto;margin:16px 0}.tabs button{font-size:13px;white-space:nowrap;border-radius:50px;padding:9px 15px}.tabs .on{color:#1f1834;background:#dbff57}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(178px,1fr));gap:13px}.card{padding:0;text-align:left;overflow:hidden;border-radius:20px;background:#251f3a}.thumb{display:grid;place-items:center;position:relative;height:126px;background:radial-gradient(circle at 50% 48%,#ffffff42 0 32%,#ffffff14 32% 47%,transparent 47%),linear-gradient(130deg,var(--a),var(--b));overflow:hidden}.thumb strong{font-size:68px;line-height:1.2;transform:rotate(-10deg);filter:drop-shadow(0 6px 0 #1f153943)}.thumb span{position:absolute;top:9px;left:10px;color:white;background:#18172bba;border-radius:8px;font-size:11px;padding:3px 7px}.thumb:after{content:'✦';position:absolute;top:20%;right:15%;font-size:20px}.cap{padding:13px;display:block;font-size:15px}.cap small{display:block;color:#b4abcb;font-size:11px;margin-top:5px}.code{font:900 36px monospace;letter-spacing:7px;text-align:center;color:#daff54;user-select:all}.party{display:flex;flex-wrap:wrap;gap:7px;justify-content:center}.pill{padding:7px 12px;background:#15122b;border-radius:25px;font-size:13px;overflow-wrap:anywhere}.error{color:#ff9bb8}.chips{display:flex;justify-content:center;gap:6px;flex-wrap:wrap}.chips b{padding:5px 10px;background:#282440;font-size:13px;border-radius:12px}.chips .you{outline:2px solid #d6ff52}.playing{overflow:hidden;user-select:none;touch-action:none}.playing header{display:none}.playing main{width:100%;height:100vh;height:100dvh;display:flex;flex-direction:column;align-items:center;gap:8px;justify-content:center;padding:8px 10px;background:#120f24}.bar{width:min(100%,650px)}.bar button{padding:7px 11px}.bar strong{font-size:20px;color:#daf955}.rail{height:5px;background:#352948;border-radius:10px}.rail div{height:100%;background:#d7ff56;border-radius:10px}.board{position:relative;width:min(100%,calc(100vh - 232px),610px);width:min(100%,calc(100dvh - 232px),610px);aspect-ratio:1;touch-action:none}.board canvas{width:100%;height:100%;display:block;border-radius:22px;box-shadow:0 0 0 2px #534675}.tip{font-size:13px;text-align:center;max-width:550px}.controls{width:min(100%,540px);display:flex;justify-content:space-around;align-items:center;min-height:65px}.joy{border-radius:50%;background:#28223f;border:2px solid #564a78;width:86px;height:86px;display:grid;place-items:center;touch-action:none}.joy i{width:45px;height:45px;border-radius:50%;background:#a381ff;box-shadow:0 4px #563599}.big{font-size:60px}.results{display:grid;gap:8px}.results div{padding:12px;background:#17142a;border-radius:12px}.homebtn{font-size:13px;padding:9px 12px}.wrap{flex-wrap:wrap}
@media(hover:hover){button:not(:disabled):hover{transform:translateY(-3px);filter:brightness(1.09)}}
@media(max-width:620px){.panel{padding:17px}.hero{padding:23px 17px;border-radius:22px}.hero h1{font-size:clamp(33px,8.6vw,50px)}.art{width:54%;right:-7%;top:4%}.actions{gap:8px;margin:12px 0 25px}.actions button{padding:12px 9px;font-size:13px;gap:7px}.actions i{font-size:19px;padding:6px}.actions small{font-size:10px}.actions b{display:none}.grid{grid-template-columns:1fr 1fr;gap:10px}.thumb{height:108px}.thumb strong{font-size:55px}.cap{padding:11px;font-size:14px}.tabs button{padding:9px 12px}.top{font-size:11px}.logo{font-size:20px}header{padding:14px 0}.mini{font-size:10px}.primary{padding:13px 15px}.chips b{font-size:11px}.hero .primary{font-size:14px}}
@media(max-height:560px) and (orientation:landscape){.playing main{display:grid;grid-template-columns:1fr 48% 1fr;grid-template-rows:auto auto auto;align-content:center}.board{grid-row:1/4;grid-column:2;width:min(100%,93vh);justify-self:center}.bar,.chips{grid-column:1}.bar{flex-wrap:wrap;font-size:12px}.tip,.controls{grid-column:3}.controls{flex-wrap:wrap;gap:12px}.bar strong{font-size:15px}.controls button{font-size:12px}}

#profile{max-width:115px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#scores{min-height:30px}.tip{line-height:1.24}
.board{flex:none}.playing main{padding-top:max(7px,env(safe-area-inset-top));padding-bottom:max(7px,env(safe-area-inset-bottom))}
@media(max-width:420px){.playing main{gap:5px}.bar{font-size:13px}.bar strong{font-size:16px}.board{width:min(97%,calc(100vh - 284px));width:min(97%,calc(100dvh - 284px))}.playing main.quiz .board{width:min(97%,calc(100vh - 190px));width:min(97%,calc(100dvh - 190px))}.tip{font-size:12px}.top{gap:5px}#profile{max-width:89px}.logo{font-size:18px}.chips b{padding:4px 8px}.actions small{line-height:1.1}.actions button{font-size:12px}}
@media(max-height:560px) and (orientation:landscape){.playing main{grid-template-columns:23% 47% 23%;gap:5px}.bar{grid-column:1;grid-row:1}.rail{grid-row:2}.chips{grid-row:3;align-self:start}.tip{grid-column:3;grid-row:1/3}.controls{grid-column:3;grid-row:3}.board{width:min(100%,89vh)}}
</style></head><body><header><button class="logo" id="home">BAŞMAQ<b>!</b></button><div class="row top"><span id="status"></span><button id="mute" class="homebtn" aria-label="Səs">🔊</button><button id="profile" class="homebtn">😎 Sən</button></div></header><main id="app"></main>
<script>
'use strict';
const $=id=>document.getElementById(id),app=$('app'),R=Math.random,rand=n=>Math.floor(R()*n),pick=a=>a[rand(a.length)],range=n=>Array.from({length:n},(_,i)=>i),clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),shuffle=a=>{a=a.slice();for(let i=a.length-1;i>0;i--){let j=rand(i+1);[a[i],a[j]]=[a[j],a[i]]}return a},esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const games=[
['🐔','Toyuq liqası','Toyuğu tut, qazana çatdır. Qızılı 3 xaldır. Başmaqdan qaç, sürətlənib toyuq oğurla!'],
['🛸','UFO kirayəsi','İşıqlı dairədə qal. UFO hər 5 saniyədə köçür!'],
['👑','Tac davası','Tacı götür və qaç. Tac sahibinə toxunub tacı al.'],
['🍩','Ponçik daşqını','Ponçikləri ye, acı bibərdən uzaq dur. Bibər 2 xal aparır.'],
['🩴','Başmaq yağışı','Qırmızı dairələrdən çıx. Ayaqda qaldıqca xal qazanırsan.'],
['🎨','Boya basqını','Döşəməni rənglə. Vaxt bitəndə ən çox xana sənin olsun.'],
['🥔','Qaynar kartof','Kartofu başqasına toxunub ötür. Vaxtı bitəndə əlində olmasın!'],
['🏁','Qapı yarışı','Parlaq bayraqları nömrə sırası ilə keç. Hər dövrə əlavə 3 xal.'],
['🐡','Şişkin sumo','Sürətlənib rəqibi dairədən çıxart. Sən də kənara uçma!'],
['📦','Kuryer pişik','Qutunu götür, üzərindəki hərfin binasına apar.'],
['🥚','Yumurta fabriki','Böyük yumurtaya sürətlə toxun. Hər 10 toxunuşda cücə bonusu!'],
['🚦','Dəli svetofor','Yaşılda toxun, qırmızıda dayan. Səhv toxunuş 3 xal aparır.'],
['🎯','Tam mərkəz','Ox yaşıl zolağa çatanda toxun. Mərkəzə yaxınlaşdıqca daha çox xal alırsan.'],
['🐹','Köstəbək ovçusu','Çuxurdan çıxan köstəbəyə toxun. Kaktusa dəymə!'],
['🪰','Milçək dueli','Milçək görünən kimi ona hamıdan tez toxun. Boşa vurma!'],
['🌵','Tullan, kartof!','Ekrana toxunaraq tullan və kaktusları keç.'],
['🎈','Şar partisi','Yalnız yuxarıda göstərilən rəngdəki şarları partlat.'],
['🛹','Yırğalanan taxta','Taxtanı tarazla. Sol və sağ yarılara toxunaraq əyilməni düzəlt.'],
['🥁','Ritm zərbəsi','Top xəttə çatanda uyğun sütuna toxun. Klaviaturada 1, 2, 3.'],
['🚪','Xəyal qapısı','Ulduzun gizləndiyi qapını izlə. Qapılar yer dəyişəndən sonra onu tap.'],
['🧮','Hesab raketi','Misalın düzgün cavabını seç.'],
['🌈','Rəng tələsi','Sözün yazıldığı mürəkkəbin rəngini seç.'],
['🕵️','Fərqlini tap','Digərlərindən fərqli üzə toxun.'],
['🧠','Yaddaş diskosu','İşıqları izlə, sonra eyni sıra ilə təkrarla.'],
['⚖️','Hansı böyükdür?','Nəticəsi daha böyük olan ifadəni seç.'],
['🐸','Qurbağa sayımı','Qurbağaları say və düzgün rəqəmi seç.'],
['🔄','Tərs dünya','Ortadakı oxun əks istiqamətini seç.'],
['🃏','Əkiz kartlar','İki eyni kartı aç. Bütün cütləri tapsan yeni dəst gəlir.'],
['🔢','Rəqəm pilləsi','Ən kiçikdən başlayaraq bütün ədədlərə sıra ilə toxun.'],
['🧩','Kim yox oldu?','Şəkilləri yadda saxla. Sonra yoxa çıxan şəkli seç.']
]
const groups=['Hamısı','Arena','Refleks','Məntiq'],faces=['😎','🤡','🥸','🤪','😺','🐸','🐼','👽','🐥','🐷','🤖','🦊'],colors=['#77f6d2','#ff87ba','#ffce54','#ba9cff','#76caff','#f8966b'],pal=[['#ff9c4e','#f24173'],['#794bfb','#4699fc'],['#fb59a1','#9837bf'],['#12b6be','#3b7698'],['#f9c941','#e66f39'],['#7655e8','#cb63e0']]
const art='<svg class="art" viewBox="0 0 400 340" xmlns="http://www.w3.org/2000/svg"><g fill="#daff54"><path d="M230 5l16 61 82-32-21 68 88-4-67 58 60 45-78 10 29 95-89-52-44 79-25-65-104 38 31-80-84-10 72-56-56-70 116 40z"/><path d="M40 35l6 22 22 6-22 7-6 22-7-22-22-7 22-6z"/></g><g stroke="#201538" stroke-width="8" stroke-linejoin="round" transform="rotate(-12 200 180)"><path d="M135 245l-11 40-29 5m29-5 18 17m87-58 21 40 28-5m-28 5-4 20" fill="none" stroke-linecap="round"/><path d="M121 97C70 22 142 26 148 66Q175-7 187 68Q245 28 208 100" fill="#ff5474"/><path d="M89 142Q106 74 174 77C259 79 236 160 300 147Q298 199 264 217C236 281 76 288 79 196Z" fill="#fff9ee"/><path d="M145 185Q86 139 47 156Q40 176 65 187Q34 195 66 208Q48 234 111 223" fill="#e4dcff"/><g fill="#fff"><circle cx="153" cy="129" r="30"/><circle cx="217" cy="123" r="29"/></g><g fill="#1d1538"><circle cx="164" cy="118" r="7"/><circle cx="224" cy="112" r="6"/></g><path d="M163 165l36-20 36 18-33 34z" fill="#ffad21"/><path d="M169 166l60-3"/><path d="M222 189q14 35-15 30-22-4-5-22" fill="#ff5277"/></g><g transform="translate(312 8) rotate(27)" stroke="#24143e" stroke-width="7"><rect x="0" y="0" width="63" height="142" rx="31" fill="#18ae9c"/><rect x="-7" y="-5" width="63" height="142" rx="31" fill="#7dffe2"/><path d="M-7 27q32-17 63 0v43q-32-18-63 0z" fill="#fc709e"/><path d="M18 36l14 9-10 7" fill="none"/></g><g fill="white"><path d="M348 226l7 24 21 7-21 6-7 24-7-24-22-6 22-7z"/><path d="M62 261l6 14 16 6-16 5-6 16-6-16-14-5 14-6z"/></g></svg>'

let user={n:'Sən',f:0},sound=true,ac,tab=0,sel=0,bots=3,duration=30,page='',session=null,G=null,me=0,keys={},move=[0,0],queue=[],count=0,prevTime=0,oldScore=0,prevRound=0
try{user=JSON.parse(localStorage.basmaq30)||user}catch{}
const lan=location.protocol==='http:' && location.port==='8080'
$('status').textContent=lan?'● LAN':'● Solo'
function beep(hz=480){try{if(!sound||!window.AudioContext)return;ac=ac||new AudioContext();if(ac.state==='suspended')ac.resume();let o=ac.createOscillator(),v=ac.createGain();o.frequency.value=hz;o.frequency.exponentialRampToValueAtTime(hz*1.4,ac.currentTime+.09);v.gain.value=.04;v.gain.exponentialRampToValueAtTime(.0001,ac.currentTime+.14);o.connect(v).connect(ac.destination);o.start();o.stop(ac.currentTime+.15)}catch{}}
$('mute').onclick=()=>{sound=!sound;$('mute').textContent=sound?'🔊':'🔇';beep()}
function button(t,fn,cls=''){return '<button class="'+cls+'" onclick="'+fn+'">'+t+'</button>'}
function load(p,html){page=p;document.body.className=p==='game'?'playing':'';app.innerHTML=html;scrollTo(0,0);$('profile').textContent=faces[user.f]+' '+user.n;$('profile').disabled=!!session}
function panel(p,html){load(p,'<div class="panel center">'+html+'</div>')}
function thumb(i){let [a,b]=pal[i%6];return '<div class="thumb" style="--a:'+a+';--b:'+b+'"><span>#'+String(i+1).padStart(2,'0')+'</span><strong>'+games[i][0]+'</strong></div>'}
function library(){return '<div class="between"><h2>Oyunlar <span style="color:#a898cf">30</span></h2>'+button('🎲 Qarışdır','choose(rand(30))','homebtn')+'</div><div class="tabs" id="tabs"></div><div class="grid" id="grid"></div>'}
function filter(k){tab=k;$('tabs').innerHTML=groups.map((n,i)=>button(n,'filter('+i+')',i===k?'on':'')).join('');$('grid').innerHTML=games.map((g,i)=>k&&Math.floor(i/10)+1!==k?'':button(thumb(i)+'<span class="cap">'+g[1]+'<small>'+groups[1+Math.floor(i/10)]+'  ·  1–6 nəfər</small></span>','choose('+i+')','card')).join('')}
function home(){
 if(session){lobby();return}
 load('home','<div class="hero">'+art+'<span class="mini badge">★ 30 mini-oyun</span><h1>Bir otaq.<br><em>Tam xaos!</em></h1>'+button('▶ Tez oyna','choose(rand(30))','lime primary')+'</div><div class="actions">'+button('<i>＋</i><div>Otaq yarat<small>Dostlarını çağır</small></div><b>↗</b>',"network(0)")+button('<i>⌗</i><div>Kodla qoşul<small>5 simvolluq kod</small></div><b>↗</b>',"network(1)")+'</div>'+library());filter(tab)
}
$('home').onclick=()=>{if(session&&page==='result')return;home()}
function profile(){
 panel('profile','<h2>Oyunçu profili</h2><div class="big" id="face">'+faces[user.f]+'</div><div class="party">'+faces.map((x,i)=>button(x,'facePick('+i+')')).join('')+'</div><input id="nick" maxlength="12" aria-label="Ləqəb" value="'+esc(user.n)+'">'+button('Yadda saxla','saveUser()','lime')+button('Geri','home()'))
}
let pf;function facePick(i){pf=i;$('face').textContent=faces[i]}
$('profile').onclick=()=>{pf=user.f;profile()}
function saveUser(){user={n:$('nick').value.trim()||'Sən',f:pf};try{localStorage.basmaq30=JSON.stringify(user)}catch{}home()}
function selectTag(id,vals,current,label){return '<label>'+label+'<select id="'+id+'">'+vals.map(n=>'<option '+(n===current?'selected':'')+'>'+n+'</option>').join('')+'</select></label>'}
function choose(i){
 sel=i;beep()
 if(session){session.game=i;lobby();return}
 panel('choose','<div style="border-radius:17px;overflow:hidden">'+thumb(i)+'</div><h2>'+games[i][1]+'</h2><p>'+games[i][2]+'</p><div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">'+selectTag('bot',[6,8].includes(i)?[1,2,3,4,5]:[0,1,2,3,4,5],bots,'Bot sayı')+selectTag('secs',[20,30,45,60],duration,'Saniyə')+'</div>'+button('▶ Başla','solo()','lime primary')+button('Dostlarla oyna','network(0)','violet')+button('← Oyunlar','home()'))
}
function solo(){bots=+$('bot').value;if(!bots&&[6,8].includes(sel))bots=1;duration=+$('secs').value;me=0;G=make(sel,[user,...range(bots).map(i=>({n:['Kartof','Ayran','Pişik','Pomidor','Qarpız'][i],f:(user.f+1+i)%12,bot:true}))],duration);play()}
function roomAddress(){
 let url=location.origin
 if(session?.url&&/127\.0\.0\.1|localhost/.test(url))url=session.url
 return url
}
function shareRoom(){
 let link=roomAddress()+'/?room='+session.code
 if(navigator.share)navigator.share({title:'Başmaq!',text:'Otaq kodu: '+session.code,url:link}).catch(()=>{})
 else prompt('Eyni Wi-Fi şəbəkəsindəki dostuna bu linki göndər',link)
}
function network(join){
 if(!lan){panel('help','<h2>Wi-Fi ilə oyna</h2><p>Bir cihazda <b>Basmaq30.py</b> faylını Python 3 və ya Pydroid 3 ilə işə sal. Hamı eyni Wi-Fi şəbəkəsində serverin göstərdiyi ünvanı brauzerdə açsın.</p><p>Orada otaq yarat və ya dostunun kodunu yaz. Bu HTML faylında internet olmadan botlarla oynaya bilərsən.</p>'+button('Geri','home()'));return}
 panel('network','<h2>'+(join?'Kodla qoşul':'Otaq yarat')+'</h2><p>Hamı eyni Wi-Fi şəbəkəsində bu ünvanı açsın.</p><div style="overflow-wrap:anywhere;user-select:all">'+esc(location.origin)+'</div><input id="nick" maxlength="12" placeholder="Ləqəb" value="'+esc(user.n==='Sən'?'':user.n)+'">'+(join?'<input class="code" id="pin" autocomplete="off" maxlength="5" placeholder="KOD" style="text-transform:uppercase">':'')+'<div class="error" id="err"></div>'+button(join?'Qoşul':'Kod yarat','connectRoom('+join+')','lime primary')+button('Geri','home()'))
}
async function request(data){
 const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),4500)
 try{let r=await fetch('/game',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),signal:controller.signal});if(!r.ok)throw Error((await r.text()).slice(0,100));return await r.json()}finally{clearTimeout(timer)}
}
let busy=false
async function connectRoom(join){
 if(busy)return
 let n=$('nick').value.trim()||'Qonaq'+rand(999),code=join?$('pin').value.trim().toUpperCase():''
 busy=true
 try{let data=await request({op:join?'join':'create',code,n,f:user.f,game:sel});if(page!=='network')return
 session={...data,host:!join,mode:'lobby',round:0,game:data.game,peers:[],members:[],retry:0};G=null;me=data.index;prevRound=0;count=0;queue=[];beep();lobby();sync(session)
 }catch(e){if($('err'))$('err').textContent=e.message}finally{busy=false}
}
function lobby(){
 let s=session;if(!s||s.mode==='play')return
 panel('lobby','<div class="between"><span class="mini">Otaq kodu</span>'+button('Çıx','leave()','homebtn')+'</div><div class="code">'+s.code+'</div><p style="font-size:13px">'+esc(location.origin)+'</p><div class="party" id="people"></div><div id="choice"></div>'+(s.host?selectTag('length',[20,30,45,60],duration,'Raund • saniyə')+button('▶ Başlat','launch()','lime primary wide')+button('Oyunu dəyiş','picker()'):'<p>Otaq sahibinin oyunu başlatmasını gözlə…</p>')+'<div id="note" class="error"></div>');roomInfo()
}
function picker(){duration=+$('length').value;load('picker',button('← Otaq','lobby()')+'<br><br>'+library());filter(tab)}
function roomInfo(){
 if(page!=='lobby')return
 let s=session
 $('people').innerHTML=s.members.map((p,i)=>'<span class="pill">'+(i===0?'👑 ':'')+faces[p.f]+' '+esc(p.n)+'</span>').join('')
 let g=games[s.game];$('choice').innerHTML='<h3>'+g[0]+' '+g[1]+'</h3><p style="margin-top:10px">'+g[2]+'</p>'
}
function leave(){let s=session;session=null;if(s)request({op:'leave',code:s.code,token:s.token}).catch(()=>{});G=null;home()}
function launch(){
 let s=session;if(s.members.length<2){$('note').textContent='Ən azı bir dostun qoşulmalıdır.';return}
 duration=+$('length').value;startMatch(s)
}
function startMatch(s){
 s.round++;s.peers=[];s.mode='play';G=make(s.game,s.members,duration);G.round=s.round;play()
}
async function sync(s){
 if(session!==s)return
 let wasRound=s.round,playing=s.mode==='play',end=playing&&s.host&&G.t<=0,mode=end?'result':s.mode
 let payload={op:'poll',code:s.code,token:s.token,game:s.game,mode,round:s.round,u:move,actions:queue.slice(-12)}
 if(s.host&&playing)payload.g=G
 try{
 const a=await request(payload);if(session!==s)return
 if(a.restart){s.mode='lobby';G=null;lobby();$('note').textContent='Oyunçu sayı dəyişdi. Yenidən başlat.';return}
 s.retry=0;me=a.index;s.members=a.members
 if(s.host){
  if(wasRound!==s.round)return setTimeout(()=>sync(s),1)
  s.peers=a.inputs
  if(end){s.mode='result';finish()}
 }else{
  s.game=a.game;s.mode=a.mode
  if(a.g&&a.mode!=='lobby'){
   G=a.g
   if(a.round!==s.round){s.round=a.round;play()}
   if(a.mode==='result'&&page!=='result')finish()
  }else if(page!=='lobby')lobby()
 }
 if(page==='lobby')roomInfo()
 }catch(e){
 if(session!==s)return
 if(++s.retry>3){session=null;panel('lost','<h2>Əlaqə kəsildi</h2><p>'+esc(e.message)+'</p>'+button('Ana menyu','home()'));return}
 }
 setTimeout(()=>sync(s),s.mode==='play'?37:250)
}
function returnRoom(){if(!session){home();return}session.mode='lobby';G=null;lobby()}

const mid={x:320,y:320},dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y),along=(p,r,t)=>({x:p.x+r*Math.cos(t),y:p.y+r*Math.sin(t)}),spot=()=>({x:45+rand(550),y:45+rand(550)}),nearest=(p,q)=>q.reduce((a,b)=>!a||dist(p,b)<dist(p,a)?b:a,null)||mid
function make(i,people,len){
 let g={i,t:len,len,ready:3,age:0,fx:[],q:[],z:[],board:range(100).map(()=>-1),at:0,zone:spot(),owner:-1,lock:0,bomb:5,posts:range(i===7?6:3).map(k=>along(mid,239,k*2*Math.PI/(i===7?6:3)-1.57)),p:people.map((p,j)=>({...p,...along(mid,190,j*6.283/people.length),s:0,idx:j,h:0,c:0,b:0,d:0,k:0,hit:0,ai:0,wait:0,cp:0,yv:0,lift:0,lean:0,velocity:0,combo:0}))}
 if(i===0||i===3||i===9)g.q=range(i===3?19:9).map(()=>item(i))
 if(i===6)g.owner=rand(g.p.length)
 if(i===2)g.zone={...mid}
 if(i>=10)g.p.forEach(p=>question(g,p))
 if(i===14)g.p.forEach(p=>p.q={...g.p[0].q})
 return g
}
function item(i){let q=spot();while(dist(q,mid)<96)q=spot();return {...q,v:i===9?1+rand(3):i===3?(R()<.24?-2:1):R()<.2?3:1,a:R()*6}}
function score(p,n){p.s=Math.max(0,p.s+n);if(G.i<10&&G.fx.length<10)G.fx.push({x:p.x,y:p.y,t:.52,m:(n>0?'+':'')+n})}
function aim(p,i){
 let a=G.zone,o=G.p[G.owner],other=nearest(p,G.p.filter(q=>p!==q)),dash=false
 if(i===0||i===9)a=p.h?(i===0?mid:G.posts[p.h-1]):nearest(p,G.q)
 if(i===2||i===6){
  let run=i===2?p===o:o&&p!==o
  if(run){let enemy=i===2?other:o;a=along(p,180,Math.atan2(p.y-enemy.y,p.x-enemy.x)+.65);if(a.x<0||a.y<0||a.x>640||a.y>640)a=mid}
  else a=i===2?o||mid:other
 }
 if(i===3)a=nearest(p,G.q.filter(q=>q.v>0))
 if(i===4)a=mid
 if(i===5){if(!p.target||dist(p,p.target)<26)p.target=spot();a=p.target}
 if(i===7)a=G.posts[p.cp]
 if(i===8){a=dist(p,mid)>210?mid:other;dash=a===other&&dist(p,a)<123}
 let z=G.z.find(z=>dist(z,p)<115&&z.t>0&&z.t<.69)
 if(z){a=along(p,170,Math.atan2(p.y-z.y,p.x-z.x)+.5);dash=true}
 return [a.x-p.x,a.y-p.y,dash]
}
function arena(dt){
 let {i,p:P}=G
 if(i===1&&G.age>=G.at){G.zone={x:110+rand(420),y:110+rand(420)};G.at=G.age+5}
 if((i===0||i===4)&&G.age>=G.at){
 let a=pick(P);G.z.push({x:a.x,y:a.y,t:1});if(i===4)G.z.push({...spot(),t:1});G.at=G.age+(i===4?.48:1.5)}
 for(let z of G.z){let was=z.t;z.t-=dt;if(was>0&&z.t<=0)for(let p of P)if(dist(p,z)<103&&p.b<=0){p.b=.8;if(p.h){G.q.push(item(i));p.h=0}score(p,i===4?-4:-1)}}
 G.z=G.z.filter(z=>z.t>-.33)
 if(i===0)for(let q of G.q){q.a+=R()*.42-.21;q.x+=dt*63*Math.cos(q.a);q.y+=dt*63*Math.sin(q.a);if(dist(q,mid)<100)q.a=Math.atan2(q.y-320,q.x-320);if(q.x<20||q.y<20||q.x>620||q.y>620)q.a+=Math.PI}
 if(i===6){G.bomb-=dt;if(G.bomb<=0){let p=P[G.owner];score(p,-5);p.b=.85;G.bomb=5;G.owner=(G.owner+1)%P.length;G.lock=G.age+.6}}
 for(let p of P){
 p.b-=dt;p.c-=dt;p.d-=dt;if(p.b>0)continue
 let [x,y,boost]=p.bot?aim(p,i):[...p.u,p.tap];p.tap=false
 let l=Math.max(1,Math.hypot(x,y));x/=l;y/=l
 if(boost&&p.c<=0){p.d=.15;p.c=1.5;p.dx=x||(!y?1:0);p.dy=y}
 if(p.d>0){x=p.dx;y=p.dy}
 let v=dt*(p.d>0?740:p.bot?148:195)*(G.t<9?1.2:1)
 p.x=clamp(p.x+x*v,20,620);p.y=clamp(p.y+y*v,20,620)
 if(p.d>0)for(let a of P)if(p!==a&&dist(p,a)<49&&a.b<=0){
 if(i===8){let h=Math.atan2(a.y-p.y,a.x-p.x);Object.assign(a,along(a,132,h));a.last=p.idx;a.push=G.age}
 if(i===0&&!p.h&&a.h){p.h=a.h;a.h=0}
 a.b=.31
 }
 if(i===0||i===9||i===3){
 let k=G.q.findIndex(q=>dist(p,q)<37)
 if(k>=0&&!p.h){let q=G.q.splice(k,1)[0];if(i===3){score(p,q.v);G.q.push(item(i))}else p.h=q.v}
 if(p.h&&dist(p,i===0?mid:G.posts[p.h-1])<(i===0?64:54)){score(p,i===0?p.h:3);p.h=0;G.q.push(item(i))}
 }
 if(i===1&&dist(p,G.zone)<95)p.s+=dt*5
 if(i===2||i===6){
 if(G.owner<0&&dist(p,mid)<45){G.owner=p.idx;G.lock=G.age+.9}
 if(G.owner===p.idx&&G.lock<G.age){let a=P.find(a=>a!==p&&dist(p,a)<47);if(a){G.owner=a.idx;G.lock=G.age+.85}}
 if((i===2)===(p.idx===G.owner))p.s+=dt*2
 }
 if(i===4)p.s+=dt*2
 if(i===5)G.board[Math.floor(p.y/64)*10+Math.floor(p.x/64)]=p.idx
 if(i===7&&dist(p,G.posts[p.cp])<46){p.cp=(p.cp+1)%6;score(p,p.cp?1:4)}
 }
 if(i===5)P.forEach(p=>p.s=G.board.filter(x=>x===p.idx).length)
 if(i===8)for(let p of P)if(dist(p,mid)>291){if(G.age-p.push<1)score(P[p.last],3);score(p,-1);Object.assign(p,along(mid,68,R()*6));p.b=.6;p.d=0;p.push=-2}
 G.fx=G.fx.filter(f=>(f.t-=dt)>0)
}

const shades=['#ff5577','#54bcff','#ffda52','#52e491'],words=['Qırmızı','Mavi','Sarı','Yaşıl'],symbols=['🍩','🐔','🍕','🍉','🛸','🤡','🍒','🍓','🎾','🚕','🍋','🎃'],arrows=['⬆','➡','⬇','⬅']
function question(g,p){
 let i=g.i,a=rand(16)+3,b=rand(9)+1,q=p.q={born:g.age,o:[],good:0,title:'',cols:2,show:0}
 function choices(ans){q.o=shuffle([ans,ans+1,ans+2,ans>1?ans-1:ans+3]);q.good=q.o.indexOf(ans)}
 if(i===13){q.cols=3;q.good=rand(9);q.o=range(9).map(k=>k===q.good?'🐹':'🌵');q.title='Köstəbəyi tut!'}
 if(i===14){q.x=85+rand(470);q.y=160+rand(390);q.show=.25+R()*.8}
 if(i===15)q.x=635
 if(i===16){q.good=rand(4);q.o=shuffle([0,1,2,3]);q.title=words[q.good];q.good=q.o.indexOf(q.good)}
 if(i===18){q.good=rand(3);q.cols=3;q.o=['1','2','3']}
 if(i===19){q.good=rand(3);q.cols=3;q.o=['🚪','🚪','🚪'];q.show=1.7;q.from=rand(3);q.to=(q.from+1+rand(2))%3;q.start=q.good===q.from?q.to:q.good===q.to?q.from:q.good}
 if(i===20){let op=rand(3);q.title=a+[' + ',' − ',' × '][op]+b+' = ?';if(op===1&&a<b)q.title=b+' − '+a+' = ?';choices([a+b,Math.abs(a-b),a*b][op])}
 if(i===21){q.title=pick(words);q.good=rand(4);q.o=words}
 if(i===22){q.cols=4;q.good=rand(16);let pair=pick([['😀','😃'],['🤪','😜'],['😐','😑'],['🌝','🌚'],['😄','😁']]);q.o=range(16).map(k=>pair[+(k===q.good)]);q.title='Biri fərqlidir'}
 if(i===23){q.seq=range(Math.min(6,3+Math.floor(p.s/9))).map(()=>rand(4));q.show=q.seq.length*.63;q.n=0;q.o=['1','2','3','4']}
 if(i===24){let c=rand(16)+4;if(c===a+b)c++;q.o=[a+' + '+b,(c+3)+' − 3'];q.good=+(c>a+b);q.title='Hansının cavabı böyükdür?'}
 if(i===25){let n=rand(8)+2;q.icons=shuffle(range(12).map(k=>k<n?'🐸':'🐢'));choices(n)}
 if(i===26){let k=rand(4);q.title=arrows[k];q.good=(k+2)%4;q.o=arrows}
 if(i===27){let s=shuffle(symbols).slice(0,6);q.o=shuffle([...s,...s]);q.cols=4;q.open=[];q.done=[]}
 if(i===28){q.o=shuffle(range(9).map(x=>x+1));q.cols=3;q.n=1;q.title='1 → 9'}
 if(i===29){q.o=shuffle(symbols).slice(0,4);q.good=rand(4);q.show=1.65;q.list=shuffle(q.o);q.title='Yadda saxla'}
}
function green(g){return (g.age%3.4)<1.89}
function needle(g){return 320+260*Math.sin(g.age*3.6)}
function rhythm(q){return 80+(G.age-q.born)*355}
function judge(p,ok,n=1,again=true){
 score(p,ok?n:-1);p.hit=ok?.24:-.28;p.wait=G.age+(ok?.12:.32)
 if(again)question(G,p)
}
function hit(p,k){
 let {i,age}=G,q=p.q,elapsed=age-q.born
 if(p.wait>age)return
 switch(i){
 case 10:p.combo++;score(p,p.combo%10?1:6);p.wait=age+.045;p.hit=.11;break
 case 11:score(p,green(G)?1:-3);p.hit=green(G)?.1:-.21;p.wait=age+.08;break
 case 12:{let d=Math.abs(needle(G)-320);judge(p,d<71,d<23?5:2,false);p.wait=age+.43;break}
 case 14:if(k===0&&elapsed>=q.show){judge(p,true,3,false);question(G,p);for(let a of G.p)a.q={...p.q}}else judge(p,false,1,false);break
 case 15:if(p.lift===0)p.yv=745;break
 case 17:p.velocity+=k===0?-1.25:1.25;break
 case 18:judge(p,k===q.good&&Math.abs(rhythm(q)-472)<65,3);break
 case 23:if(elapsed<q.show)return;if(k!==q.seq[q.n])judge(p,false);else if(++q.n===q.seq.length)judge(p,true,3);else p.hit=.12;break
 case 27:if(q.done.includes(k)||q.open.includes(k)||q.open.length===2)return
 q.open.push(k)
 if(q.open.length===2){if(q.o[k]===q.o[q.open[0]]){q.done.push(...q.open);q.open=[];judge(p,true,2,q.done.length===12)}else q.close=age+.61}break
 case 28:if(q.o[k]===q.n){q.n++;judge(p,true,1,q.n===10)}else judge(p,false,1,false);break
 default:if(elapsed>=q.show)judge(p,k===q.good,2)
 }
}
function puzzle(p,dt){
 let {age,i}=G,q=p.q
 p.hit=Math.sign(p.hit)*Math.max(0,Math.abs(p.hit)-dt)
 if(i===15){
 p.yv-=dt*1850;p.lift=Math.max(0,p.lift+dt*p.yv)
 q.x-=dt*(282+Math.min(135,age*4))
 if(!q.past&&q.x<173&&q.x>83&&p.lift<66){q.past=true;judge(p,false,1,false)}
 if(q.x<0){if(!q.past)judge(p,true,2,false);q.x=650+rand(170);q.past=false}
 }
 if(i===17){
 p.velocity+=dt*(1.9*p.lean+2*Math.sin(age*3.5)+.45);p.velocity*=1-dt*.8;p.lean+=dt*p.velocity
 if(Math.abs(p.lean)>.91){p.lean=0;p.velocity=0;judge(p,false,1,false)}else if(Math.abs(p.lean)<.42)p.s+=dt*4
 }
 if(i===27&&q.open.length===2&&age>=q.close)q.open=[]
 if((i===13&&age-q.born>1.28)||(i===16&&age-q.born>2.4))question(G,p)
 if(i===18&&rhythm(q)>570)judge(p,false)
 if(!p.bot||p.ai>age)return
 q=p.q;let e=age-q.born
 p.ai=age+.61+R()*.7
 if(i===10||i===11){p.ai=age+.14+R()*.18;if(i===10||green(G)||R()<.18)hit(p,0);return}
 if(i===12){p.ai=age+.08;if(Math.abs(needle(G)-320)<55&&R()<.52)hit(p,0);return}
 if(i===15){p.ai=age+.05;if(q.x<245&&q.x>190&&R()<.66)hit(p,0);return}
 if(i===17){p.ai=age+.27;if(Math.abs(p.lean+p.velocity*.4)>.3)hit(p,p.lean+p.velocity*.4>0?0:1);return}
 if(i===18){p.ai=age+.1;if(rhythm(q)>439&&R()<.67)hit(p,q.good);return}
 if(e<q.show+.32)return
 if(i===27){let k=pick(range(12).filter(k=>!q.done.includes(k)&&!q.open.includes(k)));if(q.open.length&&R()<.51)k=q.o.findIndex((s,j)=>j!==q.open[0]&&q.o[q.open[0]]===s);if(k!=null)hit(p,k);return}
 let correct=i===23?q.seq[q.n]:i===28?q.o.indexOf(q.n):q.good
 hit(p,R()<.8?correct:rand(q.o.length||1))
}
function tick(dt){
 if(G.ready>0){G.ready-=dt;return}
 G.t=Math.max(0,G.t-dt);G.age=G.len-G.t
 for(let p of G.p){
 if(!p.bot){
 let src=session&&p.idx!==0?session.peers[p.idx]:{u:move,a:queue}
 p.u=src?.u||[0,0]
 for(let [id,k] of (src?.a||[]))if(id>p.k){p.k=id;if(G.i<10)p.tap=true;else hit(p,k)}
 }
 if(G.i>=10)puzzle(p,dt)
 }
 if(G.i<10)arena(dt)
}

let ctx,targets=[],pointer=null
function rect(x,y,w,h,c,r=16){
 ctx.fillStyle=c;ctx.beginPath();r=Math.min(r,w/2,h/2);ctx.moveTo(x+r,y);ctx.arcTo(x+w,y,x+w,y+h,r);ctx.arcTo(x+w,y+h,x,y+h,r);ctx.arcTo(x,y+h,x,y,r);ctx.arcTo(x,y,x+w,y,r);ctx.fill()
}
function circle(x,y,r,c){ctx.fillStyle=c;ctx.beginPath();ctx.arc(x,y,Math.max(0,r),0,Math.PI*2);ctx.fill()}
function text(m,x,y,n,c='#fff',max=590){ctx.fillStyle=c;ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='900 '+n+'px system-ui, sans-serif';ctx.fillText(String(m),x,y,max)}
function line(x,y,a,b,c,w){ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(a,b);ctx.strokeStyle=c;ctx.lineWidth=w;ctx.stroke()}
function drawArena(p){
 let {i,p:P,zone:o,owner,q,z,age}=G
 if(i===0){circle(320,320,75,'#7bffce');circle(320,320,67,'#1b2746');text('🍲',320,320,78)}
 if(i===1){circle(o.x,o.y,95,'#49ffcf55');text('🛸',o.x,o.y-32,76);text(Math.ceil(G.at-age),o.x,o.y+32,38)}
 if(i===2&&owner===-1)text('👑',320,320,62)
 if(i===5)G.board.forEach((a,k)=>rect(k%10*64+2,Math.floor(k/10)*64+2,60,60,colors[a]||'#393254',9))
 if(i===6)text('🥔 '+G.bomb.toFixed(1),320,45,34)
 if(i===7||i===9)G.posts.forEach((a,k)=>{let hot=i===7?p.cp===k:p.h===k+1;circle(a.x,a.y,46,hot?'#daff55':'#79709d');text(i===7?k+1:'ABC'[k],a.x,a.y,40,'#181331')})
 if(i===8){circle(320,320,300,'#ff80ac');circle(320,320,290,'#48337a');circle(320,320,160,'#604193')}
 for(let a of z){circle(a.x,a.y,103,'#ff436852');circle(a.x,a.y,103*(1-Math.max(0,a.t)),'#ff335577');text(a.t>0?'!':'🩴',a.x,a.y,a.t>0?62:135)}
 for(let a of q){
 let x=a.x,y=a.y+4*Math.sin(age*5+a.a)
 if(i===0&&a.v===3)circle(x,y,24,'#ffd741')
 if(i===9){rect(x-20,y-20,40,40,'#ffbc71',6);text('ABC'[a.v-1],x,y,26,'#261937')}
 else text(i===0?'🐔':a.v>0?'🍩':'🌶️',x,y,36)
 }
 for(let a of P){
 let x=a.x,y=a.y,c=colors[a.idx]
 if(a.d>0)circle(x-20*a.dx,y-20*a.dy,26,c+'77')
 circle(x,y+5,27,'#120f21');if(a===p)circle(x,y,30,'white')
 circle(x,y,25,c);text(a.b>0?'😵':faces[a.f],x,y,36)
 let m=a.idx===owner?(i===6?'🥔':'👑'):a.h?(i===9?'ABC'[a.h-1]:a.h===3?'🐔×3':'🐔'):a===p?'▼':''
 if(m)text(m,x,y<60?y+43:y-43,m==='▼'?19:30)
 }
 for(let f of G.fx)text(f.m,f.x,f.y-84+f.t*79,35,'#daff55')
}
function tile(k,x,y,w,h,m,c='#46396b',size=44,ink='#fff'){
 targets.push({k,x,y,w,h})
 rect(x,y+6,w,h,'#141125');rect(x,y,w,h,c);text(m,x+w/2,y+h/2,size,ink,w-12)
}
function drawPuzzle(p){
 let {i,age}=G,q=p.q,e=age-q.born
 targets=[]
 if(i===10||i===11||i===12||i===15){
 targets.push({x:0,y:0,w:640,h:640,k:0})
 if(i===10){text('× '+p.combo,320,100,54,'#ffe56b');circle(320,331,182,'#fc8e46');circle(320,316,180,'#ffcf61');text(p.combo%10===0&&p.combo?'🐣':'🥚',320,311,p.hit>0?170:208)}
 if(i===11){circle(320,290,190,green(G)?'#41dd98':'#ff497c');text(green(G)?'TOXUN':'DAYAN',320,290,66,'#151325')}
 if(i===12){text('🎯',320,154,100);rect(45,293,550,70,'#675987');rect(249,293,142,70,'#75e5ad');rect(297,293,46,70,'#deff51');rect(needle(G)-7,268,14,120,'#fff');text('2          5          2',320,418,25)}
 if(i===15){text('☁️',520-age*22%450,100,90);rect(0,450,640,190,'#4e3b76',0);line(0,450,640,450,'#7ff2bd',7);text('🥔',128,420-p.lift,65);text('🌵',q.x,412,74)}
 text(i===15?'TULLAN ↑':i===11?'':'TOXUN!',320,564,40);return
 }
 if(i===14){if(e>=q.show){circle(q.x,q.y,65,'#ddff72');text('🪰',q.x,q.y,79);targets.push({k:0,x:q.x-68,y:q.y-68,w:136,h:136})}else text('Hazır ol…',320,320,55);return}
 if(i===17){
 text('Tarazlığı qoru',320,90,37)
 ctx.save();ctx.translate(320,302);ctx.rotate(p.lean);rect(-245,0,490,24,'#d7ff52');text('🤡',p.lean*200,-48,92);ctx.restore()
 text('▲',320,344,53);tile(0,30,473,280,135,'←');tile(1,330,473,280,135,'→');return
 }
 if(i===18){for(let k=0;k<3;k++)tile(k,15+207*k,14,193,610,k+1,'#433267',34)
 line(0,472,640,472,'#d9fd6a',11);circle(112+207*q.good,rhythm(q),38,'#ff85bd');return}
 if(i===19){
 text(e<.7?'Ulduzu yadda saxla':e<q.show?'İzlə…':'Hansı qapı?',320,93,41)
 for(let k=0;k<3;k++){
 let dest=k===q.from?q.to:k===q.to?q.from:k,h=clamp(e-.7,0,1)
 let x=26+200*(k+(dest-k)*h),y=217+Math.sign(dest-k)*Math.sin(h*Math.PI)*132
 tile(dest,x,y,182,213,e<.7&&k===q.start?'⭐':'🚪','#553984',100)
 }return}
 if(i===25){q.icons.forEach((m,k)=>text(m,105+k%4*142,60+Math.floor(k/4)*77,57))}
 else if(i===29){text(e<q.show?'Yadda saxla':'Kim yox oldu?',320,81,38);text(q.list.filter(m=>e<q.show||m!==q.o[q.good]).join('  '),320,187,65);if(e<q.show)return}
 else if(i===23)text(e<q.show?'İzlə…':'Təkrarla  '+q.n+' / '+q.seq.length,320,102,40)
 else text(q.title,320,i===22||i===28?57:100,i===26?98:47,i===21?shades[q.good]:'#fff')
 let top=i===25||i===29?273:i===22||i===28?106:i===27?25:191,cols=q.cols,rows=Math.ceil(q.o.length/cols),w=600/cols,h=(619-top)/rows
 q.o.forEach((s,k)=>{
 let x=26+k%cols*w,y=top+Math.floor(k/cols)*h,c='#433960',n=46
 if(i===13||i===22)n=63
 if(i===16){let cx=x+(w-12)/2,cy=y+(h-14)/2-10;tile(k,x,y,w-12,h-14,'');line(cx,cy+25,cx+6,cy+58,'#fff',3);circle(cx,cy,37,shades[s]);circle(cx-12,cy-14,8,'#ffffff9a');return}
 if(i===23)c=e<q.show&&q.seq[Math.floor(e/.63)]===k&&e%.63<.49?'#fff':shades[k]
 if(i===27){if(q.done.includes(k))c='#256056';else if(!q.open.includes(k))s='?';n=59}
 if(i===28&&s<q.n){s='✓';c='#206052'}
 if(i===26)n=72
 tile(k,x,y,w-12,h-14,s,c,n)
 })
}
function render(){
 let p=G.p[me];if(!p)return
 rect(0,0,640,640,'#241e40',0)
 for(let x=16;x<640;x+=32)for(let y=16;y<640;y+=32)circle(x,y,1.6,'#51446c')
 if(G.i<10)drawArena(p);else drawPuzzle(p)
 if(p.hit){ctx.strokeStyle=p.hit>0?'#85ffbe':'#ff5279';ctx.lineWidth=12;ctx.strokeRect(0,0,640,640)}
 if(G.ready>0){rect(0,0,640,640,'#140d2cdd');text(games[G.i][0],320,182,113);text(games[G.i][1],320,303,50);text(Math.ceil(G.ready),320,447,103,'#dbff57')}
 let s=Math.floor(p.s)
 if(s!==oldScore){beep(s>oldScore?670:170);oldScore=s}
 $('time').textContent=Math.ceil(G.t)+' s';$('progress').style.width=G.t/G.len*100+'%'
 let chips=G.p.map((a,j)=>'<b class="'+(j===me?'you':'')+'" style="color:'+colors[j]+'">'+faces[a.f]+' '+esc(a.n.slice(0,6))+' '+Math.floor(a.s)+'</b>').join('')
 if(chips!==lastChips){$('scores').innerHTML=chips;lastChips=chips}
 if(G.i<10)$('dash').textContent=p.c>0?p.c.toFixed(1)+' s':'⚡ Sürət'
}
let lastChips=''
function push(k){if(page!=='game'||G.ready>0||G.t<=0)return;queue.push([++count,k]);if(queue.length>12)queue.shift()}
function play(){
 move=[0,0];keys={};queue=[];pointer=null;oldScore=0;lastChips='';prevTime=performance.now()
 load('game','<div class="bar between">'+button('×','exitGame()')+'<b>'+games[G.i][1]+'</b><strong id="time"></strong></div><div class="rail bar"><div id="progress"></div></div><div class="chips" id="scores"></div><div class="board"><canvas id="arena" width="640" height="640"></canvas></div><p class="tip">'+games[G.i][2]+(G.i<10?' · Joystik / WASD + Space':'')+'</p>'+(G.i<10?'<div class="controls"><div class="joy" id="joy"><i id="knob"></i></div><button id="dash" class="lime primary">⚡ Sürət</button></div>':''))
 app.className=G.i>=10?'quiz':'';ctx=$('arena').getContext('2d');beep();render()
 $('arena').onpointerdown=e=>{
 if(G.i<10){stickStart(e);return}
 let r=$('arena').getBoundingClientRect(),x=(e.clientX-r.left)*640/r.width,y=(e.clientY-r.top)*640/r.height
 let a=targets.find(a=>x>=a.x&&x<=a.x+a.w&&y>=a.y&&y<=a.y+a.h)
 if(a||G.i===14)push(a?a.k:-1)
 }
 if(G.i<10){$('joy').onpointerdown=stickStart;$('dash').onpointerdown=e=>{e.preventDefault();push(0)}}
}
function stickStart(e){
 let b=$('joy').getBoundingClientRect(),fixed=e.currentTarget===$('joy')
 pointer={id:e.pointerId,x:fixed?b.left+b.width/2:e.clientX,y:fixed?b.top+b.height/2:e.clientY}
 e.currentTarget.setPointerCapture(e.pointerId);stick(e)
}
function stick(e){if(!pointer||pointer.id!==e.pointerId||!$('knob'))return
 let x=e.clientX-pointer.x,y=e.clientY-pointer.y,s=Math.max(28,Math.hypot(x,y));move=[x/s,y/s];$('knob').style.transform='translate('+move[0]*23+'px,'+move[1]*23+'px)'}
window.onpointermove=stick
window.onpointerup=window.onpointercancel=e=>{if(pointer&&pointer.id===e.pointerId){move=[0,0];pointer=null;if($('knob'))$('knob').style.transform=''}}
function kb(){move=[+(keys.d||keys.arrowright||0)-(keys.a||keys.arrowleft||0),+(keys.s||keys.arrowdown||0)-(keys.w||keys.arrowup||0)]}
window.onkeydown=e=>{if(page!=='game')return;let k=e.key.toLowerCase();keys[k]=1;kb()
 if(e.repeat)return
 if(e.code==='Space'){e.preventDefault();if(G.i<13||G.i===15)push(0)}
 if(G.i===17&&k.startsWith('arrow'))push(k==='arrowleft'?0:1)
 if(+k>=1&&+k<=targets.length&&G.i>=10&&G.i!==14)push(targets[+k-1].k)}
window.onkeyup=e=>{if(page==='game'){keys[e.key.toLowerCase()]=0;kb()}}
window.onblur=()=>{keys={};move=[0,0];pointer=null}
function exitGame(){if(session){if(confirm(session.host?'Otaq bağlansın?':'Otaqdan çıxırsan?'))leave()}else home()}
function finish(){
 let ranking=[...G.p].sort((a,b)=>Math.floor(b.s)-Math.floor(a.s))
 panel('result','<div class="big">🏆</div><h2>'+games[G.i][1]+'</h2><p>Raund bitdi'+(session?' · '+session.code:'')+'</p><div class="results">'+ranking.map((p,k)=>'<div class="between"><b>'+(Math.floor(p.s)===Math.floor(ranking[0].s)?'👑':k+1)+' '+faces[p.f]+' '+esc(p.n)+'</b><strong>'+Math.floor(p.s)+' xal</strong></div>').join('')+'</div>'+(session?(session.host?button('Otağa qayıt','returnRoom()','lime'):'<p>Yeni raundu otaq sahibi seçir.</p>')+button('Çıx','leave()'):button('Bir də oyna','replay()','lime')+button('🎲 Başqa oyun','choose(rand(30))')+button('Ana menyu','home()')))
}
function replay(){G=make(sel,G.p.map(({n,f,bot})=>({n,f,bot})),duration);play()}
function frame(t){if(page==='game'){
 let dt=Math.min(.16,Math.max(0,(t-prevTime)/1000));prevTime=t
 if(!session||session.host){while(dt>0&&G.t>0){tick(Math.min(dt,.025));dt-=.025}}
 render();if(!session&&G.t===0)finish()
 }requestAnimationFrame(frame)}
home();requestAnimationFrame(frame)
if(lan&&location.search){
 let pin=new URLSearchParams(location.search).get('room')
 if(pin&&/^[A-Z0-9]{5}$/.test(pin)){network(1);$('pin').value=pin}
}
</script></body></html>'''
if __name__=='__main__':
    srv=ThreadingHTTPServer(('',8080),Handler)
    print('Bu cihazda: http://127.0.0.1:8080',flush=True)
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.connect(('192.0.2.1',80))
            lan_url='http://'+sock.getsockname()[0]+':8080'
            print('Wi-Fi: '+lan_url,flush=True)
    except OSError:print('Dostlar: http://<telefonun Wi-Fi IP ünvanı>:8080',flush=True)
    print('Dostlar eyni Wi-Fi ünvanını açsın. Serveri açıq saxla.',flush=True)
    srv.serve_forever()

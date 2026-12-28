"""Başmaq 3D | Render gateway. One Python instance, one shared local JS engine."""
import asyncio
import json
import math
import os
import secrets
import shutil
import time
from collections import deque
from pathlib import Path

from aiohttp import web, WSMsgType

BASE = Path(__file__).resolve().parent
rooms = {}
clients = set()
limits = {}
ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
PORT = int(os.environ.get("PORT", "8080"))
ORIGIN = os.getenv('PUBLIC_ORIGIN', os.getenv('RENDER_EXTERNAL_URL','')).rstrip('/')
engine = None
rpc_lock = asyncio.Lock()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


async def rpc(message):
    async with rpc_lock:
        engine.stdin.write(encode(message).encode()+b'\n')
        await engine.stdin.drain()
        if message['op']=='close':
            return
        data = json.loads(await asyncio.wait_for(engine.stdout.readline(), 3))
        if data.get('error') or data['code']!=message['code'] or data['round']!=message['round']:
            raise RuntimeError('Simulation stopped')
        return data['g']


class Player:
    def __init__(self, ws, data):
        self.ws = ws
        self.profile = {'uid':secrets.token_hex(6),'n':str(data.get('n','')).strip()[:12] or 'Qonaq',
                        'f':int(data.get('f',0)) % 12}
        self.reset()

    def reset(self):
        self.u = [0,0]
        self.actions = deque(maxlen=8)
        self.seq = 0
        self.last = self.tap = 0

    def update(self, data, now):
        x,y = data['u']
        if not all(type(v) in (int,float) and math.isfinite(v) for v in (x,y)):
            raise ValueError()
        scale = max(1, math.hypot(x,y))
        self.u = [x/scale,y/scale]
        self.last = now
        k = data.get('key')
        if type(k) is int and -1<=k<=15 and now-self.tap>=.035:
            self.seq += 1
            self.actions.append([self.seq,k])
            self.tap = now

    def inputs(self,now):
        actions=list(self.actions)
        self.actions.clear()
        return {'u': self.u if now-self.last<.65 else [0,0], 'a':actions}


class Room:
    def __init__(self, game):
        while True:
            self.code=''.join(secrets.choice(ALPHABET) for _ in range(5))
            if self.code not in rooms: break
        self.game=game
        self.round=0
        self.members=[]
        self.mode='lobby'
        self.task=None
        rooms[self.code]=self

    async def broadcast(self, data):
        packet=encode(data)
        async def deliver(p):
            try:
                await asyncio.wait_for(p.ws.send_str(packet),.7)
            except (OSError,asyncio.TimeoutError,RuntimeError):
                await p.ws.close()
        await asyncio.gather(*(deliver(p) for p in self.members if not p.ws.closed))

    async def lobby(self):
        await self.broadcast(dict(op='lobby',code=self.code,game=self.game,
                                  members=[p.profile for p in self.members]))

    async def run(self,length):
        try:
            clock=time.monotonic()
            msg=dict(op='start',players=[p.profile for p in self.members],
                     game=self.game,length=length)
            while self.mode=='play':
                state=await rpc(dict(msg,code=self.code,round=self.round))
                if self.mode!='play':return
                if state['t']<=0:self.mode='result'
                await self.broadcast(dict(op=self.mode,round=self.round,g=state))
                if self.mode!='play':return
                await asyncio.sleep(max(0,.05-(time.monotonic()-clock)))
                now=time.monotonic()
                msg=dict(op='tick',dt=min(.25,now-clock),inputs=[p.inputs(now) for p in self.members])
                clock=now
        except Exception:
            await self.close('Oyun mühərriki dayandı.')
            raise

    async def close(self,reason):
        if self.mode=='closed':return
        self.mode='closed'
        rooms.pop(self.code,None)
        await self.broadcast({'op':'error','message':reason})
        if engine.returncode is None:
            await rpc({'op':'close','code':self.code})
        await asyncio.gather(*(p.ws.close() for p in self.members),return_exceptions=True)

    async def remove(self,p):
        if self.mode=='closed' or p not in self.members:return
        if p is self.members[0]:
            await self.close('Otaq sahibi çıxdı.')
        elif self.mode=='lobby':
            self.members.remove(p)
            await self.lobby()
        else:
            p.reset()

    async def command(self,p,m,now):
        op=m.get('op')
        if op=='input':
            if self.mode=='play' and m.get('round')==self.round:p.update(m,now)
            return
        if p is not self.members[0]:return
        if op=='return' and self.mode=='result':
            self.members=[x for x in self.members if not x.ws.closed]
            self.mode='lobby'
            await self.lobby()
        elif self.mode=='lobby' and op in ('select','start'):
            self.game=int(m['game'])%30
            if op=='select' or len(self.members)<2:
                await self.lobby()
                return
            length=m.get('length')
            if length not in [20,30,45,60]:raise ValueError()
            self.mode='play'
            self.round+=1
            for x in self.members:x.reset()
            self.task=asyncio.create_task(self.run(length))


def rate(address):
    now=time.monotonic()
    if len(limits)>4096:
        for key in list(limits):
            if now-limits[key][0]>60:limits.pop(key)
        if len(limits)>4096:return False
    start,n=limits.get(address,(now,0))
    if now-start>60:start,n=now,0
    limits[address]=(start,n+1)
    return n<45


async def socket(req):
    origin=req.headers.get('Origin','')
    expected=ORIGIN or ('http://'+req.host)
    if origin!=expected or (os.getenv('RENDER') and not origin.startswith('https://')):
        raise web.HTTPForbidden()
    addr=req.remote
    if os.getenv('RENDER'):
        addr=req.headers.get('X-Forwarded-For',addr or '').split(',')[-1].strip()
    if len(clients)>=240 or not rate(addr):raise web.HTTPTooManyRequests()
    ws=web.WebSocketResponse(max_msg_size=1024,heartbeat=18,compress=False)
    await ws.prepare(req)
    clients.add(ws)
    room=p=None
    try:
        m=await ws.receive_json(timeout=9)
        p=Player(ws,m)
        if m['op']=='create':
            if len(rooms)>=40:raise ValueError('Otaq limiti dolub.')
            room=Room(int(m['game'])%30)
        elif m['op']=='join':
            room=rooms.get(m['code'])
            if not room:raise ValueError('Otaq tapılmadı. Kodu yoxla.')
            if room.mode!='lobby':raise ValueError('Raund bitəndə yenidən qoşul.')
            if len(room.members)>=6:raise ValueError('Otaq doludur.')
        else:raise ValueError()
        room.members.append(p)
        await ws.send_json({'op':'welcome','uid':p.profile['uid']})
        await room.lobby()
        tokens,last=75,time.monotonic()
        async for msg in ws:
            if msg.type!=WSMsgType.TEXT:break
            now=time.monotonic()
            tokens=min(75,tokens+(now-last)*48)-1
            last=now
            if tokens<0:break
            await room.command(p,msg.json(),now)
    except (AttributeError,ValueError,TypeError,KeyError,OverflowError,RecursionError,asyncio.TimeoutError) as e:
        if not ws.closed:
            reason=str(e)
            await ws.send_json({'op':'error','message':reason if reason.startswith(('Otaq ','Raund ')) else 'Sorğu düzgün deyil.'})
    except (OSError,RuntimeError):
        pass
    finally:
        clients.discard(ws)
        await ws.close()
        if room:await room.remove(p)
    return ws


async def lifecycle(app):
    global engine
    node=shutil.which('node')
    if not node:raise RuntimeError('Node.js required')
    engine=await asyncio.create_subprocess_exec(node,str(BASE/'engine.js'),
        stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE)
    yield
    if engine.returncode is None:
        engine.terminate()
        await engine.wait()


async def shutdown(app):
    await asyncio.gather(*(ws.close(code=1001) for ws in list(clients)),return_exceptions=True)


async def static(req):
    path='engine.js' if req.path=='/engine.js' else 'Basmaq30.html'
    return web.FileResponse(BASE/path,headers={
        'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
        'Referrer-Policy':'no-referrer','X-Frame-Options':'DENY',
        'Content-Security-Policy':"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self' wss: ws:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"})


async def health(req):
    ok=engine is not None and engine.returncode is None
    return web.Response(text='ok' if ok else 'unavailable',status=200 if ok else 503)


app=web.Application(client_max_size=2048)
app.cleanup_ctx.append(lifecycle)
app.on_shutdown.append(shutdown)
app.add_routes([web.get('/',static),web.get('/Basmaq30.html',static),web.get('/engine.js',static),
                web.get('/healthz',health),web.get('/ws',socket)])
if __name__=='__main__':
    web.run_app(app,host='0.0.0.0',port=PORT,access_log=None)

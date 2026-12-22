import json,os,time,threading,struct,subprocess as sp,socket,ssl,uuid,re,ipaddress,secrets,select
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
os.chdir(Path(__file__).resolve().parent)
os.environ.update(XDG_RUNTIME_DIR='/run/user/1000',WAYLAND_DISPLAY='wayland-0',GDK_BACKEND='wayland')
from panel_screen import Screen,lines,GdkPixbuf
now=time.monotonic
def bg(fn,*a):threading.Thread(target=fn,args=a,daemon=True).start()
def nets():
    return [ipaddress.ip_interface(a['local']+'/'+str(a['prefixlen'])) for d in json.loads(sp.check_output(['ip','-j','-4','addr'])) if d['ifname']!='lo' for a in d['addr_info']]
def discover():
    socks=[]; found=set()
    for n in nets():
        for port,addr,probe in [(37020,'239.255.255.250','<Probe><Uuid>uin:'+str(uuid.uuid4())+'</Uuid><Types>inquiry</Types></Probe>'),(3702,'239.255.255.250','<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope" xmlns:a="http://schemas.xmlsoap.org/ws/2004/08/addressing" xmlns:d="http://schemas.xmlsoap.org/ws/2005/04/discovery"><s:Header><a:MessageID>uuid:'+str(uuid.uuid4())+'</a:MessageID><a:To>urn:schemas-xmlsoap-org:ws:2005:04:discovery</a:To><a:Action>http://schemas.xmlsoap.org/ws/2005/04/discovery/Probe</a:Action></s:Header><s:Body><d:Probe/></s:Body></s:Envelope>')]:
            s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);socks.append(s)
            try:
                s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
                s.bind((str(n.ip),37020 if port==37020 else 0))
                s.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_IF,n.ip.packed)
                msg=('<?xml version="1.0" encoding="UTF-8"?>'+probe).encode()
                s.sendto(msg,(addr,port))
                if port==37020:
                    s.setsockopt(socket.SOL_SOCKET,socket.SO_BROADCAST,1)
                    s.sendto(msg,(str(n.network.broadcast_address),port))
            except OSError:pass
    end=now()+2
    while now()<end:
        for s in select.select(socks,[],[],.15)[0]:
            data,(ip,_)=s.recvfrom(32768)
            if b'DeviceDescription' in data or b'IPv4Address' in data or (b'ProbeMatch' in data and any(k in data.lower() for k in (b'onvif',b'networkvideotransmitter'))):found.add(ip)
    for s in socks:s.close()
    for ch in channels.copy().values():
        if ch.active():found.add(ch.ip)
    return sorted(found)
hdai=False
channels={}; owner='';target='';stats={};lock=threading.Lock()
class Channel:
    frame=None;proc=None;ai=False;closed=False;error='正在连接'
    def __init__(self,cfg):
        self.cfg=cfg;self.ip=cfg[0]
    def send(self):
        if self.proc:
            try:self.proc.stdin.write(b'1\n' if self.ai or (target==self.ip and hdai) else b'0\n');self.proc.stdin.flush()
            except OSError:pass
    def run(self):
        while not self.closed:
            p=sp.Popen(['taskset','-c','4-7','python3','worker.py'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL)
            try:
                p.stdin.write(json.dumps(self.cfg).encode()+b'\n');self.proc=p;self.send()
                while not self.closed:
                    if not select.select([p.stdout],[],[],18)[0]:break
                    a,b=struct.unpack('!II',p.stdout.read(8))
                    if a>1000000 or b>4000000:break
                    people,attrs=json.loads(p.stdout.read(a));jpg=p.stdout.read(b)
                    if len(jpg)!=b:break
                    self.frame=(now(),people,attrs,jpg)
                    self.error=''
            except (OSError,ValueError,struct.error):pass
            finally:
                self.proc=None;p.kill();p.wait()
            if not self.frame:
                self.error='连接失败，请核对账号、地址及 H.264 编码';return
            self.error='断流，正在重连';time.sleep(4)
    def active(self):return bool(self.frame and now()-self.frame[0]<2)
def cpu():
    return [list(map(int,l.split()[1:9])) for l in Path('/proc/stat').read_text().splitlines() if l.startswith('cpu')]
def monitor():
    global stats
    prev=cpu();m=Path('/proc/mpp_service')
    if (m/'load_interval').read_text().strip()=='0':(m/'load_interval').write_text('1000\n')
    while True:
        time.sleep(1)
        q=cpu();c=[]
        for x,y in zip(q,prev):
            z=[i-j for i,j in zip(x,y)]
            c.append(round(100*(1-sum(z[3:5])/max(1,sum(z))),1))
        prev=q
        mem=dict(re.findall(r'^(\w+):\s+(\d+)',Path('/proc/meminfo').read_text(),re.M))
        n=list(map(int,re.findall(r'(\d+)%',Path('/sys/kernel/debug/rknpu/load').read_text())))
        v=list(map(float,re.findall(r'rkvdec-core\s+load:\s+([\d.]+)',(m/'load').read_text())))
        temp=max([int(p.read_text())/1000 for p in Path('/sys/class/thermal').glob('thermal_zone*/temp') if p.read_text().strip().isdigit()] or [0])
        stats=dict(cpu=c,npu=n,vdec=v,temp=round(temp,1),ram=round(100-100*int(mem['MemAvailable'])/int(mem['MemTotal']),1))
def display():
    screen=None;last=None
    while True:
        time.sleep(.018)
        ch=channels.get(target)
        if not ch or not ch.active():continue
        if screen and not screen.thread.is_alive():screen=None
        f=ch.frame
        if f is last:continue
        last=f
        if not screen:screen=Screen(threading.Event())
        t,people,attrs,j=f
        loader=GdkPixbuf.PixbufLoader.new_with_type('jpeg');loader.write(j);loader.close()
        pix=loader.get_pixbuf()
        screen.ai=hdai;screen.npu=stats.get('npu',[0]*3)
        screen.attr={int(k):(t,lines(a)) for k,a in attrs.items()} if hdai else {}
        screen.submit(t,pix.get_pixels(),pix.get_width(),pix.get_height(),{int(i):b for i,b in people.items()} if hdai else {},screen.dec+1)
key=Path('access').read_text().strip()
class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def setup(self):
        self.request.settimeout(10)
        super().setup()
    def log_message(self,*a):pass
    def reply(self,x,code=200):
        html=isinstance(x,bytes)
        b=x if html else json.dumps(x).encode()
        self.send_response(code);self.send_header('Content-Type','text/html; charset=utf-8' if html else 'application/json')
        self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Frame-Options','DENY');self.end_headers();self.wfile.write(b)
    def do_GET(self):
        if self.path=='/':return self.reply(Path('index.html').read_bytes())
        self.send_error(404)
    def do_POST(self):
        global owner,target,hdai
        self.connection.settimeout(8)
        try:
            length=int(self.headers['Content-Length'])
            if not 0<length<4096:raise ValueError
            d=json.loads(self.rfile.read(length))
            if not secrets.compare_digest(self.headers.get('X-Panel',''),key):return self.reply({},401)
            op=self.path;ip=d.get('ip','');cid=d.get('cid','')
            if op=='/state':
                return self.reply(dict(stats=stats,channels=[dict(ip=k,ai=c.ai,ok=c.active(),error=c.error) for k,c in channels.copy().items()],target=target,hdai=hdai,mine=bool(owner and owner==cid)))
            if op=='/find':return self.reply(discover())
            if op=='/watch':
                ch=channels[ip];last=None
                self.send_response(200);self.send_header('Content-Type','application/octet-stream');self.send_header('Cache-Control','no-store');self.send_header('Connection','close');self.end_headers();self.close_connection=True
                while not ch.closed:
                    if not ch.active() or last is ch.frame:
                        time.sleep(.02)
                        if select.select([self.connection],[],[],0)[0]:break
                        continue
                    last=ch.frame;t,p,a,j=last
                    h=json.dumps([p if ch.ai else {},{k:lines(v) for k,v in a.items()} if ch.ai else {}]).encode()
                    self.wfile.write(struct.pack('!II',len(h),len(j))+h+j)
                return
            with lock:
                if op=='/add':
                    if not all(isinstance(d[k],str) for k in ('ip','path','user','password')):raise ValueError
                    addr=ipaddress.IPv4Address(ip)
                    if not any(addr in n.network and addr not in [n.ip,n.network.broadcast_address,n.network.network_address] for n in nets()):raise ValueError
                    path=d['path']
                    if not re.fullmatch(r'/[a-zA-Z0-9_./?=&%-]*',path) or len(channels)>=2 or ip in channels:raise ValueError
                    ch=Channel([ip,path,d['user'],d['password']]);channels[ip]=ch;bg(ch.run)
                elif op=='/remove':
                    ch=channels.pop(ip);ch.closed=True
                    if ch.proc:ch.proc.terminate()
                    if target==ip:target=owner=''
                elif op=='/ai':
                    ch=channels[ip];ch.ai=bool(d['on'])
                    if cid and owner==cid and target==ip:hdai=ch.ai
                    ch.send()
                elif cid and (op=='/sync' or (op=='/select' and owner==cid)) and channels[ip].active():
                    old=channels.get(target)
                    owner=cid;target=ip;hdai=channels[ip].ai
                    if old:old.send()
                    channels[ip].send()
                else:raise ValueError
            self.reply({})
        except (KeyError,TypeError,ValueError):self.reply({},400)
        except OSError:pass
if __name__=='__main__':
    server=ThreadingHTTPServer((os.getenv('R5A_BIND','0.0.0.0'),int(os.getenv('R5A_PORT','8443'))),Handler)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain('cert.pem','key.pem')
    server.socket=ctx.wrap_socket(server.socket,server_side=True,do_handshake_on_connect=False)
    bg(monitor);bg(display)
    server.serve_forever()

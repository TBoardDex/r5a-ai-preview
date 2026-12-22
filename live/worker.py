import argparse, ctypes as C, getpass, json, math, os, re, statistics, subprocess, sys, threading, time
from pathlib import Path
out=os.fdopen(os.dup(1),"wb")
os.dup2(2,1)
import gi
gi.require_version("Gst","1.0")
from gi.repository import Gst
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,"..")
import demo

clock=time.monotonic
import fast
scheduler=fast.Scheduler()
vis=C.CDLL("./attr.so")
screen=None
def emit(**kw):
    if screen: return screen.event(kw)
    print(json.dumps(dict(t=round(clock()-start,5),**kw)),flush=True)

def iou(a,b):
    area=lambda r:(r[2]-r[0])*(r[3]-r[1])
    overlap=math.prod(max(0,min(a[i+2],b[i+2])-max(a[i],b[i])) for i in range(2))
    return overlap/(area(a)+area(b)-overlap)

class Tracker:
    def __init__(self):
        self.active={}
        self.uid=0
    def update(self,data,w,h):
        boxes=[]
        for row in sorted(data,key=lambda r:-r[4]):
            b=[max(0,min(round(v),[w,h][k%2])) for k,v in enumerate(row[:4])]
            if b[2]-b[0]<4 or b[3]-b[1]<8 or any(iou(b,r)>.45 for r in boxes):
                continue
            boxes.append(b+[round(row[4],4)])
        found={}
        for high in (True,False):
            group=[b for b in boxes if (b[4]>=.5)==high]
            pairs=sorted(((iou(b,r),i,j) for i,(r,_) in self.active.items()
                          if i not in found for j,b in enumerate(group)),reverse=True)
            taken=set()
            for score,i,j in pairs:
                if score<.3: break
                if i not in found and j not in taken:
                    found[i]=group[j]
                    taken.add(j)
            if high:
                for j,b in enumerate(group):
                    if j not in taken:
                        self.uid+=1
                        found[self.uid]=b
        self.active={i:(b,n+1) for i,(b,n) in self.active.items() if n<30}
        self.active.update({i:(b,0) for i,b in found.items()})
        return found

def prepare():
    demo.cases={k:v for k,v in demo.cases.items() if k in ("upper","lower","style","backpack","hat","mask","glasses")}
    prompts=[demo.encode(template.format(label)) for _,_,template,labels in demo.cases.values() for label in labels]
    vectors=iter(demo.run("textual",prompts)[0])
    if args.fast and second.visual_start(): raise RuntimeError("second visual")
    if vis.visual_start(): raise RuntimeError("visual")
    return {name:{s:next(vectors) for s in labels} for name,(_,_,_,labels) in demo.cases.items()}

stop=threading.Event()
latest=None
def attributes():
    if args.fast: return fast.run(stop,clock,scheduler,vis,second,encode,emit)
    last={}
    while not stop.is_set():
        item=latest
        if not item:
            stop.wait(.005)
            continue
        stamp,p,stride,people=item
        last={i:t for i,t in last.items() if stamp-t<30}
        i=min(people,key=lambda k:last.setdefault(k,stamp-0.001),default=None)
        if i is None or last[i]>=stamp:
            stop.wait(.005)
            continue
        last[i]=stamp
        x,y,r,b,_=people[i]
        h=b-y
        parts={"head":(y,max(1,int(.32*h))),"upper":(y+int(.2*h),int(.38*h)),
               "lower":(y+int(.55*h),int(.45*h)),"body":(y,h)}
        result=encode(vis,p,stride,x,r,parts)
        emit(id=i,box=people[i],attrs=result,ms=round((clock()-stamp)*1000,2))

def encode(model,p,stride,x,r,parts):
    result={}
    for part,(top,height) in parts.items():
        pixels=(C.c_float*(224*224*3))()
        patch=(C.c_ubyte*432)()
        det.crop(p,stride,x,top,r-x,height,pixels,patch)
        vec=(C.c_float*512)()
        if model.infer(pixels,C.sizeof(pixels),vec): raise RuntimeError("visual inference")
        for name,choices in texts.items():
            if {"upper":"upper","lower":"lower","style":"body","backpack":"body"}.get(name,"head")!=part:
                continue
            pred=max(choices,key=lambda k:math.sumprod(vec,choices[k]))
            if name=="skin":
                pred=[statistics.median(patch[k::3]) for k in range(3)] if pred=="a human face" else None
            result[name]=pred
    return result

def monitor():
    path=Path("/sys/kernel/debug/rknpu/load")
    freq=next(Path("/sys/class/devfreq").glob("*npu*/cur_freq"),None)
    while not stop.is_set():
        emit(hz=int(freq.read_text()) if freq else None,npu=list(map(int,re.findall(r"(\d+)%",path.read_text()))))
        stop.wait(.2)


args=argparse.Namespace(fast=True,attrs=True,seconds=0)
scheduler.pause=.3
second=C.CDLL("./attr1.so")
det=C.CDLL("./detect0.so")
Gst.init(None)
host,path,user,password=json.loads(sys.stdin.readline())
src="rtspsrc name=cam latency=120 drop-on-latency=true protocols=tcp ! rtph264depay"
sync="false"
scale="videoscale method=nearest-neighbour ! video/x-raw,width=960,pixel-aspect-ratio=1/1 ! "
pipe=Gst.parse_launch(src+" ! h264parse ! mppvideodec ! identity name=tick signal-handoffs=true sync="+sync+
    " ! queue leaky=downstream max-size-buffers=1 ! "+scale+"videoconvert ! video/x-raw,format=RGB ! appsink name=out sync=false max-buffers=1 drop=true")

cam=pipe.get_by_name("cam")
cam.props.location="rtsp://"+host+":554"+path
cam.props.user_id=user
cam.props.user_pw=password
sink=pipe.get_by_name("out")
decoded=0
stamps={}
def tick(_,info):
    buf=info.get_buffer()
    global decoded
    decoded+=1
    stamps[buf.pts]=clock()
    if len(stamps)>64: stamps.pop(next(iter(stamps)))
    return Gst.PadProbeReturn.OK
pipe.get_by_name("tick").get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER,tick)
if det.init_det(): raise RuntimeError("person.rknn")
if args.attrs: texts=prepare()
tracker=Tracker()
bufs=((C.c_float*5)*1024)()
from gi.repository import GdkPixbuf,GLib
import struct
class Output:
    last=0
    data={}
    def event(self,e):
        if "attrs" in e:self.data[e["id"]]=(clock(),e["attrs"])
    def submit(self,stamp,p,w,h,people,count):
        if clock()-self.last<.054:return
        self.last=clock()
        for k in list(self.data):
            if clock()-self.data[k][0]>8:self.data.pop(k,None)
        meta=json.dumps([people,{i:self.data[i][1] for i in people if i in self.data}]).encode()
        pix=GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(p),GdkPixbuf.Colorspace.RGB,False,8,w,h,(w*3+3)&~3)
        ok,j=pix.save_to_bufferv("jpeg",["quality"],["76"])
        out.write(struct.pack("!II",len(meta),len(j))+meta+j)
        out.flush()

screen=Output()
enabled=threading.Event()
def settings():
    for line in sys.stdin:
        if line.strip()=="1": enabled.set()
        else: enabled.clear()
threading.Thread(target=settings,daemon=True).start()
start=clock()
workers=[threading.Thread(target=f) for f in ([monitor,attributes] if args.attrs else [monitor])]
for worker in workers: worker.start()
pipe.set_state(Gst.State.PLAYING)
try:
    while not stop.is_set() and (not args.seconds or clock()-start<args.seconds):
        sample=sink.emit("try-pull-sample",5*Gst.SECOND)
        if sample is None:
            if pipe.get_bus().pop_filtered(Gst.MessageType.ERROR) or not sink.get_property("eos") or not decoded:
                raise RuntimeError("stream failed or timed out")
            break
        frame=sample.get_buffer()
        stamp=stamps.get(frame.pts)
        if stamp is None: continue
        caps=sample.get_caps().get_structure(0)
        w,h=caps.get_value("width"),caps.get_value("height")
        stride=(w*3+3)&~3
        p=frame.extract_dup(0,frame.get_size())
        if len(p)!=stride*h: raise RuntimeError("unexpected RGB stride")
        if not enabled.is_set():
            screen.submit(stamp,p,w,h,{},decoded)
            continue
        n=det.detect(p,w,h,stride,bufs)
        if n<0: raise RuntimeError("detection")
        people=tracker.update(bufs[:n],w,h)
        if args.fast: scheduler.offer(stamp,p,stride,people,tracker.active)
        else: latest=(stamp,p,stride,people)
        if screen: screen.submit(stamp,p,w,h,people,decoded)
        emit(decoded=decoded,size=[w,h],people=people,ms=round((clock()-stamp)*1000,2))
        if any(not worker.is_alive() for worker in workers): raise RuntimeError("worker failed")
except KeyboardInterrupt:
    pass
finally:
    stop.set()

    pipe.set_state(Gst.State.NULL)
    for worker in workers: worker.join()
    if args.fast: second.stop()
    if args.attrs: vis.stop()
    det.end_det()
    emit(end=decoded)

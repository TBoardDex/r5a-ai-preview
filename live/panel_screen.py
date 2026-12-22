import time, threading, json, math, os
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk,Gdk,GdkPixbuf,GLib
import cairo
now=time.monotonic
colors=["red","orange","yellow","green","blue","purple","pink","white","gray","black","brown"]
names=dict(zip(colors,"红橙黄绿蓝紫粉白灰黑棕"))
names.update(dict(zip(["a short sleeve shirt","a long sleeve jacket","a suit","a dress"],"短袖 长袖 西装 连衣裙".split())))
def lines(a):
    def flag(key,pos,label):return ("有" if a[key]==pos else "无")+label
    return ["上装 "+names[a["upper"]]+"   下装 "+names[a["lower"]],names[a["style"]]+"  "+flag("backpack","carrying a backpack","背包"),
            flag("glasses","glasses","眼镜")+" "+flag("hat","a hat","帽")+" "+flag("mask","a medical face mask","口罩"),
            ]
class Screen:
    ai=True
    def __init__(self,stop):
        self.stop=stop
        self.frame=None
        self.attr={}
        self.npu=[0]*3
        self.dec=self.det=self.display=self.tagged=self.boxed=self.total=0
        self.start=now()
        self.rates=[0]*3
        self.ms=[[],[],[]]
        self.samples=[]
        self.ids={}
        self.updates={}
        self.peak=self.people=0
        self.lock=threading.Lock()
        self.ready=threading.Event()
        self.thread=threading.Thread(target=self.run,daemon=True)
        self.thread.start()
        if not self.ready.wait(5): raise RuntimeError("HDMI unavailable")
    def event(self,d):
        with self.lock:
            if "npu" in d:
                self.npu=d["npu"]
                self.samples.append(self.npu)
            if "attrs" in d:
                i=d["id"]
                self.attr[i]=(now()-d["ms"]/1000,lines(d["attrs"]))
                self.updates[i]=self.updates.get(i,0)+1
                self.ms[1].append(d["ms"])
    def submit(self,stamp,p,w,h,people,count):
        with self.lock:
            self.frame=(stamp,p,w,h,people)
            self.dec=count
            self.det+=1
            self.people+=len(people)
            self.peak=max(self.peak,len(people))
            for i in people:self.ids[i]=self.ids.get(i,0)+1
            self.ms[0].append(round(1000*(now()-stamp),2))
    def run(self):
        self.win=Gtk.Window()
        self.win.set_title("R5A HDMI")
        self.win.connect("delete-event",lambda *_:self.stop.set())
        self.win.connect_after("draw",self.draw)
        self.win.fullscreen()
        self.win.show_all()
        self.win.get_window().set_cursor(Gdk.Cursor.new_for_display(self.win.get_display(),Gdk.CursorType.BLANK_CURSOR))
        self.last=self.painting=None
        self.win.get_frame_clock().connect_after("after-paint",self.after)
        self.win.add_tick_callback(self.tick)
        self.prev=(0,0,0)
        self.then=now()
        self.ready.set()
        GLib.timeout_add(1000,self.report)
        Gtk.main()
    def report(self):
        t=now()
        with self.lock:
            counts=(self.dec,self.det,self.display)
            self.rates=[round((a-b)/(t-self.then),1) for a,b in zip(counts,self.prev)]
            self.then=t
            self.prev=counts
            self.attr={i:a for i,a in self.attr.items() if t-a[0]<8}
            if False:
                print(json.dumps(dict(t=round(t-self.start,4),counts=counts,people=self.people,peak=self.peak,
                      ids=self.ids,updates=self.updates,npu=self.samples,ms=self.ms,boxed=self.boxed,tagged=self.tagged,
                      src=self.frame[2:4] if self.frame else None,output=self.win.get_size(),
                      fullscreen=bool(self.win.get_window().get_state()&Gdk.WindowState.FULLSCREEN),
                      refresh=self.win.get_display().get_monitor_at_window(self.win.get_window()).get_refresh_rate())),flush=True)
            self.people=self.peak=self.boxed=self.tagged=0
            self.ms=[[],[],[]]
            self.ids,self.updates,self.samples={},{},[]
        return True
    def tick(self,*_):
        if self.stop.is_set():
            self.win.destroy()
            Gtk.main_quit()
            return False
        stamp=self.frame[0] if self.frame and now()-self.frame[0]<.65 else None
        if stamp!=self.last:self.win.queue_draw()
        return True
    def after(self,*_):
        if self.painting is not None:
            with self.lock:
                self.display+=1
                self.ms[2].append(round((now()-self.painting)*1000,2))
                self.painting=None
    def draw(self,win,c):
        W,H=win.get_size()
        def rect(x,y,w,h,color):
            c.set_source_rgb(*color)
            c.rectangle(x,y,w,h)
            c.fill()
        def text(x,y,s,size=15,color=(.94,.97,1)):
            c.set_source_rgb(*color)
            c.set_font_size(size)
            c.move_to(x,y)
            c.show_text(s)
        c.select_font_face("Noto Sans CJK SC",0,1)
        rect(0,0,W,H,(.025,.045,.07))
        frame=self.frame
        if not frame or now()-frame[0]>=.65:
            self.last=None
            text(30,60,"等待新画面…",22)
            return False
        stamp,p,w,h,people=frame
        if stamp!=self.last:self.painting=stamp
        self.last=stamp
        side=224 if self.ai else 0
        s=min((W-side)/w,(H-42)/h)
        X,Y=(W-side-s*w)/2,42+(H-42-s*h)/2
        pix=GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(p),GdkPixbuf.Colorspace.RGB,False,8,w,h,(w*3+3)&~3)
        c.save()
        c.translate(X,Y)
        c.scale(s,s)
        Gdk.cairo_set_source_pixbuf(c,pix,0,0)
        c.get_source().set_filter(cairo.FILTER_BILINEAR)
        c.paint()
        c.restore()
        if not self.ai:return True
        text(12,26,"R5A   人数 %d     FPS   解码 %.1f    检测 %.1f    显示 %.1f"% (len(people),*self.rates),17)
        text(W-407,26,"NPU    0  %d%%      1  %d%%      2  %d%%"%tuple(self.npu),16,(.32,.91,.85))
        palette=[(.3,1,.7),(1,.76,.26),(.25,.84,1),(1,.5,.8),(.72,.69,1)]
        ids=sorted(people)
        page=int(now()/4)%max(1,math.ceil(len(ids)/5))
        used=[]
        for i in ids:
            a,b,r,d,_=people[i]
            x,y=X+s*a,Y+s*b
            color=palette[i%5]
            c.rectangle(x,y,s*(r-a),s*(d-b))
            c.set_source_rgb(*color)
            c.set_line_width(2)
            c.stroke()
            label="人 #"+str(i)
            width=round(c.text_extents(label).width)+17
            lx=min(x,W-side-width)
            ly=max(42,y-21)
            while ly>63 and any(abs(ly-v)<21 and abs(lx-u)<width for u,v in used):ly-=21
            used.append((lx,ly))
            rect(lx,ly,width,21,color)
            text(lx+4,ly+16,label,14,(0,.03,.05))
        tagged=False
        for j,i in enumerate(ids[5*page:5*page+5]):
            x,y=W-side+5,44+109*j
            color=palette[i%5]
            rect(x,y,214,105,(.075,.11,.16))
            a=self.attr.get(i)
            valid=a and 0<=stamp-a[0]<8
            text(x+8,y+20,"行人 #%d    "%i+("%.1f 秒前"%(stamp-a[0]) if valid else "识别中"),16,color)
            if valid:
                tagged=True
                for k,line in enumerate(a[1]):text(x+8,y+40+k*19,line,14)
        self.boxed+=bool(ids)
        self.tagged+=tagged
        if not ids:text(W-side+15,75,"未检测到行人",18)
        return False

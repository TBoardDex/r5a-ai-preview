"""Two independent visual contexts. At most one candidate per track."""
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

class Scheduler:
    def __init__(self):
        self.lock=Lock()
        self.seen={}
        self.pending={}
        self.last={}
        self.burst=0
        self.pause=0

    def offer(self,stamp,p,stride,people,active):
        with self.lock:
            for cache in (self.seen,self.last):
                for k in list(cache):
                    if k not in active:
                        del cache[k]
            for k,b in people.items():
                n,first=self.seen.get(k,(0,stamp))
                self.seen[k]=(n+1,first)
                if n>=1 and k not in self.last:
                    self.pending[k]=(stamp,p,stride,b)
            # Bound memory even when many tracks are created simultaneously.
            if len(self.pending)>16:
                self.pending=dict(list(self.pending.items())[:16])
            self.frame=(stamp,p,stride,people)

    frame=None
    def take(self,now):
        with self.lock:
            if not self.frame: return
            stamp,p,stride,people=self.frame
            self.pending={k:v for k,v in self.pending.items()
                          if now-v[0]<.9 and k in self.seen}
            old=[k for k in people if k in self.last and self.last[k]<stamp and now-stamp<.9]
            if self.pending and (not old or self.burst<3):
                k=min(self.pending,key=lambda k:self.seen[k][1])
                job=self.pending.pop(k)
                self.burst+=1
            elif old:
                k=min(old,key=self.last.get)
                job=(stamp,p,stride,people[k])
                self.burst=0
            else: return
            self.last[k]=job[0]
            return k,job

def run(stop,clock,queue,vis,second,encode,emit):
    with ThreadPoolExecutor(max_workers=1) as pool:
        while not stop.is_set():
            item=queue.take(clock())
            if not item:
                stop.wait(.005)
                continue
            i,(stamp,p,stride,box)=item
            x,y,r,b,_=box
            h=b-y
            head={"head":(y,max(1,int(.32*h))),"body":(y,h)}
            clothes={"upper":(y+int(.2*h),int(.38*h)),"lower":(y+int(.55*h),int(.45*h))}
            future=pool.submit(encode,second,p,stride,x,r,clothes)
            result=encode(vis,p,stride,x,r,head)
            result.update(future.result())
            emit(id=i,box=box,attrs=result,ms=round((clock()-stamp)*1000,2))
            # Reserve headroom between refreshes, wake early for unseen tracks.
            until=clock()+queue.pause
            while clock()<until and not stop.is_set():
                with queue.lock:
                    if queue.pending: break
                stop.wait(.01)

import argparse, ctypes as C, json, math, statistics, time
from pathlib import Path
from array import array
import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf as G

base = Path(__file__).resolve().parent
lib = C.CDLL(str(base/"bridge.so"))
vocab = json.loads((base/"tokenizer.json").read_text())["model"]["vocab"]
colors = "red orange yellow green blue purple pink white gray black brown".split()
cases = {
    "upper": (None,None,"a person wearing a {} jacket",colors),
    "lower": (None,None,"a person wearing {} pants",colors),
    "glasses": (None,None, "a person wearing {}", ["glasses","no glasses"]),
    "hat": (None,None, "a person wearing {}", ["a hat","no hat"]),
    "style": (None,None,"a person wearing {}",["a short sleeve shirt","a long sleeve jacket","a suit","a dress"]),
    "backpack": (None,None,"a pedestrian {}",["carrying a backpack","without a backpack"]),
    "mask": (None,None,"a person with {}",["a medical face mask","an uncovered mouth"]),
}

def encode(text):
    # Controlled English vocabulary only. Fail if any word requires BPE.
    ids = [49406]+[vocab[w+"</w>"] for w in text.split()]+[49407]
    return array("i",ids+[0]*(77-len(ids)))

def run(model, inputs):
    if lib.start(bytes(base/(model+".rknn"))):
        raise RuntimeError(model)
    vectors, times = [], []
    try:
        for x in inputs:
            y = (C.c_float*512)()
            t = time.perf_counter()
            if lib.infer(C.c_void_p(x.buffer_info()[0]),len(x)*x.itemsize,y):
                raise RuntimeError("inference failed")
            times.append(round((time.perf_counter()-t)*1000,2))
            norm = math.hypot(*y)
            if not math.isfinite(norm) or not norm:
                raise ValueError("invalid embedding")
            vectors.append([v/norm for v in y])
    finally:
        lib.stop()
    return vectors,times

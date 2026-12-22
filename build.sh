#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c assets.sha256
for plugin in rtspsrc rtph264depay h264parse mppvideodec videoscale videoconvert appsink; do
    gst-inspect-1.0 "$plugin" >/dev/null
done
gcc -O2 -shared -fPIC bridge.c -lrknnrt -o bridge.so
cd live
gcc -O3 -shared -fPIC -I.. -DCORE_MASK=RKNN_NPU_CORE_0 detect.c -lrknnrt -lm -o detect0.so
gcc -O3 -shared -fPIC attr.c -lrknnrt -o attr.so
gcc -O3 -shared -fPIC -DCORE_MASK=RKNN_NPU_CORE_1 attr.c -lrknnrt -o attr1.so
python3 -m py_compile *.py ../demo.py
python3 -c 'import panel_screen,sys; sys.path.insert(0,".."); import demo,ctypes; print(list(demo.cases)); assert len(demo.cases)==7; det=ctypes.CDLL("./detect0.so"); assert det.init_det()==0; det.end_det()'
echo 'R5A build OK'

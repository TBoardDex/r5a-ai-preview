#!/bin/bash
set -eu
cd "$(dirname "$0")"
[[ $(uname -m) == aarch64 ]] || { echo 'Requires ARM64 R5A'; exit 1; }
for cmd in python3 openssl ip taskset ss systemctl gst-inspect-1.0 sha256sum; do command -v "$cmd" >/dev/null || { echo "Missing: $cmd"; exit 1; }; done
for el in rtspsrc rtph264depay h264parse mppvideodec videoscale videoconvert appsink; do
 gst-inspect-1.0 "$el" >/dev/null 2>&1 || { echo "Missing GStreamer plugin: $el"; exit 1; }
done
for p in /dev/mpp_service /sys/kernel/debug/rknpu/load /proc/mpp_service/load_interval /proc/mpp_service/load; do
 [[ -r $p ]] || { echo "Missing board interface: $p"; exit 1; }
done
sha256sum -c models.sha256
cd live
/usr/bin/python3 - <<'PY'
import sys,ctypes as c
assert sys.version_info >= (3,12),'Python >=3.12 required'
sys.path.insert(0,'..')
import demo,panel_screen,gi
gi.require_version('Gst','1.0')
from gi.repository import Gst
for lib in ('attr.so','attr1.so','detect0.so'):
 c.CDLL('./'+lib)
print('Runtime OK')
PY

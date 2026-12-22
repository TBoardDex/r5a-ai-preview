#!/bin/bash
set -Eeuo pipefail
cd "$(dirname "$0")"
umask 077
[[ $EUID == 0 ]] || { echo 'Run sudo bash install.sh'; exit 1; }
name=r5a-ai-preview
port=8443
bind=0.0.0.0
if [[ ${1:-} == --test ]]; then
 name=r5a-ai-preview-test; port=18443; bind=127.0.0.1; shift
fi
base=/opt/$name
unit=/etc/systemd/system/$name.service
ip=${1:-$(ip -4 route get 192.0.2.1 2>/dev/null | awk '{for(i=1;i<NF;i++)if($i=="src"){print $(i+1);exit}}' || true)}
if [[ -z $ip ]]; then ip=$(ip -o -4 addr show scope global|awk 'NR==1{split($4,a,"/");print a[1]}'); fi
ip -o -4 addr show | awk '{split($4,a,"/");print a[1]}' | grep -Fxq "$ip" || { echo 'Supply the board IPv4 address: bash install.sh IP'; exit 1; }
[[ ! -e $base && ! -e $unit ]] || { echo "Existing installation: $base. No changes made."; exit 1; }
[[ -z $(ss -H -lnt "sport = :$port") ]] || { echo "Port $port busy. Existing service preserved."; exit 1; }
if [[ -f MANIFEST.sha256 ]]; then sha256sum --quiet -c MANIFEST.sha256; fi
bash check.sh
mkdir -m700 "$base"
rollback(){
 echo 'Installation failed. Rolling back new service.' >&2
 systemctl disable --now "$name" >/dev/null 2>&1 || true
 rm -f "$unit"
 systemctl daemon-reload || true
 mv "$base" "$base.failed-$(date +%s)"
}
trap rollback ERR
mkdir "$base/live"
cp demo.py bridge.so textual.rknn visual.rknn tokenizer.json VERSION models.sha256 check.sh setup.sh uninstall.sh "$base/"
cp live/{panel.py,panel_screen.py,worker.py,fast.py,detect0.so,attr.so,attr1.so,person.rknn,index.html} "$base/live/"
cd "$base"
export R5A_PORT="$port"
sh setup.sh "$ip"
cat > "$unit" <<EOF
[Unit]
Description=TBoard R5A AI camera preview
After=network.target
[Service]
WorkingDirectory=$base/live
Environment=R5A_PORT=$port
Environment=R5A_BIND=$bind
ExecStart=/usr/bin/python3 $base/live/panel.py
Restart=on-failure
RestartSec=5
LimitCORE=0
UMask=0077
NoNewPrivileges=true
[Install]
WantedBy=multi-user.target
EOF
chmod 644 "$unit"
systemctl daemon-reload
systemctl start "$name"
python3 - "$port" <<'PY'
import http.client,ssl,time,sys,json,pathlib
ctx=ssl.create_default_context(cafile="live/cert.pem")
ctx.check_hostname=False
for attempt in range(24):
 try:
  c=http.client.HTTPSConnection('127.0.0.1',int(sys.argv[1]),timeout=2,context=ctx)
  c.request('POST','/state','{}',{'X-Panel':pathlib.Path('live/access').read_text().strip()})
  assert 'channels' in json.loads(c.getresponse().read())
  break
 except Exception:
  if attempt==23:raise
  time.sleep(.5)
PY
if [[ $name == r5a-ai-preview ]]; then systemctl enable "$name"; fi
trap - ERR
echo "Ready. Read your private access code: sudo cat $base/live/access"

#!/bin/bash
set -eu
name=r5a-ai-preview
if [[ ${1:-} == --test ]];then name=r5a-ai-preview-test;fi
base=/opt/$name
unit=/etc/systemd/system/$name.service
[[ $EUID == 0 && -f $unit && -f $base/VERSION && ! -L $base ]] || exit 1
grep -Fxq "ExecStart=/usr/bin/python3 $base/live/panel.py" "$unit" || exit 1
systemctl disable --now "$name"
rm "$unit"
systemctl daemon-reload
mv "$base" "$base.backup-$(date +%s)"
echo 'Removed service. Previous installation retained as a private backup in /opt.'

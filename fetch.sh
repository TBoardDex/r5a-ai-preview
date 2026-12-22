#!/bin/sh
set -eu
cd "$(dirname "$0")"
hf=https://huggingface.co
clip=$hf/immich-app/ViT-B-32__openai/resolve/a857c8de2c07bbcfa6646adfcf31b798845afa1e
get() {
    hash=$(awk -v p="$1" '$2==p{print $1}' assets.sha256)
    if echo "$hash  $1" | sha256sum -c - 2>/dev/null; then return; fi
    curl -fL --proto '=https' --proto-redir '=https' --retry 3 -o "$1.part" "$2"
    echo "$hash  $1.part" | sha256sum -c -
    mv "$1.part" "$1"
}
get rknn_api.h https://raw.githubusercontent.com/airockchip/rknn-toolkit2/2c723177a94fac65cbc036d722907ddbc91980cf/rknpu2/runtime/Linux/librknn_api/include/rknn_api.h
get live/person.rknn "$hf/RKNNAI/RK3588-CNN-yolov8n/resolve/5d57505a54edb67997caef03a5273c61081ca6ed/yolov8n-640x640-w8a8-1/yolov8n.rknn"
get tokenizer.json "$clip/textual/tokenizer.json"
get textual.rknn "$clip/textual/rknpu/rk3588/model.rknn"
get visual.rknn "$clip/visual/rknpu/rk3588/model.rknn"
sha256sum -c assets.sha256

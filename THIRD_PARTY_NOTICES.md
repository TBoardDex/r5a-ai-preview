## Third-party assets / 第三方资源

Review the upstream terms before downloading or deploying. Source control excludes third-party weights and RKNN headers. The local offline kit includes the pinned weights and tokenizer. The fetch script retrieves pinned files from the original publishers and checks SHA-256. Keep the same layout for offline installation.

- [RKNNAI RK3588 YOLOv8n](https://huggingface.co/RKNNAI/RK3588-CNN-yolov8n/tree/5d57505a54edb67997caef03a5273c61081ca6ed) — person detection, see upstream LICENSE.
- [Immich OpenAI CLIP ViT-B/32](https://huggingface.co/immich-app/ViT-B-32__openai/tree/a857c8de2c07bbcfa6646adfcf31b798845afa1e) — paired image/text encoders and tokenizer.
- [Rockchip RKNN Toolkit2](https://github.com/airockchip/rknn-toolkit2/tree/2c723177a94fac65cbc036d722907ddbc91980cf) — rknn_api.h. Use the board vendor's matching runtime and drivers.

请在下载和使用前阅读上述上游项目的许可条款。仅在隔离的可信测试网使用。示例需高权限运行，使用共享访问码，勿暴露到公网。不要提交生成的密钥、访问码或视频。

See licenses/ for the upstream notices. The detector is marked AGPL-3.0 by RKNNAI. OpenAI CLIP's MIT notice covers the upstream CLIP project. The Immich RKNN conversion has no explicit license field in its pinned model card. Do not assume the MIT grant covers that conversion. Confirm redistribution terms and corresponding source obligations before publishing model bundles. The RKNN SDK and drivers remain subject to Rockchip terms. No SDK header, system runtime, SDK driver, key or camera recording is shipped in the offline archive.

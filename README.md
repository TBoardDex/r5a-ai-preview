# TBoard R5A AI Preview

[中文安装指南](README_CN.md) · [Tutorial](https://docs.tboard.org/projects/r5a-ai-preview/) · [Third-party notices](THIRD_PARTY_NOTICES.md)

Two H.264 RTSP feeds, MPP decoding, RKNN person boxes, clothing and accessory estimates, bilingual web monitoring and HDMI mirroring. Trusted test LAN only. This single-admin demo runs with elevated privileges. Keep the service off the public Internet.

## Install from the offline kit

Use the R5A Debian 13 GNOME ARM64 image with the system Python 3.12+, GI, GTK3, Cairo, systemd, OpenSSL, iproute2, GStreamer, Rockchip MPP and RKNN runtime and drivers already installed. See the [board prerequisites](https://docs.tboard.org/projects/r5a-ai-preview/build/). The offline archive supplies application code, three models, tokenizer and four ARM64 libraries. Verify checksums in a clean directory.

```sh
grep offline-arm64 SHA256SUMS | sha256sum -c -
tar xzf r5a-ai-preview-offline-arm64-v1.0.0.tar.gz
cd r5a-ai-preview
sudo bash install.sh
```

Optionally pass the board IPv4 as the first argument. Verify the certificate fingerprint on the board, open the printed HTTPS URL and run sudo cat /opt/r5a-ai-preview/live/access to read the local access code. Add cameras using discovery or manual IPv4 and credentials. Default path /Streaming/Channels/101, TCP 554. HDMI expects UID 1000, wayland-0.

The installer enables r5a-ai-preview at boot. Reconnect cameras after a restart. Credentials live only in memory. Existing installations or busy port 8443 stop installation. Check sudo journalctl -u r5a-ai-preview -n 40. To uninstall, run sudo bash /opt/r5a-ai-preview/uninstall.sh. Protect the resulting private backup under /opt.

## Build from Git

After reviewing upstream terms and installing compiler dependencies, run sh fetch.sh, sh build.sh and sudo bash install.sh from the repository root. See assets.sha256 for the exact offline paths including the build-only SDK header. Run python3 package.py to create local source, model and offline archives plus checksums in ../r5a-releases. Check third-party terms before redistribution.

# TBoard R5A 双路 AI 预览

[English](README.md) · [使用教程](https://docs.tboard.cn/projects/r5a-ai-preview/) · [第三方资源](THIRD_PARTY_NOTICES.md)

用于可信局域网的单管理员演示。支持两路 RTSP H.264 视频、MPP 解码、行人检测与跟踪、穿着和物品标签、网页资源监控和 HDMI 同步。属性仅供参考。请勿开放到公网。

## 离线安装

目标为 TBoard R5A RK3588S Debian 13 GNOME arm64。系统需预装 Python 3.12+、GI、GTK3、Cairo、GStreamer、Rockchip MPP、librknnrt、NPU 驱动、systemd、OpenSSL 和 iproute2，参见[环境要求](https://docs.tboard.cn/projects/r5a-ai-preview/build/)。离线包包含三份 RKNN、词表、源码和四个板端动态库。无需安装编译器或访问外网。

把离线包与 SHA256SUMS 放在板上同一个目录。在空目录解压，核对发行方提供的校验值。

```bash
grep 'offline-arm64' SHA256SUMS | sha256sum -c -
tar xzf r5a-ai-preview-offline-arm64-v1.0.0.tar.gz
cd r5a-ai-preview
sudo bash install.sh
```

安装脚本自动选择板卡 IP。多网卡时可改用 sudo bash install.sh 192.168.1.50，替换成板卡实际地址。根据输出核对自签名证书指纹，访问 HTTPS 8443。用 sudo cat /opt/r5a-ai-preview/live/access 查看随机访问码。点击接入摄像头，勾选设备或输入 IP、账号和密码。默认路径 /Streaming/Channels/101，端口 554。登录框和页面右上角可切换语言。

服务 r5a-ai-preview 开机自启，摄像头密码仅在内存中，服务重启后需重新接入。HDMI 要求 UID 1000 的 Wayland 会话 wayland-0。已有 8443 服务或安装目录时脚本安全退出。请勿覆盖正在工作的旧版本。

```bash
sudo systemctl status r5a-ai-preview
sudo journalctl -u r5a-ai-preview -n 40
sudo systemctl restart r5a-ai-preview
sudo bash /opt/r5a-ai-preview/uninstall.sh
```

最后一条仅用于卸载。卸载后原目录改名保留在 /opt 下，含访问码和证书，请妥善管理。

## 源码构建

在独立仓库根目录，先阅读第三方条款，按环境要求安装编译依赖，依次运行 sh fetch.sh、sh build.sh 和 sudo bash install.sh。fetch.sh 需联网，也可离线按 assets.sha256 列出的路径放齐模型、词表和头文件。运行 python3 package.py 在仓库同级 r5a-releases 生成三个压缩包及校验表。源码版需要 RKNN 头文件，预编译离线版无需该文件。

# <img src="framecap.svg" width="34" alt=""> Framecap

**在 Linux 桌面上框选一块区域，录成 MP4 视频或 GIF 动图。** 拖动透明选框对准要演示的内容，按 `Ctrl+Alt+R` 立即开录。框内可以照常点击、滚动和输入，成片只保留框内画面。

[下载 v0.1 安装包](https://github.com/Huanfiy/framecap/releases/download/v0.1/framecap_0.1_all.deb) · [适配范围](#适配范围) · [所有版本](https://github.com/Huanfiy/framecap/releases)

![Framecap 实际操作：用滚轮调整选区，选择 GIF，录制行星运动，停止并复制文件](docs/demo.gif)

## 适配范围

v0.1 面向 **Ubuntu 24.04 LTS 上的 GNOME X11 会话**。已在 x86-64、GNOME 46、单显示器、100% 缩放下验证。

| 环境 | 支持情况 |
| --- | --- |
| Ubuntu 24.04 · GNOME · X11 | 支持。通过 Mutter 和 PipeWire 录制选区 |
| Wayland 或其他桌面环境 | v0.1 暂不支持 |
| 多显示器、分数缩放、其他发行版或 CPU 架构 | 未验证，选区和成片范围可能不一致 |

用 `echo "$XDG_SESSION_TYPE"` 检查当前会话。如果输出 `wayland`，可在 Ubuntu 登录界面选择用户，点击齿轮，选择 **Ubuntu on Xorg** 后登录。

## 安装

下载上方的 `.deb`，在下载目录打开终端，运行以下命令。APT 会一并安装缺少的系统依赖。

```bash
sudo apt install ./framecap_0.1_all.deb
```

从应用菜单打开 **Framecap**，或在终端运行 `framecap`。卸载用 `sudo apt remove framecap`，已保存的录像会保留。

## 录一段演示

1. **框选**　拖动工具栏移动选框，拖边缘或角标调整大小。在工具栏上滚动鼠标可等比缩放，左侧显示实际输出尺寸。
2. **选格式**　点击工具栏的格式菜单。录操作步骤用 MP4 10 帧/秒，录滚动或动画用 MP4 30 帧/秒，制作短小的循环演示用 GIF 10 帧/秒。
3. **录制**　点「录制」或按 `Ctrl+Alt+R`，青色角标变红，选区锁定。两种格式都包含鼠标指针，均为静音。
4. **分享**　再按一次快捷键或点「停止」即可自动保存。点「复制文件」粘贴到支持文件的应用，或点「打开目录」查看成片。

文件保存在系统视频目录下的 `Framecap/`，通常是 `~/Videos/Framecap/`。下次启动会恢复上次的选区和录制选项。

如果快捷键被 Peek 等应用占用，请退出占用快捷键的应用并重启 Framecap。也可以直接使用工具栏按钮。

## 许可证

[MIT License](LICENSE) © 2026 Huanfly

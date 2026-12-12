# Framecap

轻量的 Linux 区域录屏工具。把透明选框拖到目标位置，点「录制」立即开始，再按一次就能拿到 MP4 或 GIF。

## 使用

在应用菜单搜索 **Framecap**，或在仓库内运行 `./framecap`。支持 GNOME X11、单屏、100% 缩放。如果 Peek 占用了同一快捷键，先退出 Peek，再打开 Framecap。

- 拖半透明工具栏移动选框，拖边缘或角标调整大小。左侧数字是实际输出像素。
- 待机时四角呈青色，约 3 秒呼吸一次。录制时切换为珊瑚红，每 1.2 秒轻闪一次。角标始终位于选区外，录制范围保持固定。
- 鼠标放在工具栏上，滚轮向上放大、向下缩小，每格约 5%，保持宽高比和上沿位置。选区内的点击和滚轮直接传到下方应用。
- 点击格式菜单，选择「MP4 视频 · 10 帧/秒」「MP4 视频 · 30 帧/秒」或「GIF 动图 · 10 帧/秒」。首次启动为 960 × 540、MP4、10 帧/秒。GIF 循环播放。两种格式都录鼠标、静音。
- 按 `Ctrl+Alt+R` 或点「录制」立即开始。录制中选框锁定。再次按快捷键、点「停止」或关闭窗口都会结束录制并保存。
- 文件自动保存在系统视频目录的 `Framecap/` 下，通常是 `~/Videos/Framecap/`。点「复制文件」后可粘贴到支持文件的应用，或点「打开目录」查看成片。小窗口下按钮简写为「复制」和「目录」。
- 正常关闭时记住位置、大小与录制选项。配置文件位于 `~/.config/framecap/settings.json`，遵循 `XDG_CONFIG_HOME`。

## 安装

Ubuntu 24.04 直接用系统包。在仓库根目录执行以下命令即可安装依赖和当前用户的应用菜单入口。启动器引用此目录，移动仓库后需重新生成。

```sh
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-keybinder-3.0 \
  gir1.2-gstreamer-1.0 gstreamer1.0-pipewire gstreamer1.0-plugins-base ffmpeg desktop-file-utils
desktop-file-install --dir="${XDG_DATA_HOME:-$HOME/.local/share}/applications" \
  --set-key=Exec --set-value="$PWD/framecap" \
  --set-key=Icon --set-value="$PWD/framecap.svg" local.framecap.Framecap.desktop
```

## 界面

```text
  ⠿   960 × 540           MP4 ▾   ● 录制   ×
 ┌─                                       ─┐

                可操作的选区

 └─                                       ─┘

  录制中       ● 00:08              ■ 停止
  960 × 540   打开目录   复制文件   MP4 ▾   ● 录制
```

## 实现方案

`framecap` 管理 GTK 3 窗口、快捷键和设置。`screencast.py` 接收 GNOME 选区画面，`capture.py` 管理 FFmpeg 编码与保存。`style.css` 定义工具栏和菜单样式。

**窗口**　用 `Gtk.Application` 保持单实例。无装饰 RGBA 窗口置顶，通过 X Shape 裁掉窗口中央，边缘保留 6 像素的透明拖动区。工具栏背景单独设置透明度。内框坐标取自 X11 根窗口，宽高对齐偶数，尺寸标签和采集共用同一个矩形。全局快捷键由 Keybinder 3 注册，遇到 Peek 占用时提示，录制按钮仍然可用。

**采集**　用 GNOME Mutter 的 `RecordArea` 获取合成后的选区画面。GStreamer 从 PipeWire 接收画面，按目标帧率向 FFmpeg 输送原始像素。静止时重复末帧以保持时长。两种格式共用这条路径，避开 `x11grab` 在桌面重绘期间偶发的单帧背景泄漏。依赖当前 GNOME 会话的 `org.gnome.Mutter.ScreenCast` 服务。

| 格式 | FFmpeg 输出 | 取舍 |
| --- | --- | --- |
| MP4 视频 | `libx264`、`veryfast`、`zerolatency`、CRF 20、`yuv420p` | 用于日常演示和较大选区。只维护一种视频编码路径。 |
| GIF 动图 | `palettegen=stats_mode=single` 搭配 `paletteuse=new=1:dither=bayer`，`-loop 0` | 直接逐帧生成，不缓存整段视频或落地中间 MP4。适合小范围短动图。 |

**反馈**　按下录制立即切换为可停止状态。异步读取 FFmpeg 的 `-progress pipe:1`，第一个 `frame > 0` 后按媒体时间显示计时。停止或关闭时结束采集流，FFmpeg 读到管道结束后封装成片。

**文件**　先写同目录的隐藏临时文件，成功后按录制时间命名，重名加序号。失败时清理本次临时文件，并用中文提示原因。复制文件提供 `text/uri-list` 和 `x-special/gnome-copied-files`。设置存入 XDG 配置目录下的 `framecap/settings.json`。

## 回归检查

1. **选框**　检查拖动、边角缩放、工具栏滚轮缩放、透明区点击与滚轮穿透。启停时四角同步切换颜色和节奏，录制中滚动工具栏不改变选区。
2. **跑通两种输出**　用带时间标记的合成画面分别录制约 10 秒。MP4 在 1920 × 1080 下测 10 和 30 帧/秒，GIF 在 960 × 540 下测 10 帧/秒。用 `ffprobe` 核对尺寸、格式和时长，完整解码，检查 GIF 循环播放。
3. **验证日常流程**　从其他窗口用快捷键启停，连续录三次，验证复制文件、打开目录、重开恢复选区。关闭时无残留录制进程，测试素材与配置使用临时目录。
4. **检查闪烁**　在真实 GNOME 会话中，用浅色背景托住持续重绘的深色测试窗口，在下半部显示动态时间标记。录制 MP4 和 GIF，逐帧检查上半部固定区域是否混入背景色块。同时检查静止画面录制时长。

首帧画面距按下录制不超过 300 ms，成片时长与按下录制到停止的间隔相差不超过 300 ms。动态画面无连续 0.5 秒以上的冻结。四角标记齐全，成片不含工具栏和边框。

## 许可证

[MIT License](LICENSE) © 2026 Huanfly

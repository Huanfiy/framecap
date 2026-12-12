"""从 GNOME 合成器取得完整的选区画面，按固定帧率送给 FFmpeg。"""
import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gio, GLib, Gst

Gst.init(None)
MUTTER = "org.gnome.Mutter.ScreenCast"
ROOT = "/org/gnome/Mutter/ScreenCast"


class AreaStream:
    def __init__(self, rect, fps, pipe):
        self.pipe = pipe
        self.fps = fps
        self.width, self.height = rect[2:]
        self.error = ""
        self.session = self.subscription = self.pipeline = None
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            self.session, = self._call("CreateSession", GLib.Variant("(a{sv})", ({},)))
            options = {"is-recording": GLib.Variant("b", True),
                       "cursor-mode": GLib.Variant("u", 1)}  # 将鼠标合入画面
            stream, = self._call("RecordArea", GLib.Variant("(iiiia{sv})", (*rect, options)))
            self.subscription = self.bus.signal_subscribe(
                MUTTER, MUTTER + ".Stream", "PipeWireStreamAdded", stream, None,
                Gio.DBusSignalFlags.NONE, self._ready)
            self._call("Start")
        except GLib.Error as exc:
            self.close(exc.message)

    def _call(self, method, params=None):
        interface = MUTTER + ".Session" if self.session else MUTTER
        return self.bus.call_sync(MUTTER, self.session or ROOT, interface, method, params,
                                  None, Gio.DBusCallFlags.NONE, 2000, None).unpack()

    def _ready(self, bus, sender, path, interface, signal, params):
        node, = params.unpack()
        # rawvideo 没有帧头，像素布局与尺寸必须和 FFmpeg 的输入参数一致。
        # 等 1.5 帧再补静态画面，避免与正常到达的新帧抢同一时间点。
        try:
            self.pipeline = Gst.parse_launch(
                f"pipewiresrc path={node} do-timestamp=true resend-last=true "
                f"keepalive-time={1500 // self.fps} ! "
                f"video/x-raw,format=BGRx,width={self.width},height={self.height},"
                f"max-framerate={self.fps}/1 ! "
                f"videorate ! video/x-raw,framerate={self.fps}/1 ! "
                f"fdsink fd={self.pipe.fileno()} sync=false")
            messages = self.pipeline.get_bus()
            messages.add_signal_watch()
            messages.connect("message", self._message)
            self.pipeline.set_state(Gst.State.PLAYING)
        except GLib.Error as exc:
            self.close(exc.message)

    def _message(self, bus, message):
        if message.type == Gst.MessageType.ERROR:
            self.close(message.parse_error()[0].message)
        elif message.type == Gst.MessageType.EOS:
            self.close()

    def stop(self):
        if not self.pipeline or not self.pipeline.send_event(Gst.Event.new_eos()):
            self.close()

    def close(self, error=""):
        if self.pipe.closed:
            return
        self.error = error
        if self.subscription:
            self.bus.signal_unsubscribe(self.subscription)
        if self.pipeline:
            self.pipeline.get_bus().remove_signal_watch()
            self.pipeline.set_state(Gst.State.NULL)
            self.pipeline = None
        self.pipe.close()  # FFmpeg 读到 EOF 后封装最后一帧并退出。
        if self.session:
            try:
                self._call("Stop")
            except GLib.Error:
                pass  # GNOME 也可以先结束会话。

import subprocess
import time

from gi.repository import Gio, GLib


def call(bus, name, path, interface, method, signature=None, values=()):
    args = GLib.Variant(signature, values) if signature else None
    return bus.call_sync(
        name, path, interface, method, args, None, Gio.DBusCallFlags.NONE, 1000, None
    ).unpack()


def open_cloudflare_window(bus, process):
    watcher = "org.kde.StatusNotifierWatcher"
    notifier = "org.kde.StatusNotifierItem"
    menu = "com.canonical.dbusmenu"
    deadline = time.monotonic() + 12
    while process.poll() is None and time.monotonic() < deadline:
        items, = call(bus, watcher, "/StatusNotifierWatcher",
                      "org.freedesktop.DBus.Properties", "Get",
                      "(ss)", (watcher, "RegisteredStatusNotifierItems"))
        for item in items:
            name, _, path = item.partition("/")
            if not path:
                continue
            try:
                pid, = call(bus, "org.freedesktop.DBus", "/org/freedesktop/DBus",
                            "org.freedesktop.DBus", "GetConnectionUnixProcessID",
                            "(s)", (name,))
                if pid != process.pid:
                    continue
                menu_path, = call(bus, name, "/" + path,
                                  "org.freedesktop.DBus.Properties", "Get",
                                  "(ss)", (notifier, "Menu"))
                _, (_, _, entries) = call(bus, name, menu_path, menu, "GetLayout",
                                          "(iias)", (0, 1, ["label"]))
                for entry, properties, _ in entries:
                    if properties.get("label") == "Open Main Window":
                        call(bus, name, menu_path, menu, "Event", "(isvu)",
                             (entry, "clicked", GLib.Variant("i", 0), 0))
                        return
            except GLib.Error:
                continue
        time.sleep(0.25)
    raise RuntimeError("No se pudo abrir la ventana de Cloudflare desde la bandeja.")


def main():
    process = subprocess.Popen(["/usr/bin/warp-taskbar"])
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    open_cloudflare_window(bus, process)
    return process.wait()


if __name__ == "__main__":
    raise SystemExit(main())

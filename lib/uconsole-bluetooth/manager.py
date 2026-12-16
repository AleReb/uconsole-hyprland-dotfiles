"""Local fixes for the installed Blueman 2.4.4; vendor files stay intact."""
from gettext import gettext as _
import logging
import runpy

from blueman.Constants import VERSION
from blueman.gui.manager.ManagerDeviceList import ManagerDeviceList
from blueman.gui.manager.ManagerDeviceMenu import ManagerDeviceMenu
from blueman.gui.manager.ManagerProgressbar import ManagerProgressbar
from gi.repository import GLib

original_connect = ManagerDeviceMenu.connect_service
original_unset = ManagerDeviceMenu.unset_op


def unset_op(self, device):
    # A cancelled operation and its late reply can both clear the same entry.
    if self.get_op(device) is not None:
        original_unset(self, device)


def search_func(self, model, column, key, tree_iter):
    # GTK supplies an iterator for the filtered model, not self.liststore.
    try:
        caption = model.get_value(tree_iter, self.ids["caption"])
        return key.casefold() not in (caption or "").casefold()
    except (TypeError, ValueError):
        return True


def connect_service(self, device, uuid=ManagerDeviceMenu.GENERIC_CONNECT):
    if self.get_op(device) is not None:
        return
    if device["Paired"]:
        original_connect(self, device, uuid)
        return

    self.set_op(device, _("Pairing…"))
    progress = ManagerProgressbar(self.Blueman, text=_("Pairing…"))
    state = {"done": False, "timer": None}

    def finish():
        if state["done"]:
            return False
        state["done"] = True
        if state["timer"] is not None:
            GLib.source_remove(state["timer"])
            state["timer"] = None
        progress.finalize()
        self.unset_op(device)
        return True

    def failed(error):
        if finish():
            self.Blueman.infobar_update(_("Pairing failed for:") + f" {device.display_name}: {error}")

    def paired():
        if finish():
            # Only trust the device the user explicitly selected and paired.
            device["Trusted"] = True
            original_connect(self, device, uuid)

    def cancel(_progress=None):
        if finish():
            device._call("CancelPairing", error_handler=lambda error: logging.info("CancelPairing: %s", error))

    def timeout():
        state["timer"] = None
        cancel()
        self.Blueman.infobar_update("El dispositivo no terminó de emparejarse. Activa su modo de emparejamiento y vuelve a intentarlo.")
        return False

    progress.connect("cancelled", cancel)
    progress.start()
    state["timer"] = GLib.timeout_add_seconds(60, timeout)
    device.pair(reply_handler=paired, error_handler=failed)


def apply_fixes():
    if VERSION == "2.4.4":
        ManagerDeviceMenu.unset_op = unset_op
        ManagerDeviceMenu.connect_service = connect_service
        ManagerDeviceList.search_func = search_func


if __name__ == "__main__":
    apply_fixes()
    runpy.run_path("/usr/bin/blueman-manager", run_name="__main__")

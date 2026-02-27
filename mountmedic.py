#!/usr/bin/env python3
import json
import subprocess
import threading
from datetime import datetime

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

def run_cmd(cmd, timeout=60):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout)
    return p.returncode, p.stdout.strip(), p.stderr.strip()

def run_pkexec(cmd, timeout=300):
    return run_cmd(["pkexec"] + cmd, timeout=timeout)

class MountMedic(Gtk.Window):
    def __init__(self):
        super().__init__(title="MountMedic")
        self.set_default_size(950, 550)

        self.store = Gtk.ListStore(str, str, str, str, str, str, str, int)
        self._busy = False

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        vbox.set_border_width(10)
        self.add(vbox)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        vbox.pack_start(toolbar, False, False, 0)

        self.btn_refresh = Gtk.Button(label="Refresh List")
        self.chk_all = Gtk.CheckButton(label="Show Internal Drives")
        self.chk_all.set_active(True)
        self.spinner = Gtk.Spinner()

        toolbar.pack_start(self.btn_refresh, False, False, 0)
        toolbar.pack_start(self.chk_all, False, False, 0)
        toolbar.pack_start(Gtk.Label(label=""), True, True, 0)
        toolbar.pack_start(self.spinner, False, False, 0)

        self.tree = Gtk.TreeView(model=self.store)
        for i, title in enumerate(["Path", "Status", "Size", "FS", "Label", "Mountpoint", "Read-Only"]):
            rend = Gtk.CellRendererText()
            col = Gtk.TreeViewColumn(title, rend, text=i)
            col.set_resizable(True)
            self.tree.append_column(col)

        scroll_tree = Gtk.ScrolledWindow()
        scroll_tree.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll_tree.add(self.tree)
        vbox.pack_start(scroll_tree, True, True, 0)

        action_box_mount = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        vbox.pack_start(action_box_mount, False, False, 0)

        self.btn_mount = Gtk.Button(label="Mount (Standard)")
        self.btn_mount_legacy = Gtk.Button(label="Force Mount (ntfs-3g)")
        self.btn_umount = Gtk.Button(label="Unmount")

        for b in [self.btn_mount, self.btn_mount_legacy, self.btn_umount]:
            action_box_mount.pack_start(b, False, False, 0)

        action_box_repair = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        vbox.pack_start(action_box_repair, False, False, 0)

        self.btn_check = Gtk.Button(label="Check (Safe)")
        self.btn_clear_dirty = Gtk.Button(label="Clear Dirty Bit (NTFS)")
        self.btn_fix = Gtk.Button(label="Repair FS")
        self.btn_hiber = Gtk.Button(label="Remove Hibernation (NTFS)")

        for b in [self.btn_check, self.btn_clear_dirty, self.btn_fix, self.btn_hiber]:
            action_box_repair.pack_start(b, False, False, 0)

        self.textbuf = Gtk.TextBuffer()
        self.textview = Gtk.TextView(buffer=self.textbuf)
        self.textview.set_editable(False)
        self.textview.set_monospace(True)
        scroll_log = Gtk.ScrolledWindow()
        scroll_log.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll_log.add(self.textview)
        vbox.pack_start(scroll_log, True, True, 0)

        self.btn_refresh.connect("clicked", lambda _: self.refresh())
        self.chk_all.connect("toggled", lambda _: self.refresh())
        self.btn_mount.connect("clicked", lambda _: self.do_action("MOUNT"))
        self.btn_mount_legacy.connect("clicked", lambda _: self.do_action("MOUNT_LEGACY"))
        self.btn_umount.connect("clicked", lambda _: self.do_action("UMOUNT"))
        self.btn_check.connect("clicked", lambda _: self.do_action("CHECK"))
        self.btn_clear_dirty.connect("clicked", lambda _: self.do_action("CLEAR_DIRTY"))
        self.btn_fix.connect("clicked", lambda _: self.do_action("FIX"))
        self.btn_hiber.connect("clicked", lambda _: self.do_action("HIBER"))

    def log(self, msg):
        ts = datetime.now().strftime("%H:%M:%S")
        GLib.idle_add(self._insert_log, f"[{ts}] {msg}\n")

    def _insert_log(self, text):
        it = self.textbuf.get_end_iter()
        self.textbuf.insert(it, text)
        mark = self.textbuf.create_mark(None, self.textbuf.get_end_iter(), False)
        self.textview.scroll_to_mark(mark, 0.0, True, 0.0, 1.0)
        return False

    def set_busy(self, busy):
        self._busy = busy
        if busy:
            self.spinner.start()
        else:
            self.spinner.stop()

        for b in [self.btn_refresh, self.chk_all, self.btn_mount, self.btn_mount_legacy,
                  self.btn_umount, self.btn_check, self.btn_clear_dirty, self.btn_fix,
                  self.btn_hiber, self.tree]:
            b.set_sensitive(not busy)

    def get_selected(self):
        sel = self.tree.get_selection()
        model, itr = sel.get_selected()
        if itr:
            return {
                "path": model.get_value(itr, 0),
                "fs": (model.get_value(itr, 3) or "").lower(),
                "mounted": bool(model.get_value(itr, 5))
            }
        return None

    def refresh(self):
        self.store.clear()
        show_all = self.chk_all.get_active()

        try:
            rc, out, _ = run_cmd(["lsblk", "-J", "-o", "PATH,SIZE,FSTYPE,LABEL,MOUNTPOINT,RO,RM,TYPE"])
            data = json.loads(out)
        except Exception as e:
            self.log(f"Failed to list drives: {e}")
            return

        def walk(nodes, parent_rm=False):
            for n in nodes:
                current_rm = n.get("rm", parent_rm)
                is_removable = current_rm in [True, 1, "1", "true"]

                is_part = n.get("type") == "part"
                is_raw_fs = n.get("type") == "disk" and n.get("fstype")

                if is_part or is_raw_fs:
                    if show_all or is_removable:
                        ro_str = "Yes" if n.get("ro") in [True, "1", 1, "true"] else "No"
                        mp = n.get("mountpoint") or ""
                        status_str = "🟢 Mounted" if mp else "⚪ Unmounted"

                        self.store.append([
                            n.get("path", ""), status_str, n.get("size", ""),
                            (n.get("fstype") or ""), (n.get("label") or ""),
                            mp, ro_str, 1 if is_removable else 0
                        ])
                if "children" in n:
                    walk(n["children"], current_rm)

        walk(data.get("blockdevices", []))
        self.log("Drive list refreshed.")

    def do_action(self, action):
        item = self.get_selected()
        if not item:
            self.log("Please select a partition first.")
            return

        dev, fs, is_mounted = item["path"], item["fs"], item["mounted"]

        if action in ["FIX", "CLEAR_DIRTY", "HIBER", "CHECK"] and not fs:
            self.log(f"No filesystem detected on {dev}.")
            return
        if action in ["FIX", "CLEAR_DIRTY", "HIBER"] and is_mounted:
            self.log(f"Cannot repair {dev} while mounted. Unmount it first.")
            return
        if action in ["HIBER", "CLEAR_DIRTY"] and fs != "ntfs":
            self.log(f"This action is specifically for NTFS drives. Your drive is {fs or 'unknown'}.")
            return
        if action == "MOUNT_LEGACY" and fs != "ntfs":
            self.log("Force Mount (ntfs-3g) is specifically designed for NTFS drives.")
            return

        self.set_busy(True)
        self.log(f"Starting {action} on {dev}...")

        def worker():
            if action == "MOUNT":
                rc, out, err = run_cmd(["udisksctl", "mount", "-b", dev])
            elif action == "MOUNT_LEGACY":
                dev_base = dev.split('/')[-1]
                mnt_point = f"/mnt/ntfs_{dev_base}"
                cmd = ["bash", "-c", f"mkdir -p {mnt_point} && mount -t ntfs-3g {dev} {mnt_point}"]
                rc, out, err = run_pkexec(cmd)
                if rc == 0:
                    out = f"Successfully forced mount at {mnt_point}"
            elif action == "UMOUNT":
                rc, out, err = run_cmd(["udisksctl", "unmount", "-b", dev])
                if rc != 0:
                    self.log("Standard unmount failed. Attempting root unmount...")
                    rc, out, err = run_pkexec(["umount", dev])
            elif action == "CHECK":
                cmd = ["ntfsfix", "-n", dev] if fs == "ntfs" else ["fsck", "-N", dev]
                rc, out, err = run_pkexec(cmd)
            elif action == "CLEAR_DIRTY":
                cmd = ["ntfsfix", "-d", dev]
                rc, out, err = run_pkexec(cmd)
            elif action == "FIX":
                cmd = ["ntfsfix", dev] if fs == "ntfs" else ["fsck", "-a", dev]
                rc, out, err = run_pkexec(cmd)
            elif action == "HIBER":
                cmd = ["bash", "-c", f"mkdir -p /mnt/tmp_ntfs && mount -t ntfs-3g -o remove_hiberfile {dev} /mnt/tmp_ntfs && umount /mnt/tmp_ntfs"]
                rc, out, err = run_pkexec(cmd)

            if out: self.log(out)
            if err: self.log(err)

            GLib.idle_add(self._finish_action)

        threading.Thread(target=worker, daemon=True).start()

    def _finish_action(self):
        self.set_busy(False)
        self.refresh()
        return False

if __name__ == "__main__":
    win = MountMedic()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()

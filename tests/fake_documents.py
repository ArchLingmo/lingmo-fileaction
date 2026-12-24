#!/usr/bin/python3
"""org.freedesktop.portal.FileTransfer for the isolated test bus: Qt 6.12 hands dragged
files over through it (the real one, xdg-document-portal, mounts a FUSE file system)."""
import dbus
import dbus.mainloop.glib
import dbus.service
from gi.repository import GLib
import os

NAME, PATH, IFACE = "org.freedesktop.portal.Documents", "/org/freedesktop/portal/documents", "org.freedesktop.portal.FileTransfer"


class Transfer(dbus.service.Object):
    files = {}

    @dbus.service.method(IFACE, in_signature="a{sv}", out_signature="s")
    def StartTransfer(self, options):
        key = "k%d" % (len(self.files) + 1)
        self.files[key] = []
        return key

    @dbus.service.method(IFACE, in_signature="saha{sv}")
    def AddFiles(self, key, fds, options):
        for fd in fds:
            n = fd.take()
            self.files[key].append(os.readlink("/proc/self/fd/%d" % n))
            os.close(n)

    @dbus.service.method(IFACE, in_signature="sa{sv}", out_signature="as")
    def RetrieveFiles(self, key, options):
        return self.files.get(key, [])


dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
bus = dbus.SessionBus()
name = dbus.service.BusName(NAME, bus)
Transfer(bus, PATH)
GLib.MainLoop().run()

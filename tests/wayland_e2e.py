"""The drag-and-tap gesture on Wayland, inside the nested KWin started by wayland-e2e.sh.

One process holds the fake-input connection from the button press to the drop (KWin
releases what a client holds when it goes away). The wheel answers on D-Bus and in the
daemon's log; the proof of each step is the file that comes out."""
import math
import os
import re
import socket
import struct
import subprocess
import sys
import time

OUT, BUILD, HERE = sys.argv[1], sys.argv[2], os.path.dirname(os.path.abspath(__file__))
SCALE, OUTPUTS = float(os.environ.get("E2E_SCALE", 1)), int(os.environ.get("E2E_OUTPUTS", 1))
W, H = 1600 * SCALE, 900 * SCALE  # one output, logical (KWin: --width is in pixels of scale 1)
KEYS = {"shift": 42, "ctrl": 29, "alt": 56, "r": 19, "esc": 1, "tab": 15, "a": 30, "2": 3}
results = []
XWAYLAND = os.environ.get("E2E_SOURCE_QPA") == "xcb"


class FakeInput:
    def __init__(self):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.s.connect(os.path.join(os.environ["XDG_RUNTIME_DIR"], os.environ["WAYLAND_DISPLAY"]))
        self.buf, self.nid = b"", 2  # ids are handed out in order
        self.send(1, 1, struct.pack("<I", 2))
        found = self.sync()
        name = found["org_kde_kwin_fake_input"]
        self.send(2, 0, struct.pack("<I", name) + self.string("org_kde_kwin_fake_input") + struct.pack("<II", 4, 4))
        self.nid = 4
        self.send(4, 0, self.string("wayland-e2e") + self.string("drag gesture test"))
        self.sync()

    @staticmethod
    def string(v):
        b = v.encode() + b"\0"
        return struct.pack("<I", len(b)) + b + b"\0" * (-len(b) % 4)

    def send(self, obj, op, payload=b""):
        self.s.sendall(struct.pack("<II", obj, ((8 + len(payload)) << 16) | op) + payload)

    def sync(self):
        self.nid += 1
        self.send(1, 0, struct.pack("<I", self.nid))
        found = {}
        while True:
            while len(self.buf) >= 8:
                obj, so = struct.unpack("<II", self.buf[:8])
                size, op = so >> 16, so & 0xFFFF
                if len(self.buf) < size:
                    break
                p, self.buf = self.buf[8:size], self.buf[size:]
                if obj == 1 and op == 0:
                    raise SystemExit("wayland error %r" % p)
                if obj == 2 and op == 0:
                    n = struct.unpack("<I", p[4:8])[0]
                    found[p[8:8 + n - 1].decode()] = struct.unpack("<I", p[:4])[0]
                if obj == self.nid and op == 0:
                    return found
            data = self.s.recv(65536)
            if not data:
                raise SystemExit("wayland: closed")
            self.buf += data

    def move(self, x, y, steps=12):
        x0, y0 = getattr(self, "pos", (x, y))
        for i in range(1, steps + 1):
            px, py = x0 + (x - x0) * i / steps, y0 + (y - y0) * i / steps
            self.send(4, 9, struct.pack("<ii", int(px * 256), int(py * 256)))
            self.sync()
            time.sleep(0.012)
        self.pos = (x, y)

    def button(self, down):
        self.send(4, 2, struct.pack("<II", 0x110, int(down)))
        self.sync()

    def key(self, name, down):
        self.send(4, 10, struct.pack("<II", KEYS[name], int(down)))
        self.sync()

    def tap(self, name, held=0.08):
        self.key(name, True)
        time.sleep(held)
        self.key(name, False)


def check(ok, what):
    results.append(ok)
    line = ("PASS " if ok else "FAIL ") + what
    print(line, flush=True)
    with open(OUT + "/results.txt", "a") as f:
        f.write(line + "\n")


def shot(name):
    subprocess.run([sys.executable, "-I", os.environ["NT_T"] + "/shot.py", f"{OUT}/{name}.png"], check=False)


def log():
    with open(OUT + "/daemon.log", errors="replace") as f:
        return f.read()


def wait_for(pred, seconds=8):
    end = time.time() + seconds
    while time.time() < end:
        if pred():
            return True
        time.sleep(0.1)
    return False


def slices():
    found = re.findall(r'slices (\S+) (\[.*?\])', log().replace('"', ""))
    return (found[-1][0], found[-1][1].strip("[]").split(",")) if found else ("", [])


def slice_at(center, index, n):
    outer = 200 if n > 8 else 168
    r = 64 + ((outer - 7) - 64) * 0.55
    a = math.radians(-90 + index * 360 / n)
    return center[0] + r * math.cos(a), center[1] + r * math.sin(a)


home = os.environ["HOME"]
pics = home + "/Pictures"
os.makedirs(pics, exist_ok=True)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=1", "-frames:v", "1",
                pics + "/photo.png"], check=True)

env = dict(os.environ, QT_LOGGING_RULES="lingmo.fileaction.*=true;qml.debug=true;js.debug=true;default.debug=true",
           QT_QPA_PLATFORMTHEME="lingmo", LANG="pt_BR.UTF-8", LANGUAGE="pt_BR")
portal = subprocess.Popen([sys.executable, HERE + "/fake_documents.py"], stderr=open(OUT + "/portal.log", "w"))
time.sleep(0.7)
daemon = subprocess.Popen([BUILD + "/lingmo-fileaction", "--daemon"], stdout=open(OUT + "/daemon.log", "w"), stderr=subprocess.STDOUT, env=env)
source = subprocess.Popen(["/usr/lib/qt6/bin/qml", HERE + "/dragsource-wayland.qml", "file://" + pics + "/photo.png"],
                          stdout=open(OUT + "/source.log", "w"), stderr=subprocess.STDOUT,
                          env=dict(env, QT_QPA_PLATFORM=os.environ.get("E2E_SOURCE_QPA", "wayland")))
time.sleep(3)
if os.environ.get("E2E_NO_PLUGIN"):
    check("isn't loaded" in log() and daemon.poll() is None, "no plugin: the daemon says so and goes on")
    subprocess.run([BUILD + "/lingmo-fileaction", "--wheel", "convert", pics + "/photo.png"], env=env)
    check(wait_for(lambda: len(slices()[1]) > 2), "no plugin: the wheel still opens for a file")
    time.sleep(0.6)
    shot("no-plugin")
    sys.exit(0)
check("isn't loaded" not in log(), "KWin loaded the plugin and the daemon found it")
fi = FakeInput()
TILE = (W / 2, H / 2)
# with two outputs the wheel is asked for on the second one
SPOT = (TILE[0] - 40, TILE[1] - 30) if OUTPUTS == 1 else (W * 1.5, H / 2)


def drag():
    fi.move(*TILE)
    time.sleep(0.2)
    fi.button(True)
    time.sleep(0.1)
    fi.move(*SPOT)
    time.sleep(0.3)


def nudge():
    """A hand is never still for long: small moves inside the wheel's centre."""
    for i in range(1, 9):
        fi.move(SPOT[0] + i % 3 * 3, SPOT[1] + i % 2 * 3, 3)
        time.sleep(0.08)


def drop():
    if XWAYLAND:
        time.sleep(0.5)
    fi.button(False)
    time.sleep(0.8)


# 1. keys outside a drag: nothing reaches the bus
fi.move(*TILE)
before = log().count("tap ")
fi.tap("shift")
fi.tap("r")
time.sleep(0.4)
check(log().count("tap ") == before, "Shift with no drag: nothing")

# 2. drag, tap Shift with the pointer still: the wheel opens there and has the files
t0 = time.time()
drag()
check("drag started" in log(), "KWin reports the drag")
fi.tap("shift")
if XWAYLAND:
    # KWin only offers the files of an X11 app once the X drag moves over the wheel
    wait_for(lambda: slices()[0] == "convert")
    nudge()
ok = wait_for(lambda: len(slices()[1]) > 2)
check(ok, f"Shift tapped: wheel {slices()[0]} with {len(slices()[1])} slices"
      + (", after the hand moves a little (XWayland)" if XWAYLAND else ", files read before the hand moves"))
time.sleep(0.6)
shot("1-wheel")
wheel, ids = slices()
target = next((i for i, s in enumerate(ids) if "webp" in s), 0)
fi.move(*slice_at(SPOT, target, len(ids)))
time.sleep(0.4)
shot("2-hover")
drop()
check(wait_for(lambda: os.path.exists(pics + "/photo.webp"), 20), "dropped on WEBP: photo.webp is there")
check(os.path.exists(pics + "/photo.png"), "the original stayed")
time.sleep(0.5)
shot("3-after-drop")

# 3. a held Shift is copy/move for the app under the drag, not a tap
opened = log().count("open ")
drag()
fi.tap("shift", held=1.0)
time.sleep(0.5)
check(log().count("open ") == opened, "Shift held for 1 s: no wheel")

# 4. Ctrl, then Alt switches the wheel; the drop in the middle cancels
fi.tap("ctrl")
wait_for(lambda: slices()[0] == "tools")
first = slices()[0]
fi.tap("alt")
wait_for(lambda: slices()[0] == "actions")
check((first, slices()[0]) == ("tools", "actions"), f"Ctrl then Alt: {first} -> {slices()[0]}")
time.sleep(0.4)
shot("4-actions")
files = sorted(os.listdir(pics))
fi.move(SPOT[0] + 8, SPOT[1] + 8)
drop()
check(sorted(os.listdir(pics)) == files, "dropped in the middle: nothing happens")

# 5. Shift twice repeats the last action
os.remove(pics + "/photo.webp")
drag()
fi.tap("shift")
if XWAYLAND:
    wait_for(lambda: slices()[0] == "convert")
    nudge()
wait_for(lambda: slices()[0] == "convert" and len(slices()[1]) > 2)
fi.tap("shift")
wait_for(lambda: slices()[0] == "repeat")
fi.move(*slice_at(SPOT, 0, 1))
time.sleep(0.2)
drop()
check(wait_for(lambda: os.path.exists(pics + "/photo.webp"), 20), "Shift twice: repeated the last action")

# 6. Esc cancels the drag and the wheel leaves
drag()
fi.tap("shift")
time.sleep(1)
fi.tap("esc")
ended = wait_for(lambda: log().rstrip().count("close; visible true") >= 4, 3)
fi.button(False)
time.sleep(0.6)
shot("5-after-esc")
check(ended, "Esc: the drag and the wheel are gone")

# 7. near a corner the wheel stays on the screen
drag()
fi.move(W * OUTPUTS - 40, H - 40)
time.sleep(0.2)
fi.tap("shift")
time.sleep(1.2)
shot("6-corner")
fi.tap("esc")
fi.button(False)
time.sleep(0.8)

# 8. Meta+Shift+A: the files selected in Lingmo Files, the wheel at the pointer, keys work in it
if os.path.exists("/usr/bin/lingmo-filemanager"):
    source.terminate()
    os.remove(pics + "/photo.webp")
    fm = subprocess.Popen(["lingmo-filemanager", pics], stdout=open(OUT + "/fm.log", "w"), stderr=subprocess.STDOUT, env=env)
    time.sleep(4)
    fi.move(W / 2 + 150, H / 2)
    fi.button(True)
    fi.button(False)
    time.sleep(0.4)
    fi.key("ctrl", True)
    fi.tap("a")
    fi.key("ctrl", False)
    time.sleep(0.5)
    subprocess.run([BUILD + "/lingmo-fileaction", "--keyboard"], env=env)
    check(wait_for(lambda: "photo.png" in log().split("open ")[-1].split("\n")[0], 4), "Meta+Shift+A takes the selection of Lingmo Files")
    wait_for(lambda: len(slices()[1]) > 2)
    time.sleep(0.6)
    shot("7-keyboard")
    fi.tap("2")
    check(wait_for(lambda: os.path.exists(pics + "/photo.webp"), 20), "key 2 in the wheel: converted")
    fm.terminate()
    source = daemon

check(daemon.poll() is None and source.poll() is None, "the daemon and the source are alive")
print("done in %.0f s; %d/%d" % (time.time() - t0, sum(results), len(results)))
for p in (daemon, source, portal):
    p.terminate()

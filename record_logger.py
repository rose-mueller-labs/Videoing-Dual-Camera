
import cv2, requests, threading, time, csv, serial
from datetime import datetime

# config don't touch it
CAMERAS = [
    {"name": "camA", "ip": "172.26.137.51", "local_ip": "172.26.137.52", "port": 8554},
    {"name": "camB", "ip": "172.27.119.51", "local_ip": "172.27.119.52", "port": 8554},
]
SERIAL_PORT = "/dev/ttyACM1" # run: ls /dev/ttyACM* /dev/ttyUSB* if this fails and replace it
BAUD = 115200
FPS = 30 # must match the VideoWriter fps

# ==================================================
# OUTPUT FILE NAMES (MODIFY BEFORE EACH EXPERIMENT)
# Do not include .mp4 or .csv in the names!!
# ==================================================

OUTPUT_NAMES = {
    "camA": "...",
    "camB": "...",
}

# == SCRIPT ==

VIDEO_FILES = {name: f"{v}.mp4" for name, v in OUTPUT_NAMES.items()}
CSV_FILES = {name: f"{v}.csv" for name, v in OUTPUT_NAMES.items()}

frames = {}
frame_counts = {} # frames written per camera so far
lock = threading.Lock()

# logger
event_files = {}
event_writers = {}

for c in CAMERAS:
    name = c["name"]
    event_files[name] = open(CSV_FILES[name], "w", newline="")
    event_writers[name] = csv.writer(event_files[name])
    event_writers[name].writerow(["wall_time", "event", f"{name}_frame", f"{name}_video_s"])

def log_event(event):
    t = time.time() # stamper
    with lock:
        counts = dict(frame_counts)

    for c in CAMERAS:
        name = c["name"]
        row = [
            datetime.fromtimestamp(t).isoformat(timespec="milliseconds"),
            event
        ]

        n = counts.get(name, 0)
        if n > 0:
            idx = n - 1 # index of the most recent frame written
            row += [idx, round(idx / FPS, 3)]
        else:
            row += ["", ""] # camera hasn't started recording yet

        event_writers[name].writerow(row)
        event_files[name].flush()
        print(f"[actuator][{name}]", row)

def run_serial(stop_event):
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD, timeout=0.1)
    except serial.SerialException as e:
        print(f"[serial] could not open {SERIAL_PORT}: {e}")
        return
    time.sleep(2) # Arduino resets when the port opens
    ser.reset_input_buffer()

    # Wait until every camera is recording (give up waiting after 30 s)
    deadline = time.time() + 30
    while not stop_event.is_set() and time.time() < deadline:
        with lock:
            if all(frame_counts.get(c["name"], 0) > 0 for c in CAMERAS):
                break
        time.sleep(0.1)
    if stop_event.is_set():
        ser.close()
        return

    ser.write(b"S") # start the actuator cycle
    print("[serial] sent START")

    while not stop_event.is_set():
        line = ser.readline().decode(errors="ignore").strip().upper()
        if line in ("ON", "OFF"):
            log_event(line)

    ser.write(b"X") # stop and switch the actuator off
    end = time.time() + 0.5
    while time.time() < end: # catch the final OFF
        line = ser.readline().decode(errors="ignore").strip().upper()
        if line in ("ON", "OFF"):
            log_event(line)
    ser.close()

# cam (same as record)
def api(ip, path, **params):
    return requests.get(f"http://{ip}:8080/gopro/webcam/{path}", params=params, timeout=5)

def run_camera(cam, stop_event):
    ip, name = cam["ip"], cam["name"]
    try:
        api(ip, "stop"); api(ip, "exit")
    except requests.RequestException:
        pass
    time.sleep(1)

    r = api(ip, "start", res=12, fov=0, port=cam["port"], protocol="TS")
    print(f"[{name}] start: {r.status_code} {r.text.strip()}")
    time.sleep(2)

    url = f"udp://{cam['local_ip']}:{cam['port']}?overrun_nonfatal=1&fifo_size=50000000"
    cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
    print(f"[{name}] opened: {cap.isOpened()}")
    if not cap.isOpened():
        return

    writer, n = None, 0
    while not stop_event.is_set():
        ok, frame = cap.read()
        if not ok:
            continue

        if writer is None:
            h, w = frame.shape[:2]
            writer = cv2.VideoWriter(VIDEO_FILES[name], cv2.VideoWriter_fourcc(*"mp4v"), FPS, (w, h) )
        writer.write(frame)
        n += 1
        if n % 150 == 0:
            print(f"[{name}] {n} frames")

        with lock:
            frames[name] = frame
            frame_counts[name] = n # published AFTER the frame is written

    cap.release()
    if writer:
        writer.release()
    try:
        api(ip, "stop"); api(ip, "exit")
    except requests.RequestException:
        pass

# run
stop = threading.Event()
threads = [threading.Thread(target=run_camera, args=(c, stop)) for c in CAMERAS]
serial_thread = threading.Thread(target=run_serial, args=(stop,))
for t in threads:
    t.start()
serial_thread.start()

try:
    while any(t.is_alive() for t in threads):
        with lock:
            snap = dict(frames)
        for name, f in snap.items():
            cv2.imshow(name, cv2.resize(f, (640, 360)))
        if cv2.waitKey(10) & 0xFF == ord("q"):
            stop.set()
except KeyboardInterrupt:
    stop.set()

stop.set()
for t in threads:
    t.join()
serial_thread.join()

for f in event_files.values():
    f.close()

cv2.destroyAllWindows()

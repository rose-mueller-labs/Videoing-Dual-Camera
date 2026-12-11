import cv2, requests, threading, time, csv, pandas

CAMERAS = [
    {"name": "camA", "ip": "172.26.137.51", "local_ip": "172.26.137.52", "port": 8554},
    {"name": "camB", "ip": "172.27.119.51", "local_ip": "172.27.119.52", "port": 8554},
]

frames = {}
lock = threading.Lock()

def api(ip, path, **params):
    return requests.get(f"http://{ip}:8080/gopro/webcam/{path}", params=params, timeout=5)

def run_camera(cam, stop_event):
    ip, name = cam["ip"], cam["name"]
    try:
        api(ip, "stop"); api(ip, "exit")   # clear any stuck state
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
        n += 1
        if n % 150 == 0:
            print(f"[{name}] {n} frames")

        if writer is None:
            h, w = frame.shape[:2]
            writer = cv2.VideoWriter(f"{name}.mp4", cv2.VideoWriter_fourcc(*"mp4v"),
                                     30, (w, h))
        writer.write(frame)

        # put opencv here later

        with lock:
            frames[name] = frame

    cap.release()
    if writer:
        writer.release()
    try:
        api(ip, "stop"); api(ip, "exit")
    except requests.RequestException:
        pass

stop = threading.Event()
threads = [threading.Thread(target=run_camera, args=(c, stop)) for c in CAMERAS]
for t in threads:
    t.start()

# All GUI work happens in the main thread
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

for t in threads:
    t.join()
cv2.destroyAllWindows()
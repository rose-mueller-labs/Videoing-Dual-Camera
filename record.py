import cv2, requests, threading, time

CAMERAS = [
    {"name": "camA", "ip": "172.26.137.51", "local_ip": "172.26.137.52", "port": 8554},
    {"name": "camB", "ip": "172.27.119.51", "local_ip": "172.27.119.52", "port": 8555},
]

def start_webcam(ip, port):
    # res=12 -> 1080p, res=7 -> 720p; fov=0 wide
    requests.get(f"http://{ip}:8080/gopro/webcam/start",
                 params={"res": 12, "fov": 0, "port": port, "protocol": "TS"},
                 timeout=5)

def stop_webcam(ip):
    try:
        requests.get(f"http://{ip}:8080/gopro/webcam/stop", timeout=5)
        requests.get(f"http://{ip}:8080/gopro/webcam/exit", timeout=5)
    except requests.RequestException:
        pass

def run_camera(cam, stop_event):
    ip = cam["ip"]
    print(f"[{cam['name']}] starting webcam at {ip}")
    r = requests.get(f"http://{ip}:8080/gopro/webcam/start",
                     params={"res": 12, "fov": 0, "port": cam["port"], "protocol": "TS"},
                     timeout=5)
    print(f"[{cam['name']}] start response: {r.status_code} {r.text}")
    time.sleep(2)

    url = f"udp://{cam['local_ip']}:{cam['port']}?overrun_nonfatal=1&fifo_size=50000000"
    cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
    print(f"[{cam['name']}] opened: {cap.isOpened()}")

    writer = None
    n = 0
    while not stop_event.is_set():
        ok, frame = cap.read()
        if not ok:
            continue
        n += 1
        if n % 30 == 0:
            print(f"[{cam['name']}] {n} frames")

        if writer is None:
            h, w = frame.shape[:2]
            writer = cv2.VideoWriter(f"{cam['name']}.mp4",
                                     cv2.VideoWriter_fourcc(*"mp4v"),
                                     30, (w, h))
        writer.write(frame)

        # add in OpenCV processing here later

        cv2.imshow(cam["name"], cv2.resize(frame, (640, 360)))
        if cv2.waitKey(1) & 0xFF == ord("q"):
            stop_event.set()

    cap.release()
    if writer:
        writer.release()
    stop_webcam(ip)

stop = threading.Event()
threads = [threading.Thread(target=run_camera, args=(c, stop)) for c in CAMERAS]
for t in threads:
    t.start()
for t in threads:
    t.join()
cv2.destroyAllWindows()
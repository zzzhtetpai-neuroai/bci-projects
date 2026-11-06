import socket, json, urllib.request, time, csv, os
from datetime import datetime

BOARD_IP = "192.168.4.1"
PC_IP = "192.168.4.2"
PORT = 8899
FS = 250
GAIN = 24
SCALE_UV = 4.5 / GAIN / (2**23 - 1) * 1e6   # counts -> microvolts

def int24(b):
    v = (b[0] << 16) | (b[1] << 8) | b[2]
    return v - (1 << 24) if v & 0x800000 else v

def http(path, body=None):
    url = f"http://{BOARD_IP}{path}"
    if body is None:
        req = urllib.request.Request(url)
    else:
        req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(req, timeout=5).read().decode()

os.makedirs("data/raw", exist_ok=True)
fname = datetime.now().strftime("data/raw/rec_%Y%m%d_%H%M%S.csv")

srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("0.0.0.0", PORT))
srv.listen(1)
srv.settimeout(15)

print("POST /tcp ->", http("/tcp", {"ip": PC_IP, "port": PORT, "output": "raw",
                                    "delimiter": True, "latency": 10000}))
conn, addr = srv.accept()
print("Board connected from", addr)
print("stream/start ->", http("/stream/start"))
print("Recording... press Ctrl+C to stop")
conn.settimeout(5)

buf, n, last, lost, t0 = b"", 0, None, 0, time.time()
with open(fname, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["sample", "counter", "pc_time"] + [f"ch{i}_uV" for i in range(1, 9)])
    try:
        while True:
            data = conn.recv(4096)
            if not data:
                print("Board closed the connection")
                break
            buf += data
            while True:
                i = buf.find(b"\xA0")
                if i < 0:
                    buf = b""
                    break
                if len(buf) - i < 33:
                    buf = buf[i:]
                    break
                fr = buf[i:i+33]
                if fr[32] & 0xF0 != 0xC0:      # bad footer, resync
                    buf = buf[i+1:]
                    continue
                buf = buf[i+33:]
                c = fr[1]
                if last is not None and c != (last + 1) % 256:
                    lost += (c - last - 1) % 256
                last = c
                uv = [round(int24(fr[2+3*k:5+3*k]) * SCALE_UV, 3) for k in range(8)]
                w.writerow([n, c, round(time.time() - t0, 4)] + uv)
                n += 1
                if n % FS == 0:
                    print(f"{n // FS}s  samples={n}  lost={lost}  ch1={uv[0]:.1f}uV")
    except KeyboardInterrupt:
        pass
    finally:
        try:
            http("/stream/stop")
        except Exception:
            pass
        conn.close()
        srv.close()

print(f"Saved {n} samples ({n / FS:.1f} s), lost {lost} -> {fname}")
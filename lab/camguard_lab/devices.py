"""3D 대시보드의 장치 화면(카메라, 게이트웨이, 공유기, 휴대폰)에 보여 줄 실제 값.

카메라·휴대폰·공유기 값은 게이트웨이를 지나가는 패킷으로 계산하고,
게이트웨이 값은 라즈베리파이 자기 자신의 CPU·메모리·온도를 읽는다.
"""
import collections
import os
import threading
import time

from . import safety


class Traffic:
    """초 단위(최근 60초)와 시간 단위(최근 12시간)로 바이트를 센다."""

    def __init__(self, config):
        self.cam = config["devices"]["camera"]
        self.viewers = set(config.get("allowed_viewers", []))
        self.lock = threading.Lock()
        self.seconds = collections.deque()               # (초, {종류: 바이트})
        self.hours = collections.OrderedDict()           # 시각(시) -> {종류: 바이트}
        self.seen = {}                                   # 실험망 장치 주소 -> 마지막으로 본 시각

    def add(self, pkt):
        if pkt.dropped:
            return
        kinds = []
        if pkt.src == self.cam:
            kinds.append("cam_tx")
            kinds.append("cam_to_viewer" if pkt.dst in self.viewers else "cam_to_other")
        if pkt.dst in self.viewers:
            kinds.append("viewer_rx")
        if safety.in_lab(pkt.src) and not safety.in_lab(pkt.dst):
            kinds.append("uplink")
        now = pkt.ts
        sec, hour = int(now), int(now // 3600)
        with self.lock:
            for ip in (pkt.src, pkt.dst):
                if safety.in_lab(ip):
                    self.seen[ip] = now
            if not self.seconds or self.seconds[-1][0] != sec:
                self.seconds.append((sec, collections.Counter()))
            while self.seconds and sec - self.seconds[0][0] > 60:
                self.seconds.popleft()
            h = self.hours.setdefault(hour, collections.Counter())
            while len(self.hours) > 12:
                self.hours.popitem(last=False)
            for k in kinds:
                self.seconds[-1][1][k] += pkt.size
                h[k] += pkt.size

    def rate(self, kind, window=5):
        """최근 window초 평균 속도 (Mbps)."""
        now = int(time.time())
        with self.lock:
            total = sum(c[kind] for s, c in self.seconds if now - s < window)
        return round(total * 8 / window / 1e6, 2)

    def total(self, kind, window=60):
        now = int(time.time())
        with self.lock:
            return sum(c[kind] for s, c in self.seconds if now - s < window)

    def hourly(self, kind):
        """최근 12시간 바이트 (오래된 것부터, 비어 있는 시간은 0)."""
        now = int(time.time() // 3600)
        with self.lock:
            return [self.hours.get(h, {}).get(kind, 0) for h in range(now - 11, now + 1)]

    def devices_seen(self, within=300):
        now = time.time()
        with self.lock:
            return {ip: round(now - t) for ip, t in self.seen.items() if now - t <= within}


# ---------- 라즈베리파이 자기 상태 ----------
_cpu_last = None


def cpu_percent():
    global _cpu_last
    try:
        with open("/proc/stat") as f:
            vals = [int(x) for x in f.readline().split()[1:]]
    except OSError:
        return None
    idle, total = vals[3] + vals[4], sum(vals)
    prev, _cpu_last = _cpu_last, (idle, total)
    if not prev or total == prev[1]:
        return None
    return round(100 * (1 - (idle - prev[0]) / (total - prev[1])))


def memory():
    try:
        info = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":")
                info[k] = int(v.split()[0]) * 1024
        total, avail = info["MemTotal"], info["MemAvailable"]
        return {"used_gb": round((total - avail) / 1e9, 1), "total_gb": round(total / 1e9, 1),
                "percent": round(100 * (total - avail) / total)}
    except (OSError, KeyError, ValueError):
        return None


def temperature():
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            return round(int(f.read()) / 1000)
    except (OSError, ValueError):
        return None


def interface_bytes(name):
    """인터페이스가 지금까지 보내고 받은 바이트 (공유기 쪽 인터페이스용)."""
    try:
        with open("/proc/net/dev") as f:
            for line in f:
                if line.strip().startswith(name + ":"):
                    v = line.split(":")[1].split()
                    return {"rx": int(v[0]), "tx": int(v[8])}
    except OSError:
        pass
    return None

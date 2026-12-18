"""게이트웨이의 실험실 본체: 패킷 → 탐지 → (자동 차단) → 대시보드 이벤트."""
import json
import os
import queue
import random
import threading
import time
import urllib.request

from .attacks import ATTACKS
from . import devices as dev
from .detect import Detector, load_model
from .firewall import Firewall
from .packets import Packet

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")


def stamp(t=None):
    """사람이 읽는 시각 (밀리초까지): 15:02:24.880"""
    t = time.time() if t is None else t
    return time.strftime("%H:%M:%S", time.localtime(t)) + f".{int(t % 1 * 1000):03d}"


class Lab:
    def __init__(self, config, mock=True):
        self.config = config
        self.mock = mock
        self.autoblock = True
        self.listeners = []
        self.lock = threading.Lock()
        self.firewall = Firewall(config, dry_run=mock, log=lambda t: self.publish("log", {"text": t}))
        self.detector = Detector(config, load_model(config.get("model_path")))
        self.attack = None        # 지금 재생 중인 공격
        self.events = []          # 탐지에서 차단까지 시각 기록
        self.packet_count = 0
        self.stop_event = threading.Event()
        self.last_packet_sent = 0.0
        self.traffic = dev.Traffic(config)
        self.started = time.time()
        self.run = {}             # 이번 실험의 시작·감지·차단 시각 (초)
        self.log_lock = threading.Lock()
        os.makedirs(LOG_DIR, exist_ok=True)

    # ---------- 대시보드로 보내기 (Server-Sent Events) ----------
    def subscribe(self):
        q = queue.Queue(maxsize=500)
        with self.lock:
            self.listeners.append(q)
        return q

    def unsubscribe(self, q):
        with self.lock:
            if q in self.listeners:
                self.listeners.remove(q)

    def publish(self, kind, data):
        now = time.time()
        event = {"type": kind, "t": now, "time": stamp(now), **data}
        msg = json.dumps(event, ensure_ascii=False)
        # 기록 파일: 평소 영상 패킷과 점수는 너무 많아서 빼고, 나머지는 모두 남긴다
        if kind not in ("score",) and not (kind == "packet" and data.get("normal")):
            self.write_log(msg)
        with self.lock:
            for q in list(self.listeners):
                try:
                    q.put_nowait(msg)
                except queue.Full:
                    pass

    def write_log(self, line):
        path = os.path.join(LOG_DIR, time.strftime("%Y-%m-%d") + ".jsonl")
        with self.log_lock, open(path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def read_log(self, limit=300):
        path = os.path.join(LOG_DIR, time.strftime("%Y-%m-%d") + ".jsonl")
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as f:
            lines = f.readlines()[-limit:]
        return [json.loads(x) for x in lines if x.strip()]

    def measure(self):
        """시작 → 감지, 감지 → 차단에 걸린 시간 (초)."""
        r = self.run
        out = {k: (stamp(r[k]) if r.get(k) else None) for k in ("start", "detect", "block")}
        out["to_detect"] = round(r["detect"] - r["start"], 2) if r.get("detect") and r.get("start") else None
        out["to_block"] = round(r["block"] - r["detect"], 3) if r.get("block") and r.get("detect") else None
        out["attack"] = r.get("label")
        return out

    def devices(self):
        """3D 대시보드 장치 화면용 실제 값."""
        c, t = self.config, self.traffic
        cam, viewers = c["devices"]["camera"], c.get("allowed_viewers", [])
        to_viewer, to_other = t.total("cam_to_viewer"), t.total("cam_to_other")
        seen = t.devices_seen()
        top = self.detector.top()
        names = {cam: "거실 카메라", c["gateway_ip"]: "게이트웨이 (Raspberry Pi)", **{v: "내 휴대폰" for v in viewers}}
        return {
            "mode": "mock" if self.mock else "real",
            "camera": {"ip": cam, "online": cam in seen, "last_seen_s": seen.get(cam),
                       "mbps": t.rate("cam_tx"), "share_other": round(100 * to_other / (to_viewer + to_other)) if to_viewer + to_other else 0,
                       "hourly": t.hourly("cam_tx"), "score": round(top[2], 2) if top else 0.0,
                       "why": top[3] if top else "평소 통신"},
            "gateway": {"ip": c["gateway_ip"], "cpu": dev.cpu_percent(), "memory": dev.memory(), "temp": dev.temperature(),
                        "uptime_s": round(time.time() - self.started), "packets": self.packet_count,
                        "blocked": sorted(self.firewall.blocked), "autoblock": self.autoblock,
                        "recent": [[e[1][:8], f"{e[0]} {e[2]}".strip()] for e in self.events[-5:][::-1]]},
            "router": {"uplink_mbps": t.rate("uplink"), "uplink_interface": c.get("uplink_interface"),
                       "uplink_bytes": dev.interface_bytes(c.get("uplink_interface") or "eth0"),
                       "hourly": t.hourly("uplink"), "blocked_count": len(self.firewall.blocked),
                       "devices": [{"ip": ip, "name": names.get(ip, "알 수 없는 장치"), "last_seen_s": s} for ip, s in sorted(seen.items())]},
            "phone": {"ip": viewers[0] if viewers else None, "online": bool(viewers) and viewers[0] in seen,
                      "mbps": t.rate("viewer_rx"), "allowed": bool(viewers), "hourly": t.hourly("viewer_rx"),
                      "alerts": [[e[1][:8], e[2]] for e in self.events if e[0] in ("이상 감지", "차단 규칙 적용")][-5:][::-1]},
        }

    def status(self):
        top = self.detector.top()
        return {
            "mode": "mock" if self.mock else "real",
            "autoblock": self.autoblock,
            "attack": self.attack.name if self.attack and not self.attack.stop_event.is_set() else None,
            "attacks": [{"name": c.name, "label": c.label, "scenario": c.scenario} for c in ATTACKS.values()],
            "blocked": sorted(self.firewall.blocked),
            "score": round(top[2], 2) if top else 0.0,
            "threshold": self.detector.threshold,
            "packets": self.packet_count,
            "timeline": self.events,
            "measure": self.measure(),
            "rules": [cmd for ip in sorted(self.firewall.blocked) for cmd in self.firewall.rules(ip)],
        }

    # ---------- 패킷 처리 ----------
    def on_packet(self, pkt):
        if self.firewall.is_blocked(pkt.src) or self.firewall.is_blocked(pkt.dst):
            pkt.dropped = True
        self.packet_count += 1
        self.traffic.add(pkt)
        for alert in self.detector.feed(pkt):
            self.on_alert(alert)
        # 평소 영상 패킷은 1초에 2개만 화면으로 보낸다 (그 밖의 패킷은 모두)
        now = time.time()
        normal = pkt.src in self.detector.allow and pkt.dst in self.detector.allow
        if not normal or now - self.last_packet_sent > 0.5:
            if normal:
                self.last_packet_sent = now
            self.publish("packet", {**pkt.to_dict(), "normal": normal})

    def on_alert(self, alert):
        self.run.setdefault("detect", time.time())
        self.mark("이상 감지", alert["why"])
        self.publish("alert", alert)
        self.publish("measure", self.measure())
        if self.autoblock and self.firewall.block(alert["ip"]):
            self.run.setdefault("block", time.time())
            self.mark("차단 규칙 적용", alert["ip"])
            self.publish("block", {"ip": alert["ip"], "kind": alert["kind"], "rules": self.firewall.rules(alert["ip"])})
            self.publish("measure", self.measure())

    def mark(self, step, detail=""):
        self.events.append([step, stamp(), detail])

    # ---------- 버튼 ----------
    def start_attack(self, name):
        if name not in ATTACKS:
            raise ValueError(f"모르는 공격: {name}")
        attack = ATTACKS[name](self.config)
        attack.check()                        # 안전 확인에 실패하면 여기서 멈춘다
        self.reset()                          # 시연마다 깨끗한 상태에서 시작 (차단 목록도 비움)
        self.attack = attack
        self.run = {"start": time.time(), "label": attack.label}
        self.mark("공격 재생 시작", attack.label)
        self.publish("attack", {"state": "start", "name": name, "label": attack.label, "scenario": attack.scenario})
        if self.mock:
            threading.Thread(target=self._run_mock, args=(attack,), daemon=True).start()
        else:
            self._agent(attack, "start")

    def _run_mock(self, attack):
        try:
            attack.mock(self.on_packet, self.firewall.is_blocked)
        finally:
            if self.attack is attack:
                self.mark("공격 재생 끝", f"보낸 횟수 {attack.sent}")
                self.publish("attack", {"state": "end", "name": attack.name, "sent": attack.sent})

    def stop_attack(self):
        a = self.attack
        if a and not a.stop_event.is_set():
            a.stop()
            if not self.mock:
                self._agent(a, "stop")
            self.publish("attack", {"state": "stop", "name": a.name})

    def _agent(self, attack, action):
        """실제 모드: 공격자 역할 장치의 agent에게 시작/중지를 부탁한다."""
        role = "inside" if attack.name == "trickle" else "outside"
        url = f"{self.config['agents'][role]}/{action}"
        body = json.dumps({"attack": attack.name}).encode()
        req = urllib.request.Request(url, body, {"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=3).read()
        except OSError as e:
            self.publish("log", {"text": f"agent({role}) 연결 실패: {e}"})
            raise

    def set_autoblock(self, on):
        self.autoblock = bool(on)
        self.publish("autoblock", {"on": self.autoblock})

    def unblock(self, ip):
        if self.firewall.unblock(ip):
            self.mark("차단 해제", ip)
            self.publish("unblock", {"ip": ip})

    def reset(self):
        self.stop_attack()
        self.firewall.clear()
        self.detector.reset()
        self.events = []
        self.run = {}
        self.publish("reset", {})

    # ---------- 배경 ----------
    def run_background(self):
        if self.mock:
            threading.Thread(target=self._normal_traffic, daemon=True).start()
        else:
            from .capture import sniff
            threading.Thread(target=sniff, args=(self.config["capture_interface"], self.on_packet,
                                                  self.stop_event), daemon=True).start()
        threading.Thread(target=self._score_ticker, daemon=True).start()

    def _normal_traffic(self):
        """모의 모드의 평소 통신: 카메라 → 허용한 휴대폰 영상."""
        cam = self.config["devices"]["camera"]
        viewer = (self.config.get("allowed_viewers") or [self.config["gateway_ip"]])[0]
        while not self.stop_event.is_set():
            self.on_packet(Packet(cam, viewer, "UDP", 5004, 5004, random.randint(900, 1400)))
            time.sleep(0.02)

    def _score_ticker(self):
        while not self.stop_event.wait(0.5):
            top = self.detector.top()
            self.publish("score", {
                "score": round(top[2], 2) if top else round(0.3 + random.random() * 0.08, 2),
                "kind": top[0] if top else None, "ip": top[1] if top else None,
                "why": top[3] if top else "평소 통신", "threshold": self.detector.threshold})

"""이상 탐지. 패킷 머리 정보를 시간 창으로 모아 '천천히 하는 공격(Low and Slow)'을 찾는다.

점수는 0~1이고 기준(기본 0.6)을 넘으면 경보를 낸다. 세 가지 규칙 점수와,
있으면 학습한 모델(정상 트래픽으로 학습한 Isolation Forest 등) 점수 중 큰 값을 쓴다.
천천히 하는 공격은 1초 단위로는 평범해 보이므로 창을 길게(2~5분) 잡는 것이 핵심이다.
"""
import collections
import math
import threading
import time

from . import safety

SCAN_WINDOW_S = 120
SLOW_WINDOW_S = 300
SCAN_PORTS_FOR_MAX = 12        # 2분 안에 서로 다른 포트 12개면 점수 1.0
LOGIN_FAILS_FOR_MAX = 8        # 5분 안에 로그인 실패 8번이면 1.0
TRICKLE_BYTES_FOR_MAX = 12000  # 5분 안에 처음 보는 바깥 주소로 12KB면 1.0


class Detector:
    def __init__(self, config, model=None):
        self.config = config
        self.threshold = float(config.get("threshold", 0.6))
        self.allow = set(config["allowlist"]) | set(config.get("allowed_viewers", []))
        self.model = model
        self.lock = threading.Lock()
        self.recent = collections.deque()   # 최근 SLOW_WINDOW_S 동안의 패킷
        self.alerted = set()                # (종류, 상대) 한 번만 경보

    # ---------- 입력 ----------
    def feed(self, pkt):
        """패킷 하나를 넣고, 새로 생긴 경보 목록을 돌려준다."""
        with self.lock:
            if not pkt.dropped:
                self.recent.append(pkt)
            self._trim(pkt.ts)
            return self._check(pkt.ts)

    def _trim(self, now):
        while self.recent and now - self.recent[0].ts > SLOW_WINDOW_S:
            self.recent.popleft()

    # ---------- 규칙 점수 ----------
    def scores(self, now=None):
        now = now or time.time()
        with self.lock:
            return self._scores(now)

    def _scores(self, now):
        ports = collections.defaultdict(set)
        fails = collections.Counter()
        leaked = collections.Counter()
        for p in self.recent:
            if p.src not in self.allow and safety.in_lab(p.dst) and p.flags == "S" \
                    and now - p.ts <= SCAN_WINDOW_S:
                ports[p.src].add(p.dport)
            if p.note == "401" and safety.in_lab(p.src) and p.dst not in self.allow:
                fails[p.dst] += 1
            if safety.in_lab(p.src) and not safety.in_lab(p.dst) and p.dst not in self.allow:
                leaked[p.dst] += p.size
        out = []
        for ip, s in ports.items():
            out.append(("slow_scan", ip, min(1.0, len(s) / SCAN_PORTS_FOR_MAX),
                        f"2분 동안 포트 {len(s)}개 확인"))
        for ip, n in fails.items():
            out.append(("slow_login", ip, min(1.0, n / LOGIN_FAILS_FOR_MAX),
                        f"5분 동안 로그인 실패 {n}번"))
        for ip, b in leaked.items():
            out.append(("trickle", ip, min(1.0, b / TRICKLE_BYTES_FOR_MAX),
                        f"5분 동안 처음 보는 주소로 {b / 1000:.1f}KB"))
        if self.model is not None:
            out.extend(self._model_scores(now))
        return out

    def _model_scores(self, now):
        """학습한 모델 점수. features()는 학습 때 쓴 특징과 같은 순서여야 한다 (실기기 확인 필요)."""
        by_src = collections.defaultdict(list)
        for p in self.recent:
            if p.src not in self.allow:
                by_src[p.src].append(p)
        out = []
        for ip, pkts in by_src.items():
            raw = -float(self.model.decision_function([features(pkts)])[0])
            out.append(("model", ip, 1 / (1 + math.exp(-8 * raw)), "학습한 모델 점수"))
        return out

    def top(self, now=None):
        """대시보드에 보여 줄 가장 높은 점수."""
        s = self.scores(now)
        return max(s, key=lambda r: r[2]) if s else None

    def _check(self, now):
        new = []
        for kind, ip, score, why in self._scores(now):
            if score >= self.threshold and (kind, ip) not in self.alerted:
                self.alerted.add((kind, ip))
                new.append({"kind": kind, "ip": ip, "score": round(score, 2), "why": why})
        return new

    def reset(self):
        with self.lock:
            self.recent.clear()
            self.alerted.clear()


def features(pkts):
    """모델 입력 특징: [패킷 수, 바이트 합, 상대 수, 포트 수, 평균 크기, 새 연결 비율]."""
    n = len(pkts) or 1
    total = sum(p.size for p in pkts)
    return [len(pkts), total, len({p.dst for p in pkts}), len({p.dport for p in pkts}),
            total / n, sum(p.flags == "S" for p in pkts) / n]


def load_model(path):
    if not path:
        return None
    import joblib  # 모델을 쓸 때만 필요
    return joblib.load(path)

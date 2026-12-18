"""공격 패턴 재생기의 공통 틀.

real():  실제 실험망에서 우리 장비로 패킷을 천천히 보낸다 (공격자 역할 노트북에서 실행).
mock():  하드웨어 없이 같은 박자로 '가짜 패킷 기록'만 만들어 탐지기에 넣는다.
"""
import threading
import time

from .. import safety

ATTACKER_MOCK_IP = "192.168.0.66"    # 모의 모드에서 공격자 역할 주소 (실험망 바깥쪽)


class Attack:
    name = ""
    label = ""
    scenario = ""        # 대시보드 지도 재생 번호 (sample2.html의 scenarios)
    blame = "src"        # 차단할 쪽: 보낸 쪽(src) 또는 받는 쪽(dst)

    def __init__(self, config):
        self.config = config
        self.settings = safety.limit(self.name, config["attacks"][self.name])
        self.stop_event = threading.Event()
        self.sent = 0

    def wait(self):
        """다음 패킷까지 쉰다. 멈추라는 신호가 오면 True."""
        return self.stop_event.wait(self.settings["interval_s"])

    def deadline(self):
        return time.time() + self.settings["duration_s"]

    def check(self):
        """대상(또는 받는 쪽)이 안전 규칙에 맞는지 확인한다. 맞지 않으면 SafetyError."""
        return self.sink() if self.blame == "dst" else self.target()

    def stop(self):
        self.stop_event.set()

    def real(self, log):
        raise NotImplementedError

    def mock(self, emit, is_blocked):
        raise NotImplementedError

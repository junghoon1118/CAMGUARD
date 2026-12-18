"""느린 로그인 시도: 카메라 웹 페이지에 틀린 비밀번호를 띄엄띄엄 보낸다.

비밀번호 목록은 실제 사전이 아니라 시연용 몇 개뿐이다.
"""
import base64
import time
import urllib.error
import urllib.request

from .. import safety
from ..packets import Packet
from .base import Attack, ATTACKER_MOCK_IP

DEMO_GUESSES = ["admin:1234", "admin:admin", "root:root", "user:password", "admin:0000"]


class SlowLogin(Attack):
    name = "slow_login"
    label = "느린 로그인 시도"
    scenario = "E"

    def target(self):
        return safety.check_target(self.config["devices"]["camera"], self.config)

    def guesses(self):
        for i in range(self.settings["attempts"]):
            yield DEMO_GUESSES[i % len(DEMO_GUESSES)]

    def real(self, log):
        ip, end = self.target(), self.deadline()
        url = f"http://{ip}:{self.settings['port']}{self.settings['path']}"
        for guess in self.guesses():
            if self.stop_event.is_set() or time.time() > end:
                break
            req = urllib.request.Request(url, headers={
                "Authorization": "Basic " + base64.b64encode(guess.encode()).decode()})
            try:
                with urllib.request.urlopen(req, timeout=2) as r:
                    result = str(r.status)
            except urllib.error.HTTPError as e:
                result = str(e.code)
            except OSError as e:
                result = f"응답 없음 ({e.__class__.__name__})"
            self.sent += 1
            log(f"{url} 시도 {self.sent}: {result}")
            if self.wait():
                break

    def mock(self, emit, is_blocked):
        ip, end = self.target(), self.deadline()
        port = self.settings["port"]
        for i, _ in enumerate(self.guesses()):
            if self.stop_event.is_set() or time.time() > end:
                break
            blocked = is_blocked(ATTACKER_MOCK_IP)
            emit(Packet(ATTACKER_MOCK_IP, ip, "TCP", 41000 + i, port, 60, "S", dropped=blocked))
            emit(Packet(ATTACKER_MOCK_IP, ip, "TCP", 41000 + i, port, 220, "", "login", dropped=blocked))
            if not blocked:   # 카메라가 '비밀번호 틀림(401)'으로 답한다
                emit(Packet(ip, ATTACKER_MOCK_IP, "TCP", port, 41000 + i, 180, "", "401"))
            self.sent += 1
            if self.wait():
                break

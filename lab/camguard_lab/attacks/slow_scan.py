"""느린 포트 스캔: 몇 초에 포트 하나씩 '열려 있나' 두드려 본다 (TCP 연결 시도 1번)."""
import socket
import time

from .. import safety
from ..packets import Packet
from .base import Attack, ATTACKER_MOCK_IP


class SlowScan(Attack):
    name = "slow_scan"
    label = "느린 포트 스캔"
    scenario = "F"

    def target(self):
        return safety.check_target(self.config["devices"]["camera"], self.config)

    def real(self, log):
        ip, end = self.target(), self.deadline()
        for port in self.settings["ports"]:
            if self.stop_event.is_set() or time.time() > end:
                break
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(1.0)
            try:
                state = "열림" if s.connect_ex((ip, port)) == 0 else "닫힘"
            except OSError as e:
                state = f"응답 없음 ({e.__class__.__name__})"
            finally:
                s.close()
            self.sent += 1
            log(f"{ip}:{port} {state}")
            if self.wait():
                break

    def mock(self, emit, is_blocked):
        ip, end = self.target(), self.deadline()
        for port in self.settings["ports"]:
            if self.stop_event.is_set() or time.time() > end:
                break
            emit(Packet(ATTACKER_MOCK_IP, ip, "TCP", 40000 + port, port, 60, "S",
                        dropped=is_blocked(ATTACKER_MOCK_IP)))
            self.sent += 1
            if self.wait():
                break

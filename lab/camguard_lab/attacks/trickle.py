"""조금씩 데이터 빼가기 흉내: 실험망 안의 장치가 바깥 sink로 작은 조각을 천천히 보낸다.

보내는 내용은 영상이 아니라 무작위 바이트다. 받는 쪽은 설정의 sink(우리 노트북)로 고정.
ESP32-CAM은 이 프로그램을 돌릴 수 없어서, 실험망 안의 '가짜 카메라' 역할 장치(노트북이나
두 번째 라즈베리파이)에서 실행한다.
"""
import os
import socket
import time

from .. import safety
from ..packets import Packet
from .base import Attack

MOCK_INSIDE_IP = "192.168.50.192"   # 모의 모드: 카메라가 새는 것처럼 보이게 한다


class Trickle(Attack):
    name = "trickle"
    label = "조금씩 데이터 빼가기"
    scenario = "D2"
    blame = "dst"

    def sink(self):
        sink = self.config["sink"]
        return safety.check_sink(sink["ip"], sink["port"], self.config), int(sink["port"])

    def real(self, log):
        ip, port = self.sink()
        end, size = self.deadline(), self.settings["chunk_bytes"]
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            while not self.stop_event.is_set() and time.time() < end:
                try:
                    s.sendto(os.urandom(size), (ip, port))
                    self.sent += 1
                    if self.sent % 10 == 0:
                        log(f"{ip}:{port}로 {self.sent * size} 바이트 보냄")
                except OSError as e:
                    log(f"보내기 실패 ({e.__class__.__name__}) - 차단되었을 수 있음")
                if self.wait():
                    break
        finally:
            s.close()

    def mock(self, emit, is_blocked):
        ip, port = self.sink()
        end, size = self.deadline(), self.settings["chunk_bytes"]
        while not self.stop_event.is_set() and time.time() < end:
            emit(Packet(MOCK_INSIDE_IP, ip, "UDP", 50000, port, size + 28,
                        dropped=is_blocked(ip)))
            self.sent += 1
            if self.wait():
                break

import time
from dataclasses import dataclass, field, asdict


@dataclass
class Packet:
    """탐지기가 보는 패킷 요약. 내용(영상)은 보지 않고 머리 정보만 쓴다."""
    src: str
    dst: str
    proto: str = "TCP"
    sport: int = 0
    dport: int = 0
    size: int = 60
    flags: str = ""          # "S" = 새 연결 시도
    note: str = ""           # 예: "401" (로그인 실패 응답)
    ts: float = field(default_factory=time.time)
    dropped: bool = False    # 방화벽이 버린 패킷

    def to_dict(self):
        return asdict(self)

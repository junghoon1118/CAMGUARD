"""실제 패킷 수집 (라즈베리파이에서 실행, root 필요). scapy로 머리 정보만 읽는다.

하드웨어 시험 전: 인터페이스 이름(wlan0/eth0)과 카메라 웹 응답 형식은 실기기에서 확인 필요.
"""
from .packets import Packet


def sniff(interface, on_packet, stop_event):
    from scapy.all import IP, TCP, UDP, Raw, sniff as scapy_sniff

    def handle(pkt):
        if IP not in pkt:
            return
        ip = pkt[IP]
        p = Packet(ip.src, ip.dst, "IP", size=len(pkt), ts=float(pkt.time))
        if TCP in pkt:
            t = pkt[TCP]
            p.proto, p.sport, p.dport = "TCP", t.sport, t.dport
            p.flags = "S" if t.flags == "S" else ""
            if Raw in pkt and bytes(pkt[Raw].load[:12]).startswith(b"HTTP/1."):
                p.note = bytes(pkt[Raw].load[9:12]).decode(errors="ignore")   # 응답 코드 (401 등)
        elif UDP in pkt:
            u = pkt[UDP]
            p.proto, p.sport, p.dport = "UDP", u.sport, u.dport
        on_packet(p)

    scapy_sniff(iface=interface, prn=handle, store=False, filter="ip",
                stop_filter=lambda _: stop_event.is_set())

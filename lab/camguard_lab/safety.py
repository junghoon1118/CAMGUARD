"""안전장치. 모든 공격 재생기는 실행 전에 여기를 통과해야 한다.

- 대상은 LAB_NET(192.168.50.0/24) 안, 그리고 설정에 등록된 우리 장비여야 한다.
  LAB_NET은 코드에 고정되어 있어 설정 파일로 넓힐 수 없다.
- 속도와 횟수에 상한을 둔다. 장비를 멈추게 하는 세기는 낼 수 없다.
"""
import ipaddress

LAB_NET = ipaddress.ip_network("192.168.50.0/24")

# 강도 상한 (설정값이 이보다 세면 상한으로 눌러 둔다)
MIN_INTERVAL_S = {"slow_scan": 0.5, "slow_login": 1.0, "trickle": 0.2}
MAX_PORTS = 100
MAX_LOGIN_ATTEMPTS = 50
MAX_CHUNK_BYTES = 2048
MAX_DURATION_S = 300


class SafetyError(Exception):
    pass


def in_lab(ip):
    try:
        return ipaddress.ip_address(ip) in LAB_NET
    except ValueError:
        return False


def check_target(ip, config):
    """공격 대상 확인: 실험망 안 + 등록된 우리 장비."""
    if not in_lab(ip):
        raise SafetyError(f"{ip}는 실험망({LAB_NET}) 밖이라 실행하지 않습니다.")
    if ip not in config["devices"].values():
        raise SafetyError(f"{ip}는 설정에 등록된 우리 장비가 아니라 실행하지 않습니다.")
    return ip


def check_sink(ip, port, config):
    """데이터 빼가기 흉내의 받는 쪽: 설정의 sink와 같고 사설 주소여야 한다."""
    sink = config["sink"]
    if ip != sink["ip"] or int(port) != int(sink["port"]):
        raise SafetyError("받는 쪽은 설정의 sink로만 보낼 수 있습니다.")
    if not ipaddress.ip_address(ip).is_private:
        raise SafetyError(f"{ip}는 사설 주소가 아니라 보내지 않습니다.")
    return ip


def limit(attack, settings):
    """설정값을 안전 상한 안으로 맞춘 사본을 돌려준다."""
    s = dict(settings)
    s["interval_s"] = max(float(s.get("interval_s", 1.0)), MIN_INTERVAL_S[attack])
    if "ports" in s:
        s["ports"] = [int(p) for p in s["ports"]][:MAX_PORTS]
    if "attempts" in s:
        s["attempts"] = min(int(s["attempts"]), MAX_LOGIN_ATTEMPTS)
    if "chunk_bytes" in s:
        s["chunk_bytes"] = min(int(s["chunk_bytes"]), MAX_CHUNK_BYTES)
    s["duration_s"] = min(float(s.get("duration_s", MAX_DURATION_S)), MAX_DURATION_S)
    return s

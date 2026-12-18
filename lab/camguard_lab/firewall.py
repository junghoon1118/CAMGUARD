"""자동 차단. 게이트웨이(라즈베리파이)의 방화벽에 CAMGUARD 전용 규칙 묶음을 만들어 쓴다.

전용 체인만 건드리므로 '초기화'를 눌러도 다른 방화벽 규칙은 그대로다.
허용 목록(게이트웨이, 카메라, 내 휴대폰)은 절대 막지 않는다.
dry_run이면 명령을 실행하지 않고 기록만 한다 (모의 모드, 하드웨어 없을 때).
"""
import ipaddress
import subprocess
import threading
import time

CHAIN = "CAMGUARD"


class Firewall:
    def __init__(self, config, dry_run=True, log=print):
        self.never = set(config["allowlist"]) | set(config.get("allowed_viewers", []))
        self.dry_run = dry_run
        self.log = log
        self.blocked = {}          # ip -> 차단한 시각
        self.lock = threading.Lock()
        if not dry_run:
            self._setup()

    def _run(self, *args, check=True):
        cmd = ["iptables", *args]
        if self.dry_run:
            self.log("[dry-run] " + " ".join(cmd))
            return 0
        return subprocess.run(cmd, check=check, capture_output=True).returncode

    def _setup(self):
        self._run("-N", CHAIN, check=False)
        for hook in ("FORWARD", "INPUT"):
            if self._run("-C", hook, "-j", CHAIN, check=False) != 0:
                self._run("-I", hook, "1", "-j", CHAIN)

    def rules(self, ip):
        """화면에 보여 줄 실제 차단 명령."""
        return [f"iptables -A {CHAIN} -s {ip} -j DROP", f"iptables -A {CHAIN} -d {ip} -j DROP"]

    def is_blocked(self, ip):
        return ip in self.blocked

    def block(self, ip):
        ipaddress.ip_address(ip)   # 주소 형식이 아니면 여기서 멈춘다
        if ip in self.never:
            self.log(f"{ip}는 허용 목록이라 막지 않습니다.")
            return False
        with self.lock:
            if ip in self.blocked:
                return False
            self._run("-A", CHAIN, "-s", ip, "-j", "DROP")
            self._run("-A", CHAIN, "-d", ip, "-j", "DROP")
            self.blocked[ip] = time.time()
        return True

    def unblock(self, ip):
        with self.lock:
            if ip not in self.blocked:
                return False
            self._run("-D", CHAIN, "-s", ip, "-j", "DROP", check=False)
            self._run("-D", CHAIN, "-d", ip, "-j", "DROP", check=False)
            del self.blocked[ip]
        return True

    def clear(self):
        with self.lock:
            self._run("-F", CHAIN, check=False)
            self.blocked.clear()

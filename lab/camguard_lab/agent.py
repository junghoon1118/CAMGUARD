"""공격자 역할 장치에서 돌리는 작은 서버. 게이트웨이의 부탁을 받아 공격 패턴을 재생한다.

- outside 역할(실험망 바깥쪽 노트북): 느린 포트 스캔, 느린 로그인 시도 + 데이터 받는 sink
- inside 역할(실험망 안의 가짜 카메라 장치): 조금씩 데이터 빼가기

실행: python -m camguard_lab.agent --config config.json [--sink]
"""
import argparse
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import BANNER, config as config_mod
from .attacks import ATTACKS

state = {"attack": None, "log": []}


def log(text):
    print(text)
    state["log"] = (state["log"] + [text])[-50:]


class Handler(BaseHTTPRequestHandler):
    config = None

    def log_message(self, *args):
        pass

    def _json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        a = state["attack"]
        self._json({"attack": a.name if a else None, "sent": a.sent if a else 0, "log": state["log"]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if state["attack"]:
            state["attack"].stop()
        if self.path == "/stop":
            return self._json({"ok": True})
        if self.path != "/start" or body.get("attack") not in ATTACKS:
            return self._json({"error": "알 수 없는 요청"}, 400)
        try:
            attack = ATTACKS[body["attack"]](self.config)
            attack.check()   # 안전 확인 (실패하면 거절)
        except Exception as e:
            return self._json({"error": str(e)}, 400)
        state["attack"] = attack

        def run():
            try:
                log(f"{attack.label} 시작")
                attack.real(log)
                log(f"{attack.label} 끝 (보낸 횟수 {attack.sent})")
            except Exception as e:
                log(f"{attack.label} 중단: {e}")

        threading.Thread(target=run, daemon=True).start()
        self._json({"ok": True})


def run_sink(port):
    """trickle이 보내는 조각을 받아 버린다 (저장하지 않음)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", port))
    total = 0
    while True:
        data, _ = s.recvfrom(4096)
        total += len(data)
        if total // 5000 != (total - len(data)) // 5000:
            log(f"sink: 지금까지 {total} 바이트 받음")


def main():
    ap = argparse.ArgumentParser(description="CAM GUARD 실험실 공격자 역할 agent")
    ap.add_argument("--config")
    ap.add_argument("--port", type=int, default=8100)
    ap.add_argument("--sink", action="store_true", help="데이터 받는 쪽(sink)도 함께 실행")
    args = ap.parse_args()
    print(BANNER)
    Handler.config = config_mod.load(args.config)
    if args.sink:
        threading.Thread(target=run_sink, args=(Handler.config["sink"]["port"],), daemon=True).start()
    print(f"agent 대기 중: 포트 {args.port}")
    ThreadingHTTPServer(("0.0.0.0", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()

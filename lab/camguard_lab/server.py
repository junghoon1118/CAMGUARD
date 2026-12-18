"""게이트웨이 웹 서버: 대시보드 파일 + 실험실 API + 실시간 이벤트(SSE).

실행 (하드웨어 없이):  python -m camguard_lab.server --mock
실행 (라즈베리파이):   sudo python3 -m camguard_lab.server --config config.json
그다음 브라우저에서 http://<게이트웨이 주소>:8000/sample2.html 을 연다.
"""
import argparse
import json
import os
import queue
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from . import BANNER, config as config_mod
from .lab import Lab

SITE = os.path.dirname(config_mod.HERE)   # 저장소 최상위 (sample2.html이 있는 곳)


class Handler(SimpleHTTPRequestHandler):
    lab: Lab = None

    def log_message(self, *args):
        pass

    def _json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        if self.path == "/api/status":
            return self._json(self.lab.status())
        if self.path == "/api/devices":
            return self._json(self.lab.devices())
        if self.path == "/api/log":
            return self._json(self.lab.read_log())
        if self.path == "/api/stream":
            return self._stream()
        return super().do_GET()

    def do_POST(self):
        lab, body = self.lab, self._body()
        try:
            if self.path == "/api/attack/start":
                lab.start_attack(body.get("name", ""))
            elif self.path == "/api/attack/stop":
                lab.stop_attack()
            elif self.path == "/api/autoblock":
                lab.set_autoblock(body.get("on", True))
            elif self.path == "/api/unblock":
                lab.unblock(body.get("ip", ""))
            elif self.path == "/api/reset":
                lab.reset()
            else:
                return self._json({"error": "없는 주소"}, 404)
        except Exception as e:   # 안전장치 거절 등은 화면에 그대로 보여 준다
            return self._json({"error": str(e)}, 400)
        return self._json(lab.status())

    def _stream(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        q = self.lab.subscribe()
        try:
            self.wfile.write(f"data: {json.dumps({'type': 'status', **self.lab.status()}, ensure_ascii=False)}\n\n".encode())
            while True:
                try:
                    msg = q.get(timeout=15)
                    self.wfile.write(f"data: {msg}\n\n".encode())
                except queue.Empty:
                    self.wfile.write(b": ping\n\n")
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            self.lab.unsubscribe(q)


def main():
    ap = argparse.ArgumentParser(description="CAM GUARD 게이트웨이 실험실 서버")
    ap.add_argument("--config")
    ap.add_argument("--mock", action="store_true", help="하드웨어 없이 가짜 패킷으로 실행 (방화벽은 기록만)")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    print(BANNER)
    lab = Lab(config_mod.load(args.config), mock=args.mock)
    lab.run_background()
    Handler.lab = lab
    server = ThreadingHTTPServer((args.host, args.port), partial(Handler, directory=SITE))
    print(f"{'모의' if args.mock else '실제'} 모드로 실행")
    print(f"  실시간 화면: http://localhost:{args.port}/live.html")
    print(f"  3D 대시보드: http://localhost:{args.port}/sample2.html")
    server.serve_forever()


if __name__ == "__main__":
    main()

# 오류 해결 기록

작업하면서 만난 오류와 해결 방법을 모읍니다. 같은 오류를 다시 만나면 여기부터 봅니다.
형식: **문제 / 원인 / 해결 방법** (해결 못 했으면 "미해결")

---

## 1. Claude(웹)에서 CAMGUARD 저장소로 push가 거부됨
- **날짜**: 2026-12-18
- **문제**: 클라우드의 Claude가 저장소를 읽는 것(clone)은 되지만, 변경 내용을 올리는 것(push)과 PR 만들기는 거부됨.
- **원인**: 이 저장소에 Claude GitHub App이 설치되어 있지 않아서, Claude에게 쓰기 권한이 없음.
- **해결 방법**: (진행 중) https://github.com/apps/claude/installations/select_target 에서 Claude GitHub App을 CAMGUARD 저장소에 설치하면 해결됨. 설치 전까지는 문서 파일을 따로 전달해서 정훈님 컴퓨터에서 올림.

## 2. 정훈님 PC에서 `claude` 명령어가 실행되지 않음
- **날짜**: 2026-12-18
- **문제**: `claude plugin list`를 실행하면 "명령어를 찾을 수 없음" 오류가 남.
- **원인**: Claude가 데스크톱 앱으로만 설치되어 있어서 Claude Code CLI가 PATH에 없음.
- **해결 방법**: 명령어 대신 설정 파일(`~/.claude/settings.json`, `~/.claude/plugins`)과 claude.ai 계정의 플러그인 목록을 직접 확인함.

## 3. 정훈님 PC에서 `codex` 명령어가 실행되지 않음
- **날짜**: 2026-12-18
- **문제**: 터미널에서 `codex`를 입력하면 실행되지 않음. Node/npm도 없음.
- **원인**: Codex가 Microsoft Store 앱으로 설치되어 `C:\Program Files\WindowsApps\OpenAI.Codex_...\app\resources\codex.exe` 안에만 있고 PATH에 등록되지 않음.
- **해결 방법**: 앱 안의 codex.exe를 직접 실행해서 확인함 (버전 0.178.0-alpha.5, ChatGPT 계정으로 로그인됨). 터미널에서 쓰려면 PATH 등록 또는 Node.js 설치 후 `npm i -g @openai/codex`가 필요함 (미해결, 사용자 결정 대기).

## 4. Claude Code에 Codex 플러그인이 설치되어 있지 않음
- **날짜**: 2026-12-18
- **문제**: Codex 플러그인을 설치했다고 생각했지만 Claude 쪽 설정, 계정 플러그인 목록, Codex 쪽 플러그인 어디에도 두 AI를 잇는 플러그인이 없음.
- **원인**: (추정) 설치 과정이 중간에 끝났거나, 다른 PC나 다른 계정에 설치됨.
- **해결 방법**: 미해결. Claude Code에 Codex 플러그인을 다시 설치해야 함 (사용자 결정 대기).

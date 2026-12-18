# 오류 해결 기록

작업하면서 만난 오류와 해결 방법을 모읍니다. 같은 오류를 다시 만나면 여기부터 봅니다.
형식: **문제 / 원인 / 해결 방법** (해결 못 했으면 "미해결")

---

## 1. Claude(웹)에서 CAMGUARD 저장소로 push가 거부됨
- **날짜**: 2026-12-18
- **문제**: 클라우드의 Claude가 저장소를 읽는 것(clone)은 되지만, 변경 내용을 올리는 것(push)과 PR 만들기는 거부됨.
- **원인**: 이 저장소에 Claude GitHub App이 설치되어 있지 않아서, Claude에게 쓰기 권한이 없음.
- **해결 방법**: https://github.com/apps/claude/installations/select_target 에서 Claude GitHub App을 CAMGUARD 저장소에 설치함. 그 뒤 다시 push하니 성공해서 PR #1을 올림. (해결)

## 2. 정훈님 PC에서 `claude` 명령어가 실행되지 않음
- **날짜**: 2026-12-18
- **문제**: `claude plugin list`를 실행하면 "명령어를 찾을 수 없음" 오류가 남.
- **원인**: Claude가 데스크톱 앱으로만 설치되어 있어서 Claude Code CLI가 PATH에 없음.
- **해결 방법**: 점검은 설정 파일(`~/.claude/settings.json`, `~/.claude/plugins`)을 직접 읽어서 함. 플러그인 설치는 데스크톱 앱 안에 있는 claude.exe를 직접 실행해서 함.
  위치: `%LOCALAPPDATA%\Claude-Data\claude_<id>\claude-code\<버전>\...\claude.exe` (앱 업데이트 시 버전 폴더가 바뀜)
  평소에는 Claude Code 입력창의 `/plugin` 명령을 쓰면 되므로 CLI가 꼭 필요하지 않음. (해결)

## 3. 정훈님 PC에서 `codex` 명령어가 실행되지 않음
- **날짜**: 2026-12-18
- **문제**: 터미널에서 `codex`를 입력하면 실행되지 않음. Node/npm도 없음.
- **원인**: Codex가 Microsoft Store 앱으로 설치되어 `C:\Program Files\WindowsApps\OpenAI.Codex_...\app\resources\codex.exe` 안에만 있고 PATH에 등록되지 않음.
- **해결 방법**: 앱 안의 codex.exe를 직접 실행해서 확인함
  ```powershell
  & "C:\Program Files\WindowsApps\OpenAI.Codex_<버전>_x64__2p2nqsd0c76g0\app\resources\codex.exe" login status
  ```
  (앱이 업데이트되면 `<버전>` 폴더 이름이 바뀜.) (버전 0.178.0-alpha.5, ChatGPT 계정으로 로그인됨). 이후 Node.js를 설치하고 `npm install -g @openai/codex`로 Codex CLI 0.179.0을 설치해서 터미널에서 `codex`가 실행됨. (해결)

## 4. Claude Code에 Codex 플러그인이 설치되어 있지 않음
- **날짜**: 2026-12-18
- **문제**: Codex 플러그인을 설치했다고 생각했지만 Claude 쪽 설정, 계정 플러그인 목록, Codex 쪽 플러그인 어디에도 두 AI를 잇는 플러그인이 없음.
- **확인 내용**: Claude 플러그인 카탈로그에서 "codex"로 찾으면 디자인 도구 Codesign만 나옴(OpenAI Codex 아님). Codex 설정(`~/.codex/config.toml`)에는 browser, documents 같은 OpenAI 기본 플러그인만 켜져 있음.
- **원인**: (추정) 설치 과정이 중간에 끝났거나, 다른 PC나 다른 계정에 설치됨.
- **해결 방법**: 공식 플러그인 `codex@openai-codex`(openai/codex-plugin-cc) v1.0.6을 설치함. `/codex:setup` 점검 결과 `"ready": true`. (해결)

## 5. 플러그인 마켓플레이스 추가 실패 ("Command 'git' not found")
- **날짜**: 2026-12-18
- **문제**: `claude plugin marketplace add openai/codex-plugin-cc` 실행 시 git을 찾을 수 없다는 오류.
- **원인**: 플러그인을 GitHub에서 git clone으로 받아오는데 PC에 Git이 설치되어 있지 않음.
- **실제 오류 메시지**: `Failed to clone marketplace repository: Command 'git' not found`
- **해결 방법**: `winget install --id Git.Git -e`로 Git 2.56.1을 설치하고 다시 실행해서 성공. (해결)

## 6. 설치 직후 `node`, `codex` 명령을 인식하지 못함
- **날짜**: 2026-12-18
- **문제**: Node.js, Codex CLI 설치가 끝났는데 명령어가 실행되지 않음.
- **원인**: 이미 열려 있던 터미널은 설치 전의 PATH를 그대로 씀.
- **해결 방법**: 새 터미널을 열거나, 현재 창에서 PATH를 다시 불러오면 됨. (해결)
  ```powershell
  $env:PATH = [Environment]::GetEnvironmentVariable('PATH','Machine') + ';' + [Environment]::GetEnvironmentVariable('PATH','User')
  ```

## 7. 플러그인 점검 중 Node DEP0190 경고
- **날짜**: 2026-12-18
- **문제**: `/codex:setup` 실행 중 Node DEP0190 경고가 출력됨.
- **원인**: 플러그인 내부 코드가 Node 최신 버전에서 바뀔 예정인 방식을 씀.
- **해결 방법**: 동작에는 문제없어서 그대로 둠. 플러그인 업데이트 시 사라질 것으로 보임 (추정).

## 8. OneDrive 폴더 삭제 시 권한 오류
- **날짜**: 2026-12-18
- **문제**: OneDrive 바탕 화면의 빈 `docs` 폴더를 `Remove-Item`으로 지우려 하자 "You do not have sufficient access rights" 오류.
- **원인**: OneDrive가 동기화 중인 폴더라 일반 삭제 명령이 막힘.
- **해결 방법**: Windows 휴지통으로 보내는 방식으로 지움 (휴지통에서 복원 가능). 이런 문제 때문에 저장소는 OneDrive 밖(`%USERPROFILE%\CAMGUARD`)에 두기로 함. (해결)

## 9. Windows PowerShell에서 Tailscale 설치 명령 실패 ("'sh' 용어가 ... 인식되지 않습니다")
- **날짜**: 2026-12-18
- **문제**: PowerShell에서 `curl -fsSL https://tailscale.com/install.sh | sh` 실행 시 `sh`를 찾을 수 없다는 오류(CommandNotFoundException).
- **원인**: 이 명령은 리눅스(라즈베리파이)용 설치 스크립트임. Windows PowerShell에는 `sh`가 없음.
- **해결 방법**:
  - Windows PC: https://tailscale.com/download/windows 에서 설치하거나 `winget install Tailscale.Tailscale`
  - 라즈베리파이: 라즈베리파이 터미널(SSH 접속 포함)에서 `curl -fsSL https://tailscale.com/install.sh | sh` 실행
  - 교훈: 명령어를 실행하기 전에 그게 **어느 기기용(Windows / 라즈베리파이)** 인지 먼저 확인

## 참고: Claude Code 대화에서 `/codex:` 명령이 안 보일 때
- 원인: 플러그인은 대화가 시작될 때 읽어 들임. 설치 전에 열려 있던 대화에서는 안 보일 수 있음.
- 해결: 새 대화를 열거나 `/reload-plugins`를 입력.

## 참고: Codex 플러그인 명령 (Claude Code 입력창)
- `/codex:review`: 현재 변경 사항 코드 리뷰
- `/codex:adversarial-review`: 더 깐깐한(반박형) 리뷰
- `/codex:rescue`: 막힌 문제를 Codex에 넘김
- `/codex:status`, `/codex:result`, `/codex:cancel`: 작업 상태, 결과, 취소
- `/codex:setup`: 연결 상태 점검

> 이 문서는 2026-12-18에 정훈님 PC의 `docs/ISSUES.md`(ISSUE-001~007) 내용을 합친 것입니다. 오류 기록은 이 파일 하나에만 적습니다.

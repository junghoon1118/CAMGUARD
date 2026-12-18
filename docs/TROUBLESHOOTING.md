# 오류 해결 기록

작업하면서 만난 오류와 해결 방법을 모읍니다. 같은 오류를 다시 만나면 여기부터 봅니다.
형식: **문제 / 원인 / 해결 방법** (해결 못 했으면 "미해결")

---

## 1. Claude(웹)에서 CAMGUARD 저장소로 push가 거부됨
- **날짜**: 2026-12-18
- **문제**: 클라우드의 Claude가 저장소를 읽는 것(clone)은 되지만, 변경 내용을 올리는 것(push)과 PR 만들기는 거부됨.
- **원인**: 이 저장소에 Claude GitHub App이 설치되어 있지 않아서, Claude에게 쓰기 권한이 없음.
- **해결 방법**: (진행 중) https://github.com/apps/claude/installations/select_target 에서 Claude GitHub App을 CAMGUARD 저장소에 설치하면 해결됨. 설치 전까지는 문서 파일을 따로 전달해서 정훈님 컴퓨터에서 올림.

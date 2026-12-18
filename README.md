# CAM GUARD

집 안 IoT 카메라의 **네트워크 통신(패킷)** 을 지켜보다가 평소와 다른 통신(영상 유출, 원격 조종, 침입 시도 등)을 탐지하고 차단하는 졸업작품입니다. 영상 내용이 아니라 **통신 모양**을 분석합니다.

## 구성
```
[카메라] ──> [게이트웨이: Raspberry Pi 4] ──> [공유기] ──> 인터넷
                  │  패킷 캡처 → 특징 추출 → 이상 점수 계산 → 차단
                  └──> [대시보드(웹)] : 3D 집 지도에 상태 표시
```
- 탐지(계획): Isolation Forest(전송량 이상), Suricata 규칙(원격 조종, 포트 스캔), 허용 목록, 주기 분석 등
- 학습: 정상 트래픽만으로 학습하는 방식 (2026-12 기준 진행 중)

## 저장소 파일
| 파일 | 내용 |
|---|---|
| `index.html` | 대시보드 샘플 1 |
| `sample2.html` | 대시보드 샘플 2: 3D 집 지도, 장치별 방 이동, 줌 전환, 시나리오 실험실 ([바로 보기](https://junghoon1118.github.io/CAMGUARD/sample2.html)) |
| `AGENTS.md`, `CLAUDE.md` | Claude와 Codex가 따르는 작업 규칙 |

대시보드는 아직 **예시 데이터**입니다. 모델, 패킷 캡처, 라즈베리파이 코드는 아직 없습니다.

## 진행 상황 (요약)
| 기능 | 상태 |
|---|---|
| 대시보드 샘플 1, 2 | 완료 (예시 데이터) |
| 정상 트래픽 수집 | 진행 중 |
| 이상 탐지 모델 | 시작 전 |
| 공격 시나리오 재현 | 시작 전 |
| 라즈베리파이 ↔ 대시보드 연결 | 시작 전 |

## 자세한 문서 (구글 드라이브)
- [CAM GUARD 문서 폴더](https://drive.google.com/drive/folders/1f8ZeYpxXDzfnrLt6pC9NNOvvnrBZ_Uem)
- [프로젝트 설명](https://docs.google.com/document/d/1NJyv4AHkfCfNgGZL2TcZAwEoXPN-yXd0jKqz_Qh8cpI/edit)
- [진행 기록](https://docs.google.com/document/d/1lmMg4XPdIoy9j1RtcLEmr-tWDrjSrLjW0lbU0izK4Mo/edit): 진행 상황, 결정 기록, Codex 검토 기록
- [오류 해결 기록](https://docs.google.com/document/d/1OzUosYEAktqYn0OjGOT0piY9FDKL5AMS2YvncdCJhvE/edit): 문제 / 원인 / 해결 방법

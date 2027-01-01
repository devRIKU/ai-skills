# koosha-ai-reels-production — 공개판

한국어 릴스 제작 지침, 독립 참조 문서, 실측 디자인 토큰, 읽기 전용 납품 검사기다. [SKILL.md](SKILL.md)부터 읽는다. 전체 자동 영상 생성기나 고객 제작 파일 묶음이 아니다.

## 포함 파일
- `SKILL.md`: 작업 순서와 완료 기준.
- `references/editorial-explainer-style.md`: 네이비·민트 정보 위계와 독립 구현 원리.
- `references/bubble-lettering-fit.md`: 말풍선 몸통·잉크·강조·변환 검수.
- `references/layered-storyboard.md`: 원본 충실도, 레이어 계약, 교환·재현 검수.
- `references/character-acting.md`: 기존 포즈, i2v 파일럿, 매트·역변환.
- `references/production-qa.md`: 모션·음성·SFX·검수 상태의 구분.
- `references/safe-approval-and-rights.md`: 승인·광고 주장·자산 권리·공개 경계.
- `templates/editorial-explainer/tokens.json`: 원본 레시피의 색·타입·기하 수치.
- `scripts/verify_delivery.py`, `scripts/test_verify_delivery.py`: 기술 검사와 테스트.

## 검수 CLI

필수: Python 3.9+, PATH의 `ffmpeg`와 `ffprobe`. 파이썬 패키지 설치, API 키, 계정, 네트워크가 필요하지 않다. 스크립트는 로컬 파일을 읽고 FFmpeg 분석 결과를 출력하며 입력 파일을 고치지 않는다. FFmpeg 입력 프로토콜을 `file,pipe`로 제한한다. 신뢰하지 않는 미디어는 최신 FFmpeg와 격리 환경에서 다룬다.

아래 명령은 이 폴더 기준이다. `python`이 없고 `python3`이 설치된 환경에서는 그 실행 파일명을 사용한다.

```sh
python -B scripts/test_verify_delivery.py -v
python -B scripts/verify_delivery.py master.mp4 --width 1080 --height 1920 --fps 30 --frames 300
python -B scripts/verify_delivery.py revised.mp4 --width 1080 --height 1920 --fps 30 --frames 300 --max-true-peak -1 --same-video-as previous.mp4
```

- 계약의 폭·높이·fps·프레임 수는 필수다. 분수 fps는 `30000/1001`처럼 쓴다.
- `--max-true-peak` 기본값은 `-1.0` dBTP다. 작업용 기술 상한이지 플랫폼 인증 기준이 아니다.
- 첫 번째 커버가 아닌 영상과 첫 오디오 스트림을 검사한다. 다중 영상/오디오 전부를 검사하는 도구가 아니다.
- ffprobe의 프레임 수·보고 fps·영상 길이(반 프레임 허용오차)를 계약과 대조하고, 선택한 영상+오디오를 실제 전체 디코드한다. `-xerror`로 디코드 오류를 실패 처리한다.
- `loudnorm`의 **입력** LUFS/true peak를 실제 측정한다. 필터 결과는 null 출력으로 버리며 납품 파일에 정규화·믹싱을 적용하지 않는다. 완전 무음/비유한 측정값을 거절한다.
- `--same-video-as`는 H.264 elementary stream SHA-256 비교다. 음향만 바꾼 경우에 사용한다. 컨테이너 바이트, 타임스탬프, 전체 픽셀/음성 동일성을 보장하지 않는다. 비교 스트림을 메모리에 읽으므로 짧은 릴스용이다.
- 성공: JSON의 `passed: true`, 종료코드 0. 검사 실패: `passed: false`, 종료코드 1. CLI 문법 오류는 argparse 종료코드 2다.
- JSON에 로컬 입력 경로가 들어간다. 보고서를 공개할 때 경로·파일명도 익명화한다.

## 테스트와 한계

메타데이터 fixture는 실제 미디어 실측이 아니다. 테스트의 mock은 subprocess 옵션 경계를 확인할 뿐 디코드 성공을 증명하지 않는다. 실제 파일에는 위 검수 CLI를 따로 실행한다. 통합 테스트는 FFmpeg의 `lavfi`, `libx264`, AAC 인코더와 `loudnorm` 필터로 로컬 색상/톤/무음 테스트 영상을 만들고 실제 검수 CLI를 실행한다. 임시 파일은 테스트 종료 후 삭제하며 고객 자료를 쓰지 않는다. FFmpeg/ffprobe가 없으면 통합 테스트는 SKIP되므로 전체 기술 경로가 검증됐다고 보고하지 않는다. 도구는 있지만 필요한 인코더/필터가 없으면 실제 실패로 표시한다.

기술 PASS는 일정 프레임 간격의 엄밀한 검증, 영상/음성 동기, 음성 내용 정확성, SFX 청취, 글자 가독성, 손/매트 품질, 미적 채택, 광고 근거, 플랫폼 UI 검사를 대신하지 않는다. [QA 상태표](references/production-qa.md)를 별도로 작성한다.

## 재사용·라이선스

지침과 보조 코드는 MIT다. `Gmarket Sans`/`GmarketBold.ttf` 표기는 원래 레시피의 서체 명세이며 폰트 파일은 포함하지 않는다. 사용자가 권리를 확인해 별도 공급하거나 대체 서체의 실제 줄바꿈·잉크를 다시 측정해야 한다. 고객 기획안·폰트·음성·영상·이미지에는 이 코드 라이선스가 자동 적용되지 않는다.

원본의 특정 고객/주문/거래/프로젝트 경로/음성 식별자·미공개 제작 자료는 포함하지 않는다. 유료 생성·구독·외부 발송·공개는 별도 승인 대상이며 스크립트에 인증/API/업로드 기능은 없다.

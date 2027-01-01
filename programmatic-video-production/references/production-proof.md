# 제작 증빙과 렌더링 경로

## 입력부터 장면까지 추적

- 입력마다 별도 ID, 원본 파일명, 디코딩 크기, SHA256, 권리 상태를 기록한다. 확장자가 실제 포맷을 보장하지 않으므로 이미지를 디코딩한다.
- 번호 연락 시트(contact sheet)를 만들고 모든 원본을 개별 확인한다. 작은 문구는 확대하되 없는 디테일을 복원했다고 주장하지 않는다.
- `verbatim_text`, `uncertain_text`, `proposed_correction`을 분리한다. 승인 원문에서 독립적으로 만든 문구 목록과 렌더러의 출력 문구를 비교한다. 렌더러가 자기 목록을 재검사하는 것은 충실도 검증이 아니다.
- 요청한 입력 ID 집합과 장면에 연결된 ID 집합을 코드로 비교한다. 이미지 개수 일치뿐 아니라 조건·단위·주석의 보존도 검사한다.
- 참고 영상을 probe하고 장면·전환의 시간 스트립을 확인한다. 정지 한 장만으로 전환 리듬을 모방했다고 하지 않는다.

## Remotion 우선 경로

복합 레이아웃, React 컴포넌트 재사용, 브라우저의 글꼴 측정, 문장별 자막, 다양한 타임라인에는 Remotion이 적합하다. 다음은 **기존 Remotion 프로젝트**의 실행 형태이며 이 패키지가 그 프로젝트나 컴포지션을 제공한다는 뜻이 아니다.

1. Node.js와 프로젝트가 잠근 의존성을 준비하고 Remotion의 현재 이용 조건을 확인한다. 설치/CLI 호출이 네트워크에 접근할 수 있으므로 오프라인 fallback과 구분한다.
2. 실제 폰트를 로드하고 폰트 로딩 완료 후 텍스트를 측정한다. 코드와 측정의 family/weight/tracking이 같아야 한다.
3. `Composition`의 width/height/fps/durationInFrames를 명세에서 설정한다. 프레임 기반 상태 평가로 임의 프레임을 재현할 수 있게 한다.
4. 장면 데이터로 배경·인물·소품·문구·CTA 컴포넌트를 구성하고 `Sequence`의 from/durationInFrames를 측정 타임라인에서 도출한다.
5. 정지 프레임을 먼저 렌더한다. 많은 스틸에는 프로그램형 렌더 API에서 bundle을 한 번 만들고 재사용하여 불필요한 반복 빌드를 피한다.
6. 최종 MP4를 렌더하고 [최종 QA](frame-audio-qa.md)를 수행한다. Pillow의 성공을 Remotion 실행 검증으로 보고하지 않는다.

예시의 진입점·컴포지션 ID는 **자신의 기존 프로젝트 값**으로 바꾼다.

```sh
npx remotion still src/index.ts Demo out/settled.png --frame=60
npx remotion render src/index.ts Demo out/final.mp4
```

공식 문서: [기초](https://www.remotion.dev/docs/), [CLI render](https://www.remotion.dev/docs/cli/render), [renderStill](https://www.remotion.dev/docs/renderer/render-still), [fitText](https://www.remotion.dev/docs/layout-utils/fit-text). 특정 버전을 이 데모에서 시험했다는 주장은 하지 않는다.

## Pillow fallback 경로

[실행 코드](../templates/render_demo.py)는 Pillow로 RGBA 의미 레이어를 만들고 정수 프레임의 절대 시간으로 평가한다. RGB 프레임을 ffmpeg 표준입력에 보내 H.264/yuv420p MP4로 인코딩한다. stdout에는 실제 probe 결과와 전 구간 디코딩 여부만 출력한다.

| 항목 | Remotion 경로 | 동봉 Pillow 데모 |
|---|---|---|
| 구성 | React/브라우저 레이아웃 | Pillow 텍스트·도형 합성 |
| 폰트 측정 | 로드 완료 후 브라우저 측정 | 지정 파일의 실제 ink bbox |
| 모션 | 프로젝트별 컴포넌트·타임라인 | 제목/패널/방향 강조의 고정 예제 |
| 음성·자막 | 별도 측정 데이터 연동 가능 | 무음, 고정 영어 예문 |
| 준비 | Node·브라우저·패키지·이용 조건 확인 | Python·Pillow·ffmpeg·폰트 |
| 동봉/검증 범위 | 절차 안내만 | 실행 가능한 렌더러와 smoke test |

데모는 일반 자막 편집기, 음성 합성기, 한글 글리프 보장 도구, 플랫폼 안전영역 판정기가 아니다. CPU 렌더 시간은 환경에 따라 달라지므로 일정 속도를 약속하지 않는다.

## 정지화면과 레이어 증빙

배경, 인물, 소품, 카드 배경, 제목, 수치, 조건, 자막, CTA를 구분하고 z-order와 좌표·크기·마스크를 기록한다. 투명 PNG의 알파·경계·손·얼굴·붙은 문자를 검사한다. 평면 그림을 조각낼 때 원래 위치에 유령 복제나 투명 구멍을 남기지 않는다.

승인 정지화면으로 레이어를 재합성해 차이를 측정한다. 차이는 픽셀 반올림인지 구성 변경인지 설명한다. 신규 생성 아트, 기존 아트 재사용, 컷아웃 변형, 실제 생성 영상은 서로 다른 기법으로 표기한다.

## 재현 가능한 전달

버전별로 입력 manifest, 승인 문구, 레이어 manifest, 프레임 타임라인, 음성/정렬(있을 때), 렌더 코드, silent master, 최종 MP4, QA를 보존한다. 폰트는 재배포 권한이 없으면 파일 대신 이름·버전·출처·해시와 사용자가 공급할 절차만 기록한다. 공개 패키지에는 실제 고객 자료나 환경의 절대경로를 포함하지 않는다. 공개 업로드는 로컬 렌더 승인과 별도로 확인한다.

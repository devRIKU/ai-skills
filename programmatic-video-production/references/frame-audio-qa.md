# 최종 프레임·오디오 QA

## 검수 종류를 섞지 않는다

| 층 | 실제 증거 | 증명하지 못하는 것 |
|---|---|---|
| 기술 | probe, full decode, 프레임/길이/스트림 검사 | 디자인·내용 정확성·청취 품질 |
| 시각 | 최종 인코딩의 장면/전환 프레임을 직접 본 기록 | 소리·실기기 UI 가림·사용자 승인 |
| 음향 측정 | LUFS, true peak, clipping, 음성/배경 구간 분석 | 발음·자연스러움·주관적 균형 |
| 전사 | STT와 독립 대본 비교 | 실제 청취·주장 입증 |
| 청취 | 전체 믹스 및 위험 구간을 실제 들은 기록 | 법적 적합성·게시 승인 |
| 승인 | 사용자가 특정 버전에 허용한 범위 | 다른 버전·게시·유료 생성의 자동 허가 |

소리를 들을 수 없는 환경에서는 **미청취**라고 보고한다. 무음 데모는 청취 QA가 해당 없다. 자동 숫자를 채우거나 “모두 통과”라는 상수를 출력하지 않는다.

## 기술 검사: 최종 파일에서

```sh
ffprobe -v error -count_frames -show_streams -show_format -of json final.mp4
ffmpeg -v error -xerror -i final.mp4 -f null -
```

해상도·픽셀 포맷·fps·duration·실제 디코딩 frame count를 명세와 비교한다. 장면 프레임 수 합과 영상 전체를 대조한다. 음성 있는 버전과 무음 버전의 stream expectation은 다르다. 분할 인코딩은 모든 segment를 검사하고 손상된 부분만 다시 만든다. 인코더가 종료 코드 0을 반환했다는 사실만으로 완성이라고 하지 않는다.

## 시각 검사: 최종 인코딩에서 추출

아래는 해당 인덱스가 존재하는 영상의 예시다. 자신의 장면 프레임 목록으로 바꾼다. 출력 디렉터리는 먼저 준비한다.

```sh
ffmpeg -n -i final.mp4 -vf "select='eq(n,0)+eq(n,15)+eq(n,30)+eq(n,60)',scale=360:-1" -fps_mode passthrough qa/frame-%03d.png
```

각 장면의 진입·극점·정지, 자막 교체, 컷 경계, 마지막 hold를 포함한다. 전체 시트뿐 아니라 위험 컷의 원본 해상도를 본다. 오래된 `-vsync` 예시에 의존하지 말고 지원되는 출력 옵션을 확인한다.

확인할 것:
- 제목 prominence, 본문/수치 위계, 실제 글리프 clipping, tofu, 문구 누락.
- 얼굴·손·bubble tail·카드·자막 충돌, alpha fringe, 잘린 몸통, 유령 복제.
- 움직이는 중요 문구의 플랫폼 UI 여백 침범. 안전영역은 게시 위치마다 확인하며 하나의 y좌표를 보편 규칙으로 쓰지 않는다.
- 모든 요청 자료·조건·단위·CTA가 승인 문구와 대응하는지.
- 고정 disclosure 및 마지막 hold의 frame-by-frame 상태. endpoint 두 장만으로 중간 invariance를 주장하지 않는다.

## 오디오가 있을 때

최종 encoded 파일의 loudness/true peak를 측정한다. `ebur128`과 true-peak 기능을 지원하는 ffmpeg build가 필요하다.

```sh
ffmpeg -hide_banner -i final.mp4 -vn -af ebur128=peak=true -f null -
```

stderr의 실제 결과를 기록한다. sample peak와 true peak는 다르다. 전체 mix STT와 대본을 비교하고 누락·발음 위험을 표시한다. 중요한 단어의 인식 결과가 상충하면 원본/최종 구간을 독립 확인한다. STT 서비스를 사용한다면 업로드·비용·개인정보 승인을 별도로 받는다.

전체 믹스를 실제 듣고 쉼의 잡음, 작은 음절 마스킹, SFX 가청성, 연결부 클릭, abrupt cut, 시작/끝 여백, 립/자막 동기를 확인한다. 측정 완료와 청취 완료를 별도 필드로 남긴다.

## 재검증과 전달

변경된 최종 버전으로 다시 추출·probe한다. 이전 버전 QA를 새 출력에 붙이지 않는다. output spec, 실제 결과, 사용한 명령, 검수한 frame index/time, 미수행 항목, 승인 버전을 기록한다. 모든 체크가 자동이라는 주장도 피한다.

[데모 회귀 테스트](../templates/test_render_demo.py)는 사용자 폰트가 있을 때 작은 실제 MP4를 만들고 probe/전체 디코딩을 실행한다. 폰트 미설정 시 skip이다. 이 테스트는 시각·청취·Remotion·한국어 출력 검증을 대신하지 않는다.

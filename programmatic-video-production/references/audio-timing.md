# 측정 음성, 옵션 배치, 믹싱

동봉 데모에는 음성·음악이 없다. 이 문서는 사용자가 권리를 가진 로컬 음성을 붙이거나 별도로 승인된 음성 제작을 수행할 때의 절차다. 특정 제공자, 모델, voice ID, API 키를 전제하지 않는다.

## 음성 생성과 승인

- 목소리 사용 권리, 대본, 발음, 예상 비용·재시도 한도를 승인받는다. 무료/유료 여부를 확인하지 않은 자동 재생성은 금지한다.
- 제공자별 현재 스키마에서 model·language·speed·style·정렬 지원을 확인한다. 공통 옵션이 모든 모델에서 지원된다고 가정하지 않는다. credentials는 안전한 환경 설정에서 읽되 로그에 출력하지 않는다.
- 원본 음성, 최종 편집 음성, 정렬 JSON을 구분해 보존한다. 정렬이 null이거나 문자가 정규화되어 다르면 정확한 단어 시각이 있다고 꾸미지 않는다.
- STT가 중요한 단어를 다르게 읽으면 원본 음성과 믹스의 해당 구절을 각각 확인한다. 인식 실패와 실제 오발음을 구분한 뒤 재녹음/재생성 여부를 결정한다.

## 실제 음성을 타임라인으로

```sh
ffprobe -v error -show_entries format=duration -of json voice.wav
```

최종 속도/트림 후 파일을 측정하고 다음처럼 계산한다.

```python
import math
frames = math.ceil(max(min_scene_seconds, lead_in + measured_voice_seconds + tail) * fps)
scene_seconds = frames / fps
# 다음 장면의 시작 frame은 앞 장면들의 frames 정수 합이다.
```

화면 효과·자막·음성 시작은 모두 이 프레임 합에서 파생한다. 추정 초를 따로 더하면 뒤쪽 자막이 드리프트한다. 원본 정렬에 속도·트림·오프셋을 적용하거나 최종 음성을 다시 정렬한다. 같은 단어가 여러 번 등장하면 순번과 span을 보존한다. 자막의 보기용 표기와 발음용 문자열이 다를 때 대응표를 둔다.

## ffmpeg 옵션의 범위

ffmpeg 옵션은 위치에 따라 적용 대상이 바뀐다. 입력별 옵션은 그 입력의 `-i` 앞에, 출력 스트림/인코더 옵션은 모든 입력 이후 출력 파일 앞에 둔다. 입력 개수는 `-i`의 개수로 센다. 인자 목록의 길이로 추론하지 않는다. 셸 문자열 조립보다 인자 배열을 사용한다.

- raw RGB 입력의 `-f rawvideo -pix_fmt rgb24 -s:v WIDTHxHEIGHT -r FPS`는 `-i pipe:0` 앞이다.
- 출력 `-c:v libx264 -pix_fmt yuv420p`는 입력 뒤다. `-an`은 무음 출력 의도를 명시한다.
- `-ss`를 입력 앞에 두면 입력 탐색, 입력 뒤에 두면 출력 구간 선택이라는 차이가 있다. 프레임 단위 검수는 frame-index select로 한다.
- 아래 `-itsoffset 0.2`는 **바로 다음** 음성 입력의 타임스탬프를 이동한다. 일반 예시이며 정렬을 대신하지 않는다.

```sh
ffmpeg -n -i silent.mp4 -itsoffset 0.2 -i voice.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -movflags +faststart narrated.mp4
```

위 예시는 자동 pad/trim을 하지 않으므로 두 스트림의 길이를 검사해야 한다. 제작용은 음성을 승인한 장면 길이에 맞춰 delay/pad/trim한다. `-shortest`로 길이 불일치를 숨기면 마지막 발화나 hold가 잘릴 수 있다.

## 믹스와 측정

음성-only, SFX-only, 음악-only stem과 무음 master를 보존한다. SFX를 고칠 때 이전 혼합 AAC 위에 다시 쌓지 않는다. 음성 gain/speed/offset을 유지해야 한다면 stem 해시와 타임라인을 먼저 잠근다.

음악은 음성 아래에서 동작하도록 조절하고 필요하면 ducking한다. 전체 평균 수치만 보지 말고 효과음 큐와 작은 음절 구간을 각각 확인한다. 일률적인 음성 대비 dB 간격을 모든 임팩트에 강제하지 않는다. 소리가 안 들린다는 피드백은 전체 peak 통과로 반박할 수 없다.

동적 loudness 정규화는 쉼의 room tone을 끌어올릴 수 있다. 측정 후 정적 gain과 limiter를 선택할 수 있지만, 어떤 방식이든 최종 인코딩 파일에서 재측정하고 실제 들어본다. 모든 플랫폼에 하나의 LUFS 목표를 강제하지 말고 전달 명세에 목표/true-peak ceiling을 기록한다.

이미 승인된 오디오를 그대로 유지해야 하면 `-map`과 `-c:a copy`를 명시한다. 원본 WAV 해시, 추출한 encoded payload 해시, decoded PCM 해시는 서로 다른 보존 성질을 증명한다. 컨테이너 파일 해시가 달라졌다는 이유만으로 오디오가 바뀌었다고 단정하지 않는다.

다음 단계는 [프레임·오디오 QA](frame-audio-qa.md)다. 공식 참조: [ffmpeg 옵션](https://ffmpeg.org/ffmpeg.html), [오디오 필터](https://ffmpeg.org/ffmpeg-filters.html).

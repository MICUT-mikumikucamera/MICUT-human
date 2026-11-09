# MICUT-human — 사람인식

사진 한 장에서 사람의 **관절 33개 위치, 발 위치·화면상 키, 손동작, 표정**을 뽑아 JSON으로 저장합니다.
석훈님 기하 결과(`micut-depth`)가 있으면 **바닥 기준 사용자 위치**도 같이 계산합니다.

- 좌표 규칙은 `micut-depth/pipeline.py`와 같습니다. 같은 사진이면 관절 픽셀이 `depth.npy`와 그대로 겹칩니다.
  - EXIF 회전 적용 → 긴 변 1024px로 축소
  - `fx = 35mm 환산 초점거리 / 36 × 긴 변`
- 사용자 위치는 미쿠 배치 manifest와 같은 형식(`anchor_type: feet_center_on_ground`, `anchor_position`, `facing_direction`)으로 나옵니다.

## 설치

Python 3.12 기준 (Windows)

```
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

MediaPipe 모델 3개를 `models/`에 받습니다.

```
mkdir models
curl -L -o models/pose_landmarker_heavy.task https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task
curl -L -o models/gesture_recognizer.task https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/latest/gesture_recognizer.task
curl -L -o models/face_landmarker.task https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task
```

## 실행

```
.venv\Scripts\python pose.py 사진.jpg                   # 관절·손·표정
.venv\Scripts\python pose.py --geo <기하 결과 폴더>      # + 바닥 기준 위치 (폴더의 image.jpg, spatial_info.json, depth.npy 사용)
```

결과는 `out/<사진이름>/`에 생깁니다.

| 파일 | 내용 |
| --- | --- |
| `pose_info.json` | 전체 결과 |
| `pose_check.jpg` | 확인용: 관절 점(초록 = 보임, 빨강 = 신뢰도 낮음), 손·얼굴 인식 영역과 결과 |
| `person_mask.png` | 사람 영역 (255 = 사람) |

사람이 없으면 `"user": null, "error": "no_person"`을 기록하고 종료 코드 1로 끝납니다.

### 예시

예시 폴더마다 `pose_info.json`과 확인용 이미지 `pose_check.jpg`가 들어 있습니다.

| 폴더 | 사진 | 보여주는 것 |
| --- | --- | --- |
| `examples/mp_pose/` | MediaPipe 공식 예제 (전신 요가 자세) | 관절 33개, 발 위치, `feet_ok`, `body_height_px`, 사람 마스크. 얼굴이 옆모습이라 표정은 미탐지 |
| `examples/unsplash_v/` | [Unsplash 사진](https://unsplash.com/photos/oTweoxMKdkA) (Brooke Cagle, Unsplash License) | 손동작 `Victory`, 표정 `happy`(선글라스를 써도 탐지). 반대손 V는 화면 끝에 잘려 신뢰도가 낮아 건너뜀, 발은 화면 밖 |

![전신 예시](examples/mp_pose/pose_check.jpg)
![손동작·표정 예시](examples/unsplash_v/pose_check.jpg)

직접 재현하려면 아래처럼 실행합니다.

```
mkdir photos
curl -L -o photos/mp_pose.jpg https://storage.googleapis.com/mediapipe-assets/pose.jpg
curl -L -o photos/pub_oTweoxMKdkA.jpg "https://unsplash.com/photos/oTweoxMKdkA/download?force=true"
.venv\Scripts\python pose.py photos/mp_pose.jpg
.venv\Scripts\python pose.py photos/pub_oTweoxMKdkA.jpg
```

## pose_info.json

`image`, `camera` 블록은 `spatial_info.json`과 같은 형식입니다. EXIF에 초점거리가 없으면 24mm로 가정하고 `camera.assumed: true`로 표시합니다.

`user` 블록:

| 필드 | 내용 |
| --- | --- |
| `joints[33]` | `id`, `name`(MediaPipe 관절 이름), `px`(1024 기준 픽셀 [u, v]), `visibility`(0~1), `presence`, `mp_world` |
| `joints[].mp_world` | MediaPipe 3D 원본. 미터 단위, 원점 = 양 엉덩이 중앙, x 오른쪽·y 아래·z 카메라에서 멀어짐 |
| `feet` | 좌·우 뒤꿈치/발끝 px, `min_visibility`, `feet_ok`(발 관절이 모두 잘 보이는지, false면 재촬영 안내 대상) |
| `body_height_px` | 화면상 키 = 사람 마스크 맨 윗줄 ~ 가장 낮은 발 관절. 발이 잘리면 `null` |
| `world` | `--geo`일 때만. `anchor_position`(발 위치를 바닥 평면에 투영한 점의 중점), `facing_direction`, `joints_world`(관절 33개 월드 좌표), `check.hip_depth_diff_m`(엉덩이 깊이 비교, 검증용) |
| `hands.left/right` | `gesture`(`Victory`/`Open_Palm`/`Closed_Fist`/`null`), `raised`(손목이 어깨보다 위), `fingers`(손가락별 펴짐 + `tip_gap_ratio`: 검지·중지 끝 간격 ÷ 뿌리 간격), `mp_gesture`(MediaPipe 기본 분류기 결과, 참고용) |
| `hands.two_hand_heart` | 양손 하트 여부 |
| `face` | `preset`(VRM 1.0 표정 이름: `happy`/`surprised`/`angry`/`sad`/`neutral`), `scores`, `blendshapes`(MediaPipe 표정 수치 52개 원본) |

좌/우(`left_*`, `hands.left`)는 **사람 본인 기준**입니다. 정면 사진에서 `left_*`는 화면 오른쪽에 있습니다.

## 동작 방식

- 손·얼굴은 관절 위치로 영역을 정한 뒤 **원본 해상도 사진에서 잘라 확대**해서 인식합니다. 전신 사진은 손이 10~20px라 사진 전체로는 인식되지 않습니다.
- 손동작 판정은 손가락 관절 21개 위치를 보는 **직접 만든 규칙**입니다. 예: Victory = 검지·중지 펴짐 + 약지·새끼 접힘 + 두 손가락이 벌어짐(`tip_gap_ratio` 1.2 이상, 붙인 두 손가락은 V로 안 봄). MediaPipe 기본 분류기는 같은 V도 자르는 위치에 따라 결과가 바뀌어서 `mp_gesture`에 참고용으로만 남겼습니다.
- 판정 기준값(손가락 각도 37도, V 벌림 1.2배, 하트 거리 손바닥 0.6배, 표정 0.3)은 임시값입니다. 사진을 더 모아 조정할 예정입니다.

## 테스트

```
.venv\Scripts\python test_pose_geo.py <MICUT--placement-decision 저장소>/data
```

sample1 기하 결과로 바닥 위치 계산을 검증합니다. 바닥 점 2000개를 depth.npy 결과와 비교했을 때 차이 중앙값은 1.3cm입니다. 같은 테스트로 위치·방향을 알고 있는 가짜 사람도 복원합니다.

## 한계

- **바닥 기준 위치는 계산식 검증까지만 했습니다.** 사람이 찍힌 사진의 기하 결과가 아직 없습니다.
- **사람이 화면에 작게 찍히거나 가려지면 사람을 찾지 못합니다.** 손이 작으면 손동작도 인식되지 않습니다.
- **사진에 여러 명이 있으면 누구를 잡을지 보장되지 않습니다.** 지금은 1명만 찾습니다(수정 예정).
- 손을 특이한 각도로 들면(예: 엄지를 옆으로 뻗은 V) 손가락 위치 자체가 틀리게 잡혀 판정에 실패합니다.
- 주먹(`Closed_Fist`)은 엄지까지 접혀 있다고 판정될 때만 나옵니다. 주먹 쥔 엄지가 펴진 것으로 잡히는 경우가 많아 놓치기 쉽습니다.
- 뒷모습 사진도 관절은 나오지만, 얼굴 점이 뒤통수에 찍히고 좌/우·정면 방향이 맞는지는 확인하지 않았습니다.
- 처리 시간은 아직 측정하지 않았습니다.

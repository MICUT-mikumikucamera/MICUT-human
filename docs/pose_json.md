# 포즈·사람 인식 · 보내는 JSON

## 담당·전달 범위

- 담당: 신소연
- 보내는 JSON 2개
  1. **인물 목록** (`people.json`) → 앱(프론트)의 참고 인물 선택 화면. PM을 통해 전달.
  2. **포즈 후보** (`pose_candidates.json`) → 배치(정성윤님).
- 포즈 후보는 사람이 있든 없든 만듦. **최종 장면 위치는 넣지 않음**(배치 담당).
- 포즈 표현은 임성진님 프리셋 라이브러리 **v0.6.0**(`micut-pose-combo/0.6` 조합 형식)을 그대로 씀. 사람 따라하기 후보도 같은 조합 형식으로 표현해서, 배치·IK는 후보 출처와 관계없이 한 형식만 받음.
- 일정: JSON 초안 11/16 공유. 구현 11/19 목표(인물 목록 → 포즈 후보 순).

## 작성 상태

**초안 작성 완료 (2026-11-16)** · 필드명은 배치·프론트 확인 후 확정. 코드는 인물 인식(`pose.py`, 1명 기준)까지 구현돼 있고, 여러 명 인식과 포즈 후보 생성은 구현 예정.

## 보내는 JSON ① 인물 목록 (`people.json`)

```json
{
  "schema_version": "micut.people/0.1",
  "job_id": "j_20261119_a1b2c3d4e5f6",
  "image": {"width": 3000, "height": 4000},
  "status": "ok",
  "people": [
    {
      "person_id": "p0",
      "bbox_norm": [0.31, 0.18, 0.62, 0.93],
      "height_ratio": 0.75,
      "confidence": 0.98,
      "eligible": true,
      "reason": null,
      "gesture_preview": {"left": "Victory", "right": null, "two_hand_heart": false},
      "pose_ref": "people/p0.json"
    },
    {
      "person_id": "p1",
      "bbox_norm": [0.78, 0.40, 0.84, 0.52],
      "height_ratio": 0.12,
      "confidence": 0.71,
      "eligible": false,
      "reason": "too_small",
      "gesture_preview": null,
      "pose_ref": "people/p1.json"
    }
  ],
  "recommended_person_id": "p0",
  "policy": {"min_height_ratio": 0.15, "min_joint_visibility": 0.5}
}
```

앱이 돌려주는 선택 결과 (앱 → BE → AI):

```json
{"mode": "human", "person_id": "p0", "source": "user"}
```

따라하기를 안 하면 `{"mode": "solo", "person_id": null, "source": "user"}`.

### 필드·값 설명 ①

| 필드 | 값 예시·자료형 | 의미·단위·좌표 기준 | 누락 시 처리 |
| --- | --- | --- | --- |
| schema_version | "micut.people/0.1" | 형식 버전 | 필수 |
| job_id | string | BE 작업 ID 그대로 | 필수 |
| image.width, height | 3000, 4000 (int, px) | 앱이 보낸 사진의 실제 크기(크롭 전, BE API의 w·h와 같음) | 필수 |
| status | "ok" / "no_person" / "detection_failed" | ok = 1명 이상 찾음. no_person = 사진에 사람 없음. detection_failed = 인식 처리 자체가 실패(재시도 대상) | 필수 |
| people[] | 배열 | 찾은 사람 전부. 화면에서 큰 순서(height_ratio 내림차순) | status가 ok가 아니면 빈 배열 |
| person_id | "p0", "p1" | 이 작업 안에서만 쓰는 번호. 큰 사람부터 p0 | 필수 |
| bbox_norm | [왼쪽, 위, 오른쪽, 아래] 0~1 | 사진 전체(크롭 전) 기준 정규화 좌표. 앱은 크롭 영역에 맞춰 변환해 표시 | 필수 |
| height_ratio | 0.75 (0~1) | 사람 키(박스 높이) ÷ 사진 높이 | 필수 |
| confidence | 0.98 (0~1) | 사람 탐지 점수. 정확도 확률 아님 | 필수 |
| eligible | true / false | 포즈 따라하기 대상으로 쓸 수 있는지 | 필수 |
| reason | null / "too_small" / "low_visibility" | eligible=false인 이유. too_small = height_ratio 기준 미만, low_visibility = 어깨·팔꿈치·손목이 대부분 가려짐 | eligible=true면 null |
| gesture_preview | {"left": "Victory", "right": null, "two_hand_heart": false} | 선택 화면 참고용 손동작 요약. 값은 Victory / Open_Palm / Closed_Fist / null | 손을 못 찾으면 null |
| pose_ref | "people/p0.json" | 이 사람의 상세 관측(관절 33개·손·표정·마스크 번호). 기존 `pose_info.json`의 user 블록과 같은 형식 | 필수 |
| recommended_person_id | "p0" / null | 자동 추천 인물 = eligible 중 가장 큰 사람(같으면 사진 중앙에 가까운 쪽) | eligible이 없으면 null |
| policy | min_height_ratio 0.15 등 | 판정 기준값. **임시값**, 데이터 모으며 조정 | 필수 |

## 보내는 JSON ② 포즈 후보 (`pose_candidates.json`)

```json
{
  "schema_version": "micut.pose_candidates/0.2",
  "job_id": "j_20261119_a1b2c3d4e5f6",
  "preset_library_version": "0.6.0",
  "model": "appearance-miku-vrm1",
  "person": {"person_id": "p0", "mode": "human"},
  "candidates": [
    {
      "candidate_id": "c0",
      "source": "human",
      "combo": {
        "schema": "micut-pose-combo/0.6",
        "base": {"id": "B01", "params": {}},
        "arms": {
          "left": {"id": "A03", "params": {"up": 0.02, "side": -0.01, "fwd": 0.0}},
          "right": {"id": "A01", "params": {}}
        },
        "wrists": {"left": {"id": "W01", "params": {"faceCamera": 1}}},
        "fingers": {"left": {"id": "H05", "params": {}}, "right": {"id": "H01", "params": {}}},
        "gaze": {"target": "camera"},
        "expression": {"id": "E11"},
        "meta": {"id": "c0", "name": "따라하기: 왼손 브이"}
      },
      "requires": {"environment": ["floor"]},
      "mirror": false,
      "observed": {"left_arm": "copied", "right_arm": "default_low_visibility"},
      "fidelity": {"left_arm_residual_m": 0.03},
      "preserve": [{"side": "left", "part": "fingers", "gesture": "peace"}],
      "collection_hint": "COL_V",
      "score": 0.9,
      "reason": "관측 왼손 브이·활짝 웃음, 바닥 서기"
    },
    {
      "candidate_id": "c1",
      "source": "human",
      "combo": {
        "schema": "micut-pose-combo/0.6",
        "base": {"id": "B05", "params": {}},
        "arms": {
          "left": {"id": "A03", "params": {"up": 0.02, "side": -0.01, "fwd": 0.0}},
          "right": {"id": "A01", "params": {}}
        },
        "wrists": {"left": {"id": "W01", "params": {"faceCamera": 1}}},
        "fingers": {"left": {"id": "H05", "params": {}}, "right": {"id": "H01", "params": {}}},
        "gaze": {"target": "camera"},
        "expression": {"id": "E11"},
        "meta": {"id": "c1", "name": "따라하기: 왼손 브이 + 의자 앉기"}
      },
      "requires": {"environment": ["floor", "seat"], "seat_height_m": [0.38, 0.52]},
      "mirror": false,
      "observed": {"left_arm": "copied", "right_arm": "default_low_visibility"},
      "fidelity": {"left_arm_residual_m": 0.03},
      "preserve": [{"side": "left", "part": "fingers", "gesture": "peace"}],
      "collection_hint": "COL_V",
      "score": 0.8,
      "reason": "좌석 후보 높이가 B05 범위 안, 상체는 관측 유지"
    },
    {
      "candidate_id": "c2",
      "source": "preset",
      "combo_ref": "COL_HEART",
      "combo": {
        "schema": "micut-pose-combo/0.6",
        "base": {"id": "B01", "params": {}},
        "coop": {"id": "C01", "params": {}},
        "gaze": {"target": "camera"},
        "expression": {"id": "E01"},
        "meta": {"id": "COL_HEART", "name": "완전 하트"}
      },
      "requires": {"environment": ["floor"]},
      "preserve": [{"side": "both", "part": "coop", "gesture": "heart"}],
      "collection_hint": "COL_HEART",
      "score": 0.5,
      "reason": "저장 조합(단독샷 후보)"
    }
  ],
  "failure": null
}
```

### 필드·값 설명 ②

| 필드 | 값 예시·자료형 | 의미·단위·좌표 기준 | 누락 시 처리 |
| --- | --- | --- | --- |
| schema_version | "micut.pose_candidates/0.2" | 형식 버전 | 필수 |
| preset_library_version, model | "0.6.0", "appearance-miku-vrm1" | 조합 ID가 가리키는 프리셋 라이브러리와 모델 | 필수. 라이브러리가 바뀌면 함께 갱신 |
| person | {"person_id": "p0", "mode": "human"} / null | 따라하기 기준 인물. 사람이 없거나 solo면 null | null이면 후보는 모두 source "preset" |
| candidates[] | 배열, score 내림차순, 최대 5개 | 미쿠 포즈 후보. 배치가 이 중 하나를 고르고 위치를 정함 | 빈 배열이면 failure 확인 |
| candidate_id | "c0" | 이 작업 안의 후보 번호. 배치가 고른 후보를 IK에 넘길 때 이 ID와 combo를 그대로 전달 | 필수 |
| source | "human" / "preset" | human = 사람 관측을 미쿠 체형에 맞게 변환, preset = 저장 조합 사용 | 필수 |
| combo_ref | "COL_HEART" | source가 preset일 때 원본 저장 조합 ID | human이면 없음 |
| combo | `micut-pose-combo/0.6` 객체 | **실제 포즈.** 임성진님 프리셋 라이브러리 형식 그대로. 좌표 규약도 라이브러리 convention(캐릭터 기준 좌우, +X = 캐릭터 왼쪽, +Y 위, +Z 앞, m·deg) | 필수 |
| requires.environment | ["floor"] / ["floor", "seat"] / ["seat"] | 이 후보에 필요한 지지면. combo.base의 environment를 그대로 옮김 | 필수 |
| requires.seat_height_m | [0.38, 0.52] | 앉기 후보일 때 쓸 수 있는 좌석 높이 범위(B05·B07 seatHeight 범위). 배치가 기하 좌석 후보와 비교 | 앉기가 아니면 없음 |
| mirror | false | human일 때 좌우 반전 여부. false = 사람 왼팔 → 미쿠 왼팔 | human이면 필수. **기본값 팀 확인 필요**(킥오프는 거울) |
| observed | {"left_arm": "copied", "right_arm": "default_low_visibility"} | human일 때 부위별 처리. copied = 관측 복사, default_low_visibility = 관절이 가려져 기본 팔(A01)로 채움 | human이면 필수 |
| fidelity | {"left_arm_residual_m": 0.03} | 관측 손 위치와 프리셋으로 표현한 손 위치의 차이(m). 프리셋 조절 범위를 넘으면 커짐 | human이면 필수 |
| preserve | [{"side", "part", "gesture"}] | IK 보정 때 지켜야 할 특징(브이 손가락, 하트 등) | 없으면 빈 배열 |
| collection_hint | "COL_V" | 이 포즈가 해당할 수 있는 컬렉션 카드. 카드 획득 확정 아님 | 해당 없으면 null |
| score | 0.9 (0~1) | 규칙 점수. 배치가 고를 때 참고. 최종 선택은 배치 | 필수 |
| reason | string | 사람이 읽는 이유 | 필수 |
| failure | null / {"code", "message"} | 후보가 하나도 없을 때만. code: NO_SUPPORT(서거나 앉을 곳 없음) | 후보가 있으면 null |

### 사람 관측 → 조합 변환 규칙

| 관측 | 조합 |
| --- | --- |
| 팔(어깨·팔꿈치·손목) | 미쿠 키(1.58m)에 맞춰 크기를 바꾼 손목 위치를 기준점(어깨/머리/가슴/엉덩이) 대비 오프셋으로 계산 → 가장 가까운 팔 프리셋(A01~A13) + 남는 차이를 up·side·fwd 파라미터로(허용 범위 안에서 자름). 자른 만큼은 fidelity로 기록 |
| 관절 visibility < 0.5 | 해당 팔은 A01(편하게 내리기) |
| 손동작 Victory / Open_Palm / Closed_Fist / 없음 | 손가락 H05 / H02 / H04 / H01. Victory는 손목 W01 faceCamera |
| 양손 하트 | coop C01 |
| 표정 happy / surprised / neutral | E01(웃음 점수 높으면 E11) / E06 / E00. angry·sad는 대응 프리셋이 없어 E00 |
| 큰 자세(하체) | 관측이 아니라 **장면**으로 정함: 바닥 → B01, 좌석 높이 0.38~0.52m → B05, 0.62~0.82m → B07. 사람이 앉아 있으면 앉기 후보 점수를 올림 |
| 시선 | camera |

## 함께 보내는 파일

| 파일 | 형식 | 내용 | JSON과의 연결 |
| --- | --- | --- | --- |
| people.json | JSON | 인물 목록(① ) | — |
| people/p0.json … | JSON | 인물별 상세 관측: 관절 33개(1024 작업 해상도 px + MediaPipe 3D), 손동작, 표정. 기하 결과를 함께 넣으면 바닥 기준 위치(`world`)도 포함 | people[].pose_ref |
| people_mask.png | uint8, 작업 해상도 | 픽셀값 = 인물 번호 + 1(p0 = 1), 0 = 사람 아님. **선택 안 된 사람도 포함**(가림·충돌용) | people[].person_id |
| pose_candidates.json | JSON | 포즈 후보(②) | — |
| pose_check.jpg | JPG | 확인용: 관절·손·얼굴 인식 결과 그림 | 없음(사람 확인용) |

작업 해상도와 좌표 규칙은 기하(`spatial_info.json`)와 같음: EXIF 회전 적용 → 긴 변 1024 → 같은 fx 계산. 같은 사진이면 관절 픽셀과 depth.npy가 1:1로 겹침.

## 받는 파트와 확인할 사항

**배치 (정성윤님)**
- 후보를 고른 뒤 IK에 넘길 때 `candidate_id` + `combo`를 그대로 넘기면 되는지. 지금 IK JSON은 `pose_id: "stand_natural"` 형식이라 조합 형식으로 바뀌어야 함.
- `requires.environment` / `seat_height_m`으로 기하 좌석 후보와 맞추는 방식이 괜찮은지.
- 선택 안 된 사람을 장애물로 쓸 때 `people_mask.png`면 충분한지.

**IK·렌더 (조민재님)**
- 조합(combo)을 실제 관절 회전으로 적용하는 걸 VRM 경로에서 직접 하는지, 임성진님 앱의 엔진을 가져다 쓰는지.

**프리셋 (임성진님)**
- 라이브러리 JSON 파일(v0.6.0 원본)을 저장소나 파일로 받을 수 있는지. 노션 스냅샷만으로는 코드에서 읽기 어려움.
- 사람 따라하기용으로 팔 오프셋 허용 범위(대부분 ±0.06m)를 넘는 "자유 손 목표" 타입을 조합에 추가할 수 있는지.

**앱·BE (PM 경유)**
- 인물 선택 화면 흐름: AI가 people.json을 먼저 돌려주고 → 사용자가 선택 → 이어서 처리. BE에 "선택 대기" 단계가 필요함. 11/19 데모에서는 자동 추천(recommended_person_id)만 써도 되는지.

**전체**
- `mirror` 기본값(같은 쪽 / 거울).
- 모드(human/solo) 결정 방식. 지금 초안은 사람이 선택되면 human 후보를 앞에, 저장 조합 후보를 뒤에 함께 넣음.

## 변경 기록

| 날짜 | 버전 | 수정 내용 | 확정 여부 |
| --- | --- | --- | --- |
| 11/9 | pose_info 1차 | 1명 관절 33개·발·키·손동작·표정·마스크, 기하 결과로 바닥 기준 위치 (`MICUT-human` 저장소) | 구현됨 |
| 11/16 | people 0.1 / pose_candidates 0.2 | 인물 목록·선택 형식, 포즈 후보를 프리셋 조합 형식으로 정리 | 미확정 (배치·프론트 확인 대기) |

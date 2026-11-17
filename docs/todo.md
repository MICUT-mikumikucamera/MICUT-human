# 남은 일 (사람 인식·포즈 후보)

2026-11-17 기준. 고치는 절차와 지켜야 할 것은 [dev_guide.md](dev_guide.md). 각 일에 **시작할 곳 / 완료 기준 / 주의**를 적음.
A는 혼자 할 수 있는 일(위에서부터 우선순위), B는 다른 파트의 결과가 있어야 하는 일.

## A. 혼자 할 수 있는 일

### A1. 붙어 선 사람 놓침 — 2026-11-17 해결(조절용 기준), 새 사진 채점 남음
- 한 것: `pose.py` `find_people()`. 찾은 사람을 가리고 다시 찾고, 새로 나온 사람은 원본 조각에서 재확인. 조절용 `pub_LfZ3hHVO9q8` 2→3명, `pub_SnCm_7QqPNk` 1→2명, 조절용 43장에서 잘못 추가된 사람 없음. `tests/test_people.py`에 검사 있음.
- 남은 것: 새 시험 사진(A3)에서 사람 수 일치율 확인. 시험용 `pub_cp0OklPokzs`(2명 중 1명)는 결과를 보지 않았음.
- 알려진 한계: 붙어 선 사람끼리 인물 마스크가 겹침(`people_mask.png`는 겹친 픽셀을 마스크 값이 큰 쪽에 줌). 어깨동무처럼 몸이 많이 가려진 사람은 미확인.

### A2. 손동작이 없는 손을 손동작으로 판정
- 증상: 물건 든 손·맞잡은 손이 브이·주먹·손바닥으로 나옴. 조절용 2건(`pub_BCt-fJ9Q8fM` 휴대폰 든 손 → 브이, `pub_qU5JIJXKAZo` → 주먹). 시험용에서도 2건 있었지만 그 사진으로 고치면 안 됨.
- 시작할 곳: `pose.py` `finger_states()`, `hand_rule()`. 손가락 값은 `out/<이름>/people/p0.json`의 `hands.*.fingers`.
- 완료 기준: 위 조절용 2건이 `null`이 되고, 기존에 맞던 손동작(`tools/review.py table`의 H05·H02·H04)이 그대로. 못 고치면 "규칙으로는 한계"라고 기록하고 A6으로.
- 주의: 주먹 규칙을 풀었을 때 오탐 3건이 생겨 되돌린 기록이 있음(README "한계").

### A3. 시험 사진 다시 모으기
- 이유: 시험용 10장은 한 번 채점해서 결과를 봤음. 사람 있는 사진이 8장뿐이었음.
- 시작할 곳: `docs/photo_sources.md`에 행 추가(split = `test2`), `tools/fetch_photos.py`는 표를 읽으므로 그대로 동작. 라벨은 `data/labels.public.csv`에 추가.
- 완료 기준: 사람 있는 새 시험 사진 20장 이상(여러 명 5장 포함), 출처·라이선스 기록. A1·A2를 끝낸 뒤 **한 번만** `tools/eval.py --split test2`와 닮음 판정을 하고 `candidate_review.md`에 기록.
- 주의: 받는 순간 시험용으로 정하고, 채점 전에는 결과를 보지 않음. 출처 후보: Unsplash·Pexels·Pixabay(자유 이용), COCO(사람 수·관절 정답이 있어 탐지율 자동 채점 가능).

### A4. 평가 도구 보강
- 시작할 곳: `tools/eval.py`. 지금은 추천 인물 1명의 손·표정과 사람 수만 채점.
- 할 일: 인물별 라벨(p0, p1 …), 결과를 `out/eval_<날짜>.json`으로 저장, 팔 프리셋 정답 라벨(선택).
- 완료 기준: 같은 명령을 두 번 돌리면 같은 값, 저장된 두 결과를 비교하는 출력.

### A5. 노래 포즈·짝 포즈 표
- 시작할 곳: `data/song_poses.json`(15곡 중 3곡만 태그), `candidates.py`의 `PAIR`(3줄, 임시), `RELATED`.
- 완료 기준: 표를 채우고 `tests/test_candidates.py`의 7번(장면별 후보 차이)이 통과. 어떤 곡이 어떤 장면에 어울리는지는 **사용자·팀 확인이 필요**(추측으로 채우지 않음).
- 동작 확인: `candidates.py out\<이름> --tags sea` → 심해 소녀(MV08) 후보가 추가됨.

### A6. 그 밖의 인식 개선 (사진이 더 모인 뒤)
| 할 일 | 시작할 곳 | 메모 |
| --- | --- | --- |
| 작은 사람 탐지 | `pose.py` `find_people()` | 합성 사진에서 사진 높이의 36%인 두 번째 사람을 못 찾았음. 가리고 다시 찾기(A1) 추가 후 다시 확인 안 함 |
| 손가락 하트, 겹친 손 하트, 팔 전체 하트 | `pose.py` `hand_rule()`, `two_hand_heart()` | 규칙으로 안 되면 손가락 21점으로 작은 분류기 학습 |
| 주먹 판정 | `pose.py` `finger_states()` | 엄지 판정이 불안정 |
| 뒷모습의 좌우·방향 | `pose.py` `to_world()`, `candidates.py` `body_frame()` | 미확인 |
| "손을 어깨 옆에 든 자세" | `candidates.py` `fit_arm()` | 맞는 팔 프리셋이 없음 → 프리셋 담당에게 요청할 내용(B3) |
| 손목 회전, 몸통 앞뒤 숙임 | `candidates.py` `from_human()`, `posture_of()` | 깊이 오차 때문에 보류 중 |

## B. 다른 파트의 결과가 있어야 하는 일

### B1. 실제 미쿠에 적용해 확인 (가장 큰 구멍)
- 필요한 것: 조합(`micut-pose-combo/0.6`)을 관절 회전으로 적용하는 엔진(임성진님 앱 또는 조민재님 VRM 경로). 담당 미정.
- 받으면 할 일: `dev_guide.md` §7의 가정을 하나씩 확인(부호, reach, 기준점 높이). 틀린 부호는 `elbow_axis()`/`posture_of()`와 `preview.py`를 같이 고침. 렌더와 막대 인형을 나란히 비교.

### B2. 사람이 찍힌 사진 + 기하 결과로 끝까지 돌려 보기 (한 번도 못 함)
- 필요한 것: 서석훈님 기하 v5 결과 폴더(사람이 찍힌 EXIF 원본 사진으로).
- 받으면 할 일: `run_human.py --photo 원본 --geo 폴더 --out …` → `pose_info.json`의 `world.check.hip_depth_diff_m`(작아야 함), 앉기 후보의 `seat_ids`, 벽 후보의 `surface_ids`가 기하 결과와 맞는지. 필드 이름이 다르면 `candidates.py` `load_scene()`만 고치면 됨.
- 혼자 하는 방법: `micut-depth` 저장소를 직접 실행(torch·transformers와 수 GB 모델 필요, 공개 저장소는 v5가 아닐 수 있음).

### B3. 각 파트에 확인할 것
| 누구 | 내용 |
| --- | --- |
| 임성진님(프리셋) | 라이브러리 v0.6.0 원본 JSON, 미쿠 뼈 위치(또는 VRM 파일), 팔 범위를 넘는 자유 손 목표 타입, "손을 어깨 옆에 든" 팔 프리셋 |
| 조민재님(IK·렌더) | 조합 적용 주체. IK JSON은 아직 `pose_id` 방식 |
| 정성윤님(배치) | `candidate_id` + `combo` 전달, `requires`(지지면·`seat_ids`·`surface_ids`) 사용 방식, 공중(B13)·앉기 저장 조합을 받을 수 있는지, `people_mask.png`를 장애물로 쓰기 |
| BE | 통합 스크립트에 `run_human.py`를 넣는 위치, 종료 코드 대응(`docs/pose_json.md` "실행 방법과 종료 코드"), 사람 없는 사진을 실패로 볼지 |
| PM·앱 | 인물 선택 화면(선택 대기 단계)과 데모에서 추천 인물 자동 선택 여부, `mirror` 기본값, 노래·짝 포즈 표 |

### B4. 받으면 바로 켤 수 있는 것
- 공중(B13)·앉기 저장 조합: `candidates.py` `preset_candidate()`에서 막아 둔 두 줄. 배치가 받을 수 있으면 `requires`를 채워 내보냄(갯나리 해저담 MV12가 여기 해당).
- 사진 내용 태그(바다·하늘·밤): `scene_tags.py` `tags_for()`. 이미지 분류 모델이나 LLM 사용 여부가 정해지면 추가. 그때까지 `--tags` 수동.
- 벽 기대기·걸터앉기 따라하기 후보: `candidates.py` `bases_for()`(B01 `wallOption`, B06). 기하 v5 `surfaces` 실물을 본 뒤.

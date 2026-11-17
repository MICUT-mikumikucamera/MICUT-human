"""사진 배경 → 장면 태그. 지금은 기하 결과로 알 수 있는 것만(규칙). 사진 내용(바다·하늘·밤)은 아직 못 붙임.

쓰는 곳: candidates.py (from_song, from_scene). 태그 이름은 data/song_poses.json의 tag_vocabulary와 맞출 것.
규칙(임시): 좌석 후보(테이블 상판 제외)가 있으면 seat, 기댈 수 있는 벽 면이 있으면 wall,
  소파·의자·테이블이 탐지되면 indoor(야외 카페 같은 예외가 있어 추정).
남은 일(docs/todo.md 1번): 사진 내용 태그. 방법 후보 = 이미지 분류 모델 또는 LLM에 사진을 보내 정해진 태그 중에서 고르게 함.
  그때까지는 candidates.py --tags sea 처럼 수동으로 더할 수 있음(자동 태그에 합쳐짐).
"""
import json
from pathlib import Path

INDOOR_LABELS = {"sofa", "chair", "table"}


def tags_for(out_dir, geo_dir=None):
    """out_dir = pose.py 결과 폴더, geo_dir = 기하 결과 폴더(없으면 태그 없음). 반환: 태그 문자열 목록."""
    if not geo_dir:
        return []
    info = json.loads((Path(geo_dir) / "spatial_info.json").read_text(encoding="utf-8"))
    tags = set()
    if any(s.get("on_object") != "table" for s in (info.get("candidates") or {}).get("seats", [])):
        tags.add("seat")
    if any(s.get("kind") == "wall" for s in info.get("surfaces") or []):
        tags.add("wall")
    if INDOOR_LABELS & {o.get("label") for o in info.get("objects") or []}:
        tags.add("indoor")
    return sorted(tags)

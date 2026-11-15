"""(뼈대) 사진 배경 → 장면 태그. 지금은 항상 빈 목록 → 노래·배경 맞춤 후보가 안 나옴.

쓰는 곳: candidates.py (from_song, from_scene). 태그 이름은 song_poses.json의 tag_vocabulary와 맞출 것.
채울 방법 후보 (docs/todo.md 1번):
  1. 기하 라벨 규칙: spatial_info.json objects[].label (sofa, chair, table, wall ...) → indoor 등. 바다·하늘은 라벨에 없음
  2. 이미지 분류 모델 또는 LLM에 사진을 보내 정해진 태그 목록 중에서 고르게 함 (비용·시간 확인 필요)
수동 확인은 candidates.py --tags sea 로 가능.
"""


def tags_for(out_dir, geo_dir=None):
    """out_dir = pose.py 결과 폴더, geo_dir = 기하 결과 폴더(없을 수 있음). 반환: 태그 문자열 목록."""
    return []

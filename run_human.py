"""사진 1장 → 인물 목록 + 미쿠 포즈 후보 + 확인 그림. 파이프라인에서 부르는 한 줄 실행.

사용:
  .venv\\Scripts\\python run_human.py --photo 사진.jpg --out <결과 폴더> [--geo <기하 결과 폴더>] [--job-id ID]
  옵션: --person p1(참고 인물 지정) --solo(따라하기 안 함) --mirror(좌우 반전) --tags sea(장면 태그 수동)
결과 폴더: people.json, people/pN.json, people_mask.png, pose_info.json, pose_check.jpg,
          pose_candidates.json, pose_candidates_check.jpg
종료 코드:
  0 = 후보가 1개 이상 있음. 사진에 사람이 없어도 단독샷 후보를 만들고 0 (people.json의 status가 "no_person")
  2 = 후보 없음(NO_SUPPORT: 서거나 앉을 곳을 못 찾음). pose_candidates.json의 failure에 기록
  1 = 그 밖의 오류(파일 없음, 사진과 기하 결과의 크기 불일치, 인식 처리 실패 등). 오류 내용은 표준 오류로
마지막 출력 줄: RESULT people=<status> person=<참고 인물 또는 none> candidates=<개수> failure=<코드 또는 none>
"""
import argparse

import candidates
import pose
import preview


def run(photo, out, geo=None, job_id=None, person=None, solo=False, mirror=False, tags=None):
    """반환 (people.json 내용, pose_candidates.json 내용). 같은 프로세스에서 여러 번 부르면 모델을 다시 읽지 않음."""
    listing, _ = pose.process(photo, geo, job_id, out)
    result = candidates.run(out, geo, person, solo, mirror, tags, job_id)
    preview.write_check(out)
    return listing, result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--photo", required=True, help="EXIF가 남아 있는 원본 사진")
    ap.add_argument("--out", required=True, help="결과 폴더 (없으면 만듦)")
    ap.add_argument("--geo", help="같은 사진의 기하 결과 폴더 (spatial_info.json, depth.npy)")
    ap.add_argument("--job-id")
    ap.add_argument("--person")
    ap.add_argument("--solo", action="store_true")
    ap.add_argument("--mirror", action="store_true")
    ap.add_argument("--tags", default="")
    a = ap.parse_args()
    listing, result = run(a.photo, a.out, a.geo, a.job_id, a.person, a.solo, a.mirror, [t for t in a.tags.split(",") if t])
    failure = result["failure"]
    print(f"RESULT people={listing['status']} person={(result['person'] or {}).get('person_id', 'none')} "
          f"candidates={len(result['candidates'])} failure={failure['code'] if failure else 'none'}")
    if failure:
        raise SystemExit(2)


if __name__ == "__main__":
    main()

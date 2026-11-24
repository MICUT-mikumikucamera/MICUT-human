"""사진 1장 → 인물 목록 + 미쿠 포즈 후보 + 확인 그림. 파이프라인에서 부르는 한 줄 실행.

두 단계로 나눠 부를 수 있음 (앱에서 따라 할 사람을 고르는 흐름, docs/pose_json.md "실행 방법과 종료 코드"):
  1단계 --stage people     : 인식만. people.json, people/pN.json, people_mask.png, pose_info.json, pose_check.jpg,
                             scene_content.json(사진 내용 태그)
  2단계 --stage candidates : 1단계 결과 폴더(--out 같은 폴더)로 후보만. --person pN 또는 --solo. 인식을 다시 하지 않음.
                             끝에서 새 조합을 IK용 포즈 파일로 구움(poses_runtime/, 환경변수 MICUT_PRESETS·MICUT_VRM, bake() 참고)
  --stage all(기본)        : 두 단계를 한 번에(추천 인물 자동 선택)
사용:
  .venv\\Scripts\\python run_human.py --stage people --photo 사진.jpg --out <결과 폴더> [--geo <기하 결과 폴더>] [--job-id ID]
  .venv\\Scripts\\python run_human.py --stage candidates --out <결과 폴더> (--person p0 | --solo) [--geo <기하 결과 폴더>] [--job-id ID]
  .venv\\Scripts\\python run_human.py --photo 사진.jpg --out <결과 폴더> [--geo …] [--job-id ID]
  옵션: --mirror(좌우 반전) --tags sea(장면 태그 수동)
종료 코드:
  0 = 성공. people: 사람이 없어도 0(people.json의 status가 "no_person"). candidates·all: 후보 1개 이상
  2 = 후보 없음(NO_SUPPORT: 서거나 앉을 곳을 못 찾음). pose_candidates.json의 failure에 기록
  1 = 그 밖의 오류(파일 없음, 없는 인물, 사진과 기하 결과의 크기 불일치, 인식 처리 실패 등). 오류 내용은 표준 오류로
마지막 출력 줄:
  people     : RESULT people=<status> count=<인원> recommended=<추천 인물 또는 none>
  candidates·all: RESULT people=<status> person=<참고 인물 또는 none> candidates=<개수> failure=<코드 또는 none>
"""
import argparse, json, os, subprocess
from pathlib import Path

from PIL import Image, ImageOps

import candidates
import pose
import preview
import scene_tags


def detect_people(photo, out, geo=None, job_id=None):
    """1단계: 사람 인식 + 사진 내용 태그(scene_content.json, 2단계 후보에 씀). 반환 people.json 내용."""
    listing = pose.process(photo, geo, job_id, out)[0]
    src = Image.open(photo) if photo else Image.open(Path(geo) / "image.jpg")
    scene_tags.write_content(out, ImageOps.exif_transpose(src).convert("RGB"))
    return listing


def make_candidates(out, geo=None, job_id=None, person=None, solo=False, mirror=False, tags=None):
    """2단계: 1단계 결과 폴더로 후보 생성 + pose_ref 굽기 + 확인 그림. 반환 pose_candidates.json 내용.
    person = 사용자가 고른 인물(없으면 추천 인물), solo = 따라하지 않음."""
    if person and not solo:
        ids = [p["person_id"] for p in json.loads((Path(out) / "people.json").read_text(encoding="utf-8"))["people"]]
        if person not in ids:
            raise ValueError(f"없는 인물 {person} (people.json: {ids})")
    result = bake(out, candidates.run(out, geo, person, solo, mirror, tags, job_id))
    preview.write_check(out)
    return result


def bake(out, result):
    """새로 만든 조합(따라하기·부품 조합, combo_ref 없음)을 IK가 읽는 뼈 회전값 파일로 구워 pose_ref를 붙임.
    pose_id는 candidates.generate()가 붙임(등록 포즈 = combo_ref, 새 조합 = gen_<candidate_id>).
    pose_ref = poses_runtime/<candidate_id>.json (pose_candidates.json 폴더 기준 상대 경로).
      굽기 = micut-presets의 tools/combo-to-pose 변환기(Node + Chrome + miku.vrm). 위치는 환경변수
      MICUT_PRESETS(micut-presets 저장소 폴더, 변환기 경로를 바꾸려면 MICUT_COMBO_TO_POSE)와 MICUT_VRM.
      못 구운 후보·IK가 아직 못 받는 기본 자세의 후보는 뺌(IK가 렌더할 수 없음). candidate_id는 파일 이름과 맞추려고 그대로 둠.
      변환기 설정이 없으면(개발 환경) 빼지 않고 pose_ref 없이 둠 → baking.status = "not_configured".
    결과는 pose_candidates.json에 다시 저장. 새 조합이 있었는데 하나도 못 구워 후보가 0개가 되면 RuntimeError(종료 코드 1)."""
    d = Path(out)
    cands = result["candidates"]
    gen = [c for c in cands if not c.get("combo_ref")]
    presets, vrm = os.environ.get("MICUT_PRESETS"), os.environ.get("MICUT_VRM")
    script = os.environ.get("MICUT_COMBO_TO_POSE") or (presets and str(Path(presets) / "tools" / "combo-to-pose" / "combo_to_pose.mjs"))
    info = {"status": "not_needed" if not gen else "not_configured", "dropped": []}
    if gen and script and vrm:
        version = (Path(presets) / "VERSION").read_text(encoding="utf-8").strip() if presets and (Path(presets) / "VERSION").exists() else None
        info.update(presets_version=version, library_version=candidates.LIB["version"])
        (d / "pose_candidates.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        (d / "poses_runtime" / "index.json").unlink(missing_ok=True)   # 이전 실행 결과를 잘못 읽지 않게
        r = subprocess.run(["node", script, "--candidates", str(d / "pose_candidates.json"), "--model", vrm],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        index = d / "poses_runtime" / "index.json"
        done = {x["candidate_id"]: x for x in json.loads(index.read_text(encoding="utf-8"))["converted"]} if index.exists() else {}
        keep = []
        for c in cands:
            x = done.get(c["candidate_id"])
            if c.get("combo_ref"):
                keep.append(c)
            elif x and x["ok"] and x.get("ik_supported"):
                c["pose_ref"] = f"poses_runtime/{c['candidate_id']}.json"
                keep.append(c)
            else:
                why = (x or {}).get("error") or ("IK가 받지 않는 기본 자세" if x and x["ok"] else (r.stderr.strip().splitlines() or ["변환기 결과 없음"])[-1])
                info["dropped"].append({"candidate_id": c["candidate_id"], "reason": why})
        info["status"] = "ok" if not info["dropped"] else ("partial" if len(info["dropped"]) < len(gen) else "failed")
        result["candidates"] = keep
        if not keep:
            raise RuntimeError(f"pose_ref 굽기 실패로 후보가 남지 않음: {info['dropped']}")
    result["baking"] = info
    (d / "pose_candidates.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def run(photo, out, geo=None, job_id=None, person=None, solo=False, mirror=False, tags=None):
    """두 단계를 한 번에. 반환 (people.json 내용, pose_candidates.json 내용). 같은 프로세스에서 여러 번 부르면 모델을 다시 읽지 않음."""
    listing = detect_people(photo, out, geo, job_id)
    return listing, make_candidates(out, geo, job_id, person, solo, mirror, tags)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["all", "people", "candidates"], default="all")
    ap.add_argument("--photo", help="EXIF가 남아 있는 원본 사진 (people·all)")
    ap.add_argument("--out", required=True, help="결과 폴더 (없으면 만듦). candidates는 1단계와 같은 폴더")
    ap.add_argument("--geo", help="같은 사진의 기하 결과 폴더 (spatial_info.json, depth.npy)")
    ap.add_argument("--job-id")
    ap.add_argument("--person", help="따라 할 인물 (candidates·all). 없으면 추천 인물")
    ap.add_argument("--solo", action="store_true", help="따라하지 않음 (candidates·all)")
    ap.add_argument("--mirror", action="store_true")
    ap.add_argument("--tags", default="")
    a = ap.parse_args()
    if a.stage != "candidates" and not a.photo:
        ap.error("--photo가 필요함")
    if a.stage == "people":
        listing = detect_people(a.photo, a.out, a.geo, a.job_id)
        print(f"RESULT people={listing['status']} count={len(listing['people'])} "
              f"recommended={listing['recommended_person_id'] or 'none'}")
        return
    tags = [t for t in a.tags.split(",") if t]
    if a.stage == "all":
        listing, result = run(a.photo, a.out, a.geo, a.job_id, a.person, a.solo, a.mirror, tags)
    else:
        listing = json.loads((Path(a.out) / "people.json").read_text(encoding="utf-8"))
        result = make_candidates(a.out, a.geo, a.job_id, a.person, a.solo, a.mirror, tags)
    failure = result["failure"]
    print(f"RESULT people={listing['status']} person={(result['person'] or {}).get('person_id', 'none')} "
          f"candidates={len(result['candidates'])} failure={failure['code'] if failure else 'none'}")
    if failure:
        raise SystemExit(2)


if __name__ == "__main__":
    main()

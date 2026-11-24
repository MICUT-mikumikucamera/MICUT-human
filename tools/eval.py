"""인식 채점: 라벨 파일과 1단계 결과(out/<사진 이름>/)를 비교해 탐지율·판정 정확도를 따로 세고, 결과를 파일로 남김.

사용 (저장소 루트에서):
  .venv\\Scripts\\python tools/eval.py data/labels.public.csv --split test        # 채점 + out/eval_<날짜>_<라벨이름>.json 저장
  .venv\\Scripts\\python tools/eval.py data/labels.private.csv --run photos/test2  # 결과 없는 사진은 1단계부터 돌리고 채점
  .venv\\Scripts\\python tools/eval.py --compare out/eval_A.json out/eval_B.json   # 두 채점 결과 비교(규칙을 고치기 전후)
  .venv\\Scripts\\python tools/eval.py --template photos/test2 > data/labels.private.csv   # 사진 이름이 채워진 빈 라벨 표
라벨 형식: data/labels.example.csv. 빈 칸 = 모름(채점 제외), none = 그 손동작·하트가 없음.
  한 사진에 여러 사람을 채점하려면 사람마다 한 줄. person_x = 그 사람의 화면 가로 위치(0 왼쪽 ~ 1 오른쪽, 대충이면 됨) →
  찾은 사람 중 화면 범위 가운데가 가장 가까운 사람과 비교. 비우면 추천 인물. people·tags는 사진의 첫 줄 값만 씀.
  라벨은 결과를 보기 전에 적을 것(프로그램이 붙이는 p0·p1 번호 대신 위치로 사람을 지정하는 이유).
  split: tune = 기준값 조절에 쓴 사진, test·test2 = 마지막에 한 번만 채점할 사진. 정확도 근거는 시험용만.
같은 라벨·같은 결과 폴더면 같은 숫자가 나옴(무작위 없음).
"""
import argparse, csv, json, sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLUMNS = ["photo", "split", "people", "person_x", "left", "right", "heart", "face", "tags", "note"]
CONTENT_TAGS = ["indoor", "outdoor", "night", "sea", "sky", "stage"]   # 사진 내용 태그(scene_tags.py)만 채점. seat·wall은 기하 결과라 제외


def norm(v):
    return None if v in ("none", "None") else v


def read_labels(path, split):
    rows = [r for r in csv.DictReader(l for l in open(path, encoding="utf-8-sig") if not l.lstrip().startswith("#"))
            if not split or r["split"] == split]
    return [{c: (r.get(c) or "").strip() for c in COLUMNS} for r in rows]


def person_for(d, listing, x):
    """라벨의 사람 → (people/pN.json 내용, person_id). x가 비면 추천 인물."""
    people = listing["people"]
    if not people:
        return None, None
    if x == "":
        pid = listing["recommended_person_id"] or people[0]["person_id"]
    else:
        pid = min(people, key=lambda p: abs((p["bbox_norm"][0] + p["bbox_norm"][2]) / 2 - float(x)))["person_id"]
    return json.loads((d / "people" / f"{pid}.json").read_text(encoding="utf-8")), pid


def score(rows, out):
    n, items, seen = Counter(), [], set()
    def item(photo, what, want, got, ok):
        items.append({"photo": photo, "what": what, "label": want, "result": got, "ok": bool(ok)})
    for r in rows:
        photo = r["photo"]
        d = out / Path(photo).stem
        if not (d / "people.json").exists():
            n["결과 없음"] += 1
            continue
        listing = json.loads((d / "people.json").read_text(encoding="utf-8"))
        if photo not in seen:   # 사진 단위 항목(사람 수, 장면 태그)은 첫 줄만
            seen.add(photo)
            if r["people"]:
                want, got = int(r["people"]), len(listing["people"])
                n["사람 수 라벨"] += 1
                n["사람 수 일치"] += got == want
                item(photo, "사람 수", want, got, got == want)
                if want > 0:
                    n["사람 있는 사진"] += 1
                    n["사람 탐지"] += got > 0
            f = d / "scene_content.json"
            if r["tags"] and not f.exists():
                n["태그 결과 없음"] += 1   # 사진 내용 태그(11/19) 전에 만든 결과 폴더 → 1단계를 다시 돌려야 함
            elif r["tags"]:
                want = {t for t in r["tags"].replace(",", ";").split(";") if t}
                got = set(json.loads(f.read_text(encoding="utf-8"))["tags"])
                for t in CONTENT_TAGS:
                    if t in want or t in got:
                        k = "맞힘" if t in want and t in got else "빠뜨림" if t in want else "잘못 붙임"
                        n[f"태그 {k}"] += 1
                        item(photo, f"태그 {t}", t in want, t in got, k == "맞힘")
        user, pid = person_for(d, listing, r["person_x"])
        if not user:
            continue
        who = f"{pid}" + (f"(x={r['person_x']})" if r["person_x"] else "")
        for side in ("left", "right"):
            if r[side] == "":
                continue
            hand = user["hands"][side]
            if norm(r[side]) is not None:   # 손동작이 있는 손: 찾았는지 → 맞혔는지
                n["손동작 라벨"] += 1
                n["손 탐지"] += hand["detected"]
            if hand["detected"]:
                n["판정한 손"] += 1
                n["손동작 정답"] += hand["gesture"] == norm(r[side])
                item(photo, f"{who} {side} 손", r[side], hand["gesture"], hand["gesture"] == norm(r[side]))
        if r["heart"] != "":
            ok = user["hands"]["two_hand_heart"] == (r["heart"] == "1")
            n["하트 라벨"] += 1
            n["하트 정답"] += ok
            item(photo, f"{who} 양손 하트", r["heart"], int(user["hands"]["two_hand_heart"]), ok)
        if r["face"] != "" and user["face"]["detected"]:
            n["판정한 얼굴"] += 1
            n["표정 정답"] += user["face"]["preset"] == r["face"]
            item(photo, f"{who} 표정", r["face"], user["face"]["preset"], user["face"]["preset"] == r["face"])
    return n, items


def report(n, items):
    rate = lambda hit, total: f"{n[hit]}/{n[total]}" + (f" = {n[hit] / n[total]:.0%}" if n[total] else "")
    print("탐지율   사람:", rate("사람 탐지", "사람 있는 사진"), " 사람 수 일치:", rate("사람 수 일치", "사람 수 라벨"),
          " 손(손동작 있는 손):", rate("손 탐지", "손동작 라벨"))
    print("판정 정확도(찾은 것 중)   손동작:", rate("손동작 정답", "판정한 손"), " 표정:", rate("표정 정답", "판정한 얼굴"),
          " 양손 하트:", rate("하트 정답", "하트 라벨"))
    tags = n["태그 맞힘"] + n["태그 빠뜨림"] + n["태그 잘못 붙임"]
    if tags:
        print(f"장면 태그   맞힘 {n['태그 맞힘']}, 빠뜨림 {n['태그 빠뜨림']}, 잘못 붙임 {n['태그 잘못 붙임']}"
              + (f" (태그 파일 없는 사진 {n['태그 결과 없음']}장: 1단계를 다시 돌릴 것)" if n["태그 결과 없음"] else ""))
    if n["판정한 손"] >= 10 and n["손동작 정답"] == n["판정한 손"]:
        print(f"  (전부 맞아도 실제 오류율 상한은 약 3/n = {3 / n['판정한 손']:.0%})")
    for i in items:
        if not i["ok"]:
            print("  틀림:", i["photo"], i["what"], f"정답 {i['label']} / 결과 {i['result']}")


def compare(a_path, b_path):
    a, b = (json.loads(Path(p).read_text(encoding="utf-8")) for p in (a_path, b_path))
    print(f"이전 {a_path} ({a['labels']}, {a['date']})\n이후 {b_path} ({b['labels']}, {b['date']})")
    for k in sorted(set(a["counts"]) | set(b["counts"])):
        x, y = a["counts"].get(k, 0), b["counts"].get(k, 0)
        print(f"  {k:12s} {x:4d} → {y:4d}" + ("" if x == y else f"  ({y - x:+d})"))
    key = lambda i: (i["photo"], i["what"])
    old = {key(i): i for i in a["items"]}
    for i in b["items"]:
        o = old.get(key(i))
        if o and o["ok"] != i["ok"]:
            print("  " + ("고쳐짐" if i["ok"] else "나빠짐"), i["photo"], i["what"], f"{o['result']} → {i['result']} (정답 {i['label']})")


def template(folder):
    w = csv.writer(sys.stdout, lineterminator="\n")
    print("# 결과를 보기 전에 채울 것. 칸 설명은 data/labels.example.csv. split은 test2로 둠")
    w.writerow(COLUMNS)
    for p in sorted(Path(folder).iterdir()):
        if p.suffix.lower() in (".jpg", ".jpeg", ".png"):
            w.writerow([p.name, "test2"] + [""] * (len(COLUMNS) - 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("labels", nargs="?")
    ap.add_argument("--split", help="이 split만 채점(tune / test / test2)")
    ap.add_argument("--out", default=str(ROOT / "out"), help="1단계 결과 폴더들이 있는 곳")
    ap.add_argument("--run", metavar="PHOTO_DIR", help="결과가 없는 사진은 이 폴더의 사진으로 1단계(인식 + 사진 내용 태그)를 돌림")
    ap.add_argument("--compare", nargs=2, metavar=("A", "B"))
    ap.add_argument("--template", metavar="PHOTO_DIR")
    a = ap.parse_args()
    if a.compare:
        return compare(*a.compare)
    if a.template:
        return template(a.template)
    if not a.labels:
        ap.error("라벨 파일이 필요함")
    rows, out = read_labels(a.labels, a.split), Path(a.out)
    if a.run:
        sys.path.insert(0, str(ROOT))
        import run_human
        for photo in dict.fromkeys(r["photo"] for r in rows):
            d = out / Path(photo).stem
            if not (d / "people.json").exists() and (Path(a.run) / photo).exists():
                run_human.detect_people(Path(a.run) / photo, d)
    n, items = score(rows, out)
    print(f"사진 {len({r['photo'] for r in rows})}장, 라벨 {len(rows)}줄" + (f" (split={a.split})" if a.split else "") + f", 결과 없음 {n['결과 없음']}줄")
    report(n, items)
    saved = out / f"eval_{date.today():%Y%m%d}_{Path(a.labels).stem}{'_' + a.split if a.split else ''}.json"
    saved.write_text(json.dumps({"labels": str(a.labels), "split": a.split, "date": str(date.today()),
                                 "counts": dict(n), "items": items}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("저장:", saved)


if __name__ == "__main__":
    main()

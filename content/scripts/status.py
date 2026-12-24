#!/usr/bin/env python3
"""
content/scripts/status.py
청크 상태 리포트와 확정적 상태 전환

  python scripts/status.py                    # 읽기 전용. 전체 상태와 next_batch 를 JSON 으로 출력
  python scripts/status.py --advance 001 002  # 파일을 옮겨 다음 단계로 넘기고, 부를 에이전트를 출력

둘 다 --level topik56 을 붙이면 topik56/ 폴더를 대상으로 한다.

상태 (위에서부터 먼저 적용)
  PASSED          chunks/passed/{id}.json 이 있음
  MANUAL_REVIEW   chunks/manual_review/{id}.json 이 있음
  NEEDS_PATCH     현재 draft 에 대한 audit 이 있고 passed_all=false
  NEEDS_AUDIT     draft 는 있지만 유효한 audit 이 없음 (audit 뒤에 draft 가 수정된 경우 포함)
  NEEDS_GENERATE  raw 만 있음

재시도 횟수는 chunks/audit/history/ 에 보관된 지난 audit 의 수다. 별도 상태 파일이 없으므로
중단해도 같은 지점에서 이어진다.

--advance 가 하는 일
  1. audit 이 passed_all=true 이고 Gate 1 도 통과하면 draft 를 passed 로 복사한다.
  2. 수정 전 draft 에 대한 audit 이나 형식이 틀린 audit 은 history 로 옮긴다.
  3. audit 이 없는 draft 는 Gate 1 을 실행한다. 통과한 것만 critic 에게 보내고, 실패하면
     사유를 audit 형식으로 남겨 patcher 에게 보낸다. JSON 이 깨졌으면 generator 가 다시 만든다.
  4. 재시도 3회 뒤에도 실패하면 draft 와 audit 을 manual_review 로 옮긴다.
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import json
import shutil
from collections import Counter
from pathlib import Path

from gate1_check import check_chunk
from levels import CHUNKS_DIR, LEVEL, add_level_argument

MAX_RETRIES = 3
BATCH_SIZE = 5
STATES = ("PASSED", "MANUAL_REVIEW", "NEEDS_PATCH", "NEEDS_AUDIT", "NEEDS_GENERATE")
AGENTS = {"NEEDS_PATCH": "patcher", "NEEDS_AUDIT": "critic", "NEEDS_GENERATE": "generator"}
HISTORY_DIR = CHUNKS_DIR / "audit" / "history"


def draft_path(cid: str) -> Path:
    return CHUNKS_DIR / "draft" / f"{cid}.json"


def audit_path(cid: str) -> Path:
    return CHUNKS_DIR / "audit" / f"{cid}_audit.json"


def raw_ids(cid: str) -> list[str]:
    return [r["id"] for r in json.loads((CHUNKS_DIR / "raw" / f"{cid}.json").read_text(encoding="utf-8"))]


def read_audit(cid: str) -> tuple[dict | None, str | None]:
    """(audit, 문제). 문제가 있으면 그 audit 은 판정으로 인정하지 않는다."""
    path = audit_path(cid)
    if not path.exists():
        return None, None
    if path.stat().st_mtime_ns < draft_path(cid).stat().st_mtime_ns:
        return None, "audit 뒤에 draft 가 수정됨"
    try:
        audit = json.loads(path.read_bytes().decode("utf-8-sig"))
        passed, failures = audit["passed_all"], audit["failures"]
        failed_ids = {f["id"] for f in failures}
    except (ValueError, KeyError, TypeError) as e:
        return None, f"audit 형식 오류: {type(e).__name__} {e}"
    if passed is not (not failures):
        return None, "passed_all 과 failures 가 서로 맞지 않음"
    if audit.get("source") != "gate1":
        ids = raw_ids(cid)
        if audit.get("checked_count") != len(ids):
            return None, f"전체를 검사하지 않음 (checked_count={audit.get('checked_count')}, 단어 {len(ids)}개)"
        if failed_ids - set(ids):
            return None, f"raw 에 없는 ID: {sorted(failed_ids - set(ids))}"
    return audit, None


def inspect(cid: str) -> dict:
    info = {"id": cid, "state": "", "retry_count": len(list(HISTORY_DIR.glob(f"{cid}_*.json")))}
    if (CHUNKS_DIR / "passed" / f"{cid}.json").exists():
        info["state"] = "PASSED"
    elif (CHUNKS_DIR / "manual_review" / f"{cid}.json").exists():
        info["state"] = "MANUAL_REVIEW"
    elif not draft_path(cid).exists():
        info["state"] = "NEEDS_GENERATE"
    else:
        audit, problem = read_audit(cid)
        if audit and not audit["passed_all"]:
            info["state"] = "NEEDS_PATCH"
            info["failed_ids"] = sorted({f["id"] for f in audit["failures"]})
        else:
            info["state"] = "NEEDS_AUDIT"
            if audit:
                info["note"] = "critic 통과. --advance 로 확정 필요"
            elif problem:
                info["note"] = problem
    return info


# ---------------------------------------------------------------- 상태 전환

def archive(path: Path, cid: str, kind: str) -> None:
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)
    n = len(list(HISTORY_DIR.glob(f"{cid}_*.json"))) + 1
    path.replace(HISTORY_DIR / f"{cid}_{kind}_r{n}.json")


def write_gate1_audit(cid: str, result: dict) -> None:
    audit = {
        "chunk_id": cid,
        "source": "gate1",
        "passed_all": False,
        "checked_count": result["expected_count"],
        "checkedSummary": f"Gate 1 실패 {len(result['failures'])}건. critic 은 아직 검사하지 않음.",
        "failures": [{"id": f["id"], "word": f["word"], "axis": "gate1", "evidence": " / ".join(f["reasons"]),
                      "counterexample": "", "ruleRef": "scripts/gate1_check.py",
                      "minimalFix": "evidence 의 항목이 모두 해소되도록 이 ID 만 고친다."}
                     for f in result["failures"]],
    }
    audit_path(cid).write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def quarantine(cid: str) -> None:
    folder = CHUNKS_DIR / "manual_review"
    folder.mkdir(parents=True, exist_ok=True)
    draft_path(cid).replace(folder / f"{cid}.json")
    if audit_path(cid).exists():
        audit_path(cid).replace(folder / f"{cid}_audit.json")


def advance(cid: str) -> None:
    info = inspect(cid)
    if info["state"] not in ("NEEDS_PATCH", "NEEDS_AUDIT"):
        return
    audit, _ = read_audit(cid)

    if audit is None or audit["passed_all"]:
        result = check_chunk(cid)
        if audit and result["passed"]:
            target = CHUNKS_DIR / "passed" / f"{cid}.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(draft_path(cid), target)
            return
        if audit_path(cid).exists():
            archive(audit_path(cid), cid, "audit")
        if result["fatal"]:
            if inspect(cid)["retry_count"] >= MAX_RETRIES:
                quarantine(cid)
            else:
                archive(draft_path(cid), cid, "broken")
            return
        if not result["passed"]:
            write_gate1_audit(cid, result)

    # 3번 고친 뒤에도 실패했거나, critic 이 형식에 맞는 audit 을 계속 내지 못한 청크
    info = inspect(cid)
    limit = MAX_RETRIES if info["state"] == "NEEDS_PATCH" else MAX_RETRIES + 1
    if info["retry_count"] >= limit:
        quarantine(cid)


# ---------------------------------------------------------------- 출력

def report() -> dict:
    chunks = [inspect(p.stem) for p in sorted((CHUNKS_DIR / "raw").glob("*.json"))]
    counts = Counter(c["state"] for c in chunks)
    waiting = sorted((c for c in chunks if c["state"] in AGENTS), key=lambda c: STATES.index(c["state"]))
    return {
        "level": LEVEL,
        "progress": f"{counts['PASSED']}/{len(chunks)}",
        "counts": {s: counts[s] for s in STATES},
        "next_batch": waiting[:BATCH_SIZE],
        "chunks": chunks,
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="청크 상태 리포트")
    ap.add_argument("--advance", nargs="+", metavar="ID", help="지정한 청크를 다음 단계로 넘긴다")
    add_level_argument(ap)
    args = ap.parse_args()
    if not args.advance:
        print(json.dumps(report(), ensure_ascii=False, indent=2))
        return 0

    ids = [cid.zfill(3) for cid in args.advance]
    unknown = [cid for cid in ids if not (CHUNKS_DIR / "raw" / f"{cid}.json").exists()]
    if unknown:
        print(json.dumps({"error": f"chunks/raw 에 없는 청크: {unknown}"}, ensure_ascii=False))
        return 2
    results = []
    for cid in ids:
        advance(cid)
        info = inspect(cid)
        results.append({**info, "next_agent": AGENTS.get(info["state"])})
    print(json.dumps({"level": LEVEL, "progress": report()["progress"], "advanced": results}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

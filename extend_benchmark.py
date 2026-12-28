"""Extend compatible pilot reports one case at a time without overwriting them."""
import json
from pathlib import Path
from getpass import getpass
from benchmark import CASES, GOLD, MODEL, evaluate


def existing(mode):
    path=Path(f"extended-{mode}.json")
    if not path.exists():
        path=Path(f"report-{mode}.json")
    if not path.exists():
        return []
    data=json.loads(path.read_text())
    rows=data["cases"]
    if (data["mode"]!=mode or data["model"]!=MODEL or len(rows)>len(CASES)
        or any((r["text"],r["expected"])!=(text,GOLD[label])
               for r,(text,label) in zip(rows,CASES))):
        raise ValueError(f"Incompatible report {path}")
    if rows and rows[-1]["error"]:
        rows=rows[:-1]
    if any(r["error"] for r in rows):
        raise ValueError("Unexpected incomplete case")
    return rows


def extend(key):
    runs={m:existing(m) for m in ("direct","staged")}
    for i in range(len(CASES)):
        for mode,rows in runs.items():
            if i<len(rows):
                continue
            row=evaluate(mode,1,key,start=i)["cases"][0]
            if row["error"]:
                print(mode,i+1,row["error"],"Rerun to resume.")
                return
            rows.append(row)
            path=Path(f"extended-{mode}.json")
            tmp=path.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(model=MODEL,mode=mode,cases=rows),indent=2))
            tmp.replace(path)
            print(mode,len(rows),"cases,",sum(x["correct"] for x in rows),"correct",flush=True)
    for mode,rows in runs.items():
        print(mode,sum(x["correct"] for x in rows),"/",len(rows),"correct,",
              sum(x["calls"] for x in rows),"logical calls")


if __name__=="__main__":
    extend(getpass("Gemini key (hidden): "))

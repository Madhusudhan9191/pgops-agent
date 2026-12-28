import json
from pathlib import Path
from hybrid import ROOT, scenarios, route, ACTIONS, rules

def report():
    rows=scenarios()
    cache=json.loads((ROOT/"hybrid-live.json").read_text())
    assert set(cache)=={x for x,y in rows if not route(x)}
    matrix=[[0]*4 for _ in ACTIONS]
    failures=[]
    for x,y in rows:
        a=route(x) or cache[x]
        matrix[ACTIONS.index(y)][ACTIONS.index(a)]+=1
        if a!=y:
            failures.append(dict(text=x,expected=y,predicted=a,source="rule" if route(x) else "model"))
    scores={}
    for i,name in enumerate(ACTIONS):
        tp=matrix[i][i]
        predicted=sum(r[i] for r in matrix)
        actual=sum(matrix[i])
        scores[name]=dict(precision=tp/predicted if predicted else 0,recall=tp/actual,f1=2*tp/(actual+predicted))
    return dict(count=len(rows),correct=len(rows)-len(failures),baseline=sum(rules(x)==y for x,y in rows),
                model_cases=len(cache),labels=ACTIONS,actual_by_predicted=matrix,scores=scores,
                macro={k:sum(row[k] for row in scores.values())/4 for k in ("precision","recall","f1")},errors=failures)

if __name__=="__main__":
    r=report()
    (ROOT/"evaluation.json").write_text(json.dumps(r,indent=2))
    print(r["macro"],r["scores"])

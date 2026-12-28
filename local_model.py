import os
os.environ["HF_HUB_OFFLINE"]="1"
os.environ["HF_HUB_DISABLE_PROGRESS_BARS"]="1"
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from tools_layer import INCIDENTS
from functools import lru_cache

@lru_cache(maxsize=1)
def load():
    torch.set_num_threads(3)
    name="google/flan-t5-base"
    return (AutoTokenizer.from_pretrained(name,local_files_only=True),
            AutoModelForSeq2SeqLM.from_pretrained(name,local_files_only=True).eval())

@torch.inference_mode()
def classify(description):
    tok,model=load()
    labels=["maintenance","payment","safety","other"]
    prompt=f"Which department should handle this complaint? {description}\nOPTIONS:\n- maintenance\n- payment\n- safety\n- other"
    x=tok([prompt]*4,return_tensors="pt")
    y=tok(labels,padding=True,return_tensors="pt").input_ids
    mask=y.ne(tok.pad_token_id)
    logits=model(**x,labels=y).logits
    scores=logits.log_softmax(-1).gather(-1,y.unsqueeze(-1)).squeeze(-1)
    return labels[int(((scores*mask).sum(1)/mask.sum(1)).argmax())]

if __name__=="__main__":
    for i in INCIDENTS.values():
        print(i.id,classify(i.description),i.category,flush=True)

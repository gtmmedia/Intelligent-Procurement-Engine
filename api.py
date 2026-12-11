from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from engine import parse_quote, compare

app = FastAPI(title='Intelligent Procurement Engine', version='0.1.0')

class QuoteInput(BaseModel):
    source: str = Field(min_length=1,max_length=200)
    text: str = Field(min_length=1,max_length=100000)

class CompareInput(BaseModel):
    demand: dict[str,str]
    currency: str = 'INR'
    max_lead_days: int = Field(ge=0,le=3650)
    quotes: list[QuoteInput] = Field(min_length=1,max_length=30)

@app.get('/health')
def health(): return {'status':'ok'}

@app.post('/compare')
def evaluate(req:CompareInput):
    good=[]; rejected=[]
    for q in req.quotes:
        try: good.append(parse_quote(q.source,q.text))
        except ValueError as exc: rejected.append({'source':q.source,'error':str(exc)})
    try: result=compare(good,req.demand,req.currency,req.max_lead_days)
    except ValueError as exc: raise HTTPException(422,str(exc)) from exc
    result['rejected_sources']=rejected
    return result

from pathlib import Path
from decimal import Decimal
import json
import pytest
from engine import parse_quote, compare, llm_propose_lines, money
from fastapi.testclient import TestClient
from api import app

EX = Path(__file__).resolve().parents[1]/'examples'
TEXT=(EX/'supplier_a.txt').read_text()

def test_real_fixture_ranking():
    q=[parse_quote(p.name,p.read_text()) for p in sorted(EX.glob('supplier_*.txt'))]
    result=compare(q,{'BEARING-6204':'100','BOLT-M8':'200'},'INR',10)
    assert result['recommended_candidate']=='Meridian Supplies (synthetic)'
    assert result['status']=='human_review_required'
    assert result['quotes'][2]['flags']==['lead_time_exceeded']
    assert result['quotes'][0]['total']=='13480.00'
    assert result['quotes'][1]['total']=='13036.00'

@pytest.mark.parametrize('replacement', ['NaN','Infinity','-2','1000000001'])
def test_bad_numeric(replacement):
    with pytest.raises(ValueError): money(replacement)

def test_duplicate_sku_rejected():
    with pytest.raises(ValueError): parse_quote('a',TEXT+'BOLT-M8,2,2\n')

def test_missing_field_rejected():
    with pytest.raises(ValueError): parse_quote('a',TEXT.replace('shipping: 500\n',''))

def test_currency_and_quantity_review():
    q=parse_quote('a',TEXT.replace('INR','USD'))
    result=compare([q],{'BEARING-6204':'99','BOLT-M8':'200'},'INR',10)
    assert result['recommended_candidate'] is None
    assert set(result['quotes'][0]['flags'])=={'currency_mismatch','quantity_mismatch'}

def test_evidence_suggestion_filter():
    data={'suggestions':[{'line':1,'text':'supplier: A','field':'supplier'},{'line':2,'text':'made up','field':'item'},{'line':999,'text':'x','field':'item'}]}
    res=llm_propose_lines('supplier: A\nitem line',lambda _:json.dumps(data))
    assert len(res)==1 and res[0]['status']=='human_review_required'

def test_api():
    res=TestClient(app).post('/compare',json={'demand':{'BEARING-6204':'100','BOLT-M8':'200'},'currency':'INR','max_lead_days':10,'quotes':[{'source':'a','text':TEXT}]})
    assert res.status_code==200 and res.json()['recommended_candidate']=='Apex Components (synthetic)'

def test_duplicate_supplier_names_fail_closed():
    q=parse_quote('a',TEXT)
    r=compare([q,q],{'BEARING-6204':'100','BOLT-M8':'200'},'INR',10)
    assert r['recommended_candidate'] is None
    assert all('duplicate_supplier_name' in x['flags'] for x in r['quotes'])

def test_malformed_csv_is_value_error():
    with pytest.raises(ValueError):parse_quote('a',TEXT+'"unfinished\n')

def test_source_evidence_preserved():
    q=parse_quote('a',TEXT)
    assert q.items[0].evidence.line==7 and q.items[0].evidence.text=='BEARING-6204,100,100'

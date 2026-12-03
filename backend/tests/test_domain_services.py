from types import SimpleNamespace
from app.services.recovery import recommend
from app.services.matching import rank_stakeholders
from app.services.routing import haversine_km, nearest_neighbour

def test_recovery_rule_is_explainable():
    r=recommend('cardboard'); assert r['pathway']=='Cardboard recycling'; assert 'Flatten' in r['instructions']; assert r['rationale']

def test_matching_requires_category_and_capacity():
    recovery=SimpleNamespace(category='plastic')
    good=SimpleNamespace(id=1,name='Recycler',active=True,accepted_categories=['plastic'],capacity_kg=100,latitude=None,longitude=None)
    bad=SimpleNamespace(id=2,name='Too small',active=True,accepted_categories=['plastic'],capacity_kg=1,latitude=None,longitude=None)
    wrong=SimpleNamespace(id=3,name='Wrong material',active=True,accepted_categories=['glass'],capacity_kg=100,latitude=None,longitude=None)
    result=rank_stakeholders(recovery,[good,bad,wrong],10)
    assert len(result)==1 and result[0]['stakeholder'].id==1 and result[0]['score']>0

def test_routing_distance_and_order():
    assert haversine_km((0,0),(0,1)) > 100
    points=[{'id':2,'latitude':0,'longitude':2},{'id':1,'latitude':0,'longitude':0.1}]
    assert nearest_neighbour((0,0),points)[0]['id']==1

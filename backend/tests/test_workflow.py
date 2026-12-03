def test_records_forecast_schedule_recovery_matching_dashboard(client,auth_headers,monkeypatch):
    async def fake_osrm_route(coordinates):
        return {"distance_km": 4.2, "duration_minutes": 13.5, "provider": "test-osrm", "geometry": None}
    monkeypatch.setattr("app.api.routes.osrm_route", fake_osrm_route)
    h=auth_headers
    p=client.post('/api/v1/collection-points',headers=h,json={'name':'North Depot','latitude':12.97,'longitude':77.59,'capacity_kg':100,'service_minutes':15})
    assert p.status_code==201,p.text
    for day,qty in [('2026-10-18T00:00:00Z',20),('2026-10-19T00:00:00Z',25),('2026-10-20T00:00:00Z',22)]:
        r=client.post('/api/v1/waste-records',headers=h,json={'scope':'north','category':'cardboard','quantity_kg':qty,'observed_at':day})
        assert r.status_code==201,r.text
    f=client.post('/api/v1/forecasts',headers=h,json={'scope':'north','horizon_days':3,'category':'cardboard'})
    assert f.status_code==201,f.text; assert len(f.json())==3
    s=client.post('/api/v1/schedules',headers=h,json={'scope':'north','forecast_ids':[f.json()[0]['id']]})
    assert s.status_code==201,s.text
    assert len(s.json())>=1
    route=client.post('/api/v1/routes',headers=h,json={'schedule_ids':[s.json()[0]['id']],'start_latitude':12.9,'start_longitude':77.5})
    assert route.status_code==200,route.text; assert route.json()['stop_order']
    record=client.get('/api/v1/waste-records?scope=north',headers=h).json()[0]
    rec=client.post(f"/api/v1/recovery/{record['id']}",headers=h); assert rec.status_code==200,rec.text
    stakeholder=client.post('/api/v1/stakeholders',headers=h,json={'name':'Cardboard Recycler','stakeholder_type':'recycler','accepted_categories':['cardboard'],'capacity_kg':1000})
    assert stakeholder.status_code==201,stakeholder.text
    match=client.post(f"/api/v1/matching/{rec.json()['id']}",headers=h); assert match.status_code==200,match.text; assert len(match.json()['matches'])==1
    dash=client.get('/api/v1/dashboard',headers=h); assert dash.status_code==200; assert dash.json()['metrics']['waste_records']==3

def test_forecast_without_history_is_controlled(client,auth_headers):
    r=client.post('/api/v1/forecasts',headers=auth_headers,json={'scope':'missing','horizon_days':7})
    assert r.status_code==422 and 'No historical' in r.text

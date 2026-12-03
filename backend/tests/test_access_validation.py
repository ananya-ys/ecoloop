"""Regression tests for request validation and role-protected features."""


def test_protected_routes_reject_missing_bearer_token(client):
    assert client.get('/api/v1/waste-records').status_code == 401
    assert client.get('/api/v1/dashboard').status_code == 401
    assert client.get('/api/v1/stakeholders').status_code == 401


def test_invalid_waste_category_and_quantity_are_rejected(client, auth_headers):
    bad_category = client.post(
        '/api/v1/waste-records',
        headers=auth_headers,
        json={'scope': 'north', 'category': 'moon-rock', 'quantity_kg': 3},
    )
    assert bad_category.status_code == 422

    bad_quantity = client.post(
        '/api/v1/waste-records',
        headers=auth_headers,
        json={'scope': 'north', 'category': 'cardboard', 'quantity_kg': 0},
    )
    assert bad_quantity.status_code == 422


def test_operator_cannot_read_analyst_audit_endpoint(client, auth_headers):
    response = client.get('/api/v1/audit-logs', headers=auth_headers)
    assert response.status_code == 403


def test_invalid_or_duplicate_route_schedule_ids_rejected(client, auth_headers):
    missing = client.post(
        '/api/v1/routes',
        headers=auth_headers,
        json={'schedule_ids': [999999], 'start_latitude': 12.9, 'start_longitude': 77.6},
    )
    assert missing.status_code == 404

    duplicate = client.post(
        '/api/v1/routes',
        headers=auth_headers,
        json={'schedule_ids': [1, 1], 'start_latitude': 12.9, 'start_longitude': 77.6},
    )
    assert duplicate.status_code == 422


def test_stakeholder_category_filter(client, auth_headers):
    create = client.post(
        '/api/v1/stakeholders',
        headers=auth_headers,
        json={
            'name': 'Filter Test Recycler',
            'stakeholder_type': 'recycler',
            'accepted_categories': ['cardboard'],
            'capacity_kg': 100,
        },
    )
    assert create.status_code == 201, create.text

    result = client.get('/api/v1/stakeholders?category=cardboard', headers=auth_headers)
    assert result.status_code == 200, result.text
    assert any('cardboard' in item['accepted_categories'] for item in result.json())

    invalid = client.get('/api/v1/stakeholders?category=unknown', headers=auth_headers)
    assert invalid.status_code == 422

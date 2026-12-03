def test_health(client):
    response=client.get('/health'); assert response.status_code==200; assert response.json()['status']=='ok'

def test_auth_register_login_and_me(client):
    payload={'email':'a@example.com','full_name':'A Person','password':'long-enough-password','role':'operator'}
    assert client.post('/api/v1/auth/register',json=payload).status_code==201
    assert client.post('/api/v1/auth/register',json=payload).status_code==409
    login=client.post('/api/v1/auth/login',json={'email':payload['email'],'password':payload['password']})
    assert login.status_code==200
    assert client.get('/api/v1/auth/me',headers={'Authorization':'Bearer '+login.json()['access_token']}).status_code==200
    assert client.get('/api/v1/auth/me').status_code==401

def test_password_is_not_returned(client):
    r=client.post('/api/v1/auth/register',json={'email':'b@example.com','full_name':'B Person','password':'long-enough-password'})
    assert r.status_code==201 and 'password' not in r.json() and 'password_hash' not in r.json()

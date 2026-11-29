from test_api import client, packet, AUTH, UPLOAD


def test_paging_order_stats_and_empty_page(client):
    packets = [packet(priority=p) for p in (3, 1, 2, 1)]
    for p in packets:
        assert client.post('/api/v1/sos', headers=UPLOAD, json=p).status_code == 201
    first = client.get('/api/v1/sos?limit=2', headers=AUTH).json()
    second = client.get('/api/v1/sos?limit=2&offset=2', headers=AUTH).json()
    assert first['total'] == second['total'] == 4
    assert [r['effective_priority'] for r in first['items']] == [1, 1]
    assert [r['effective_priority'] for r in second['items']] == [2, 3]
    assert not ({r['message_id'] for r in first['items']} & {r['message_id'] for r in second['items']})
    assert client.get('/api/v1/sos?offset=100', headers=AUTH).json() == {'items': [], 'total': 4}
    assert client.get('/api/v1/sos?limit=0', headers=AUTH).status_code == 422
    stats = client.get('/api/v1/stats', headers=AUTH).json()
    assert stats == {'total':4, 'statuses':{'NEW':4}, 'open_priorities':{'1':2,'2':1,'3':1}}


def test_search_and_status_filter_apply_before_paging(client):
    packets = [
        packet(text='Diễn tập: nước sạch tại khu A', location_text='Khu A', priority=3),
        packet(text='Diễn tập: cần sơ tán tại khu B', location_text='Khu B', priority=1),
        packet(text='Diễn tập: kiểm tra tại khu C', location_text='Khu C', priority=2),
    ]
    for p in packets:
        assert client.post('/api/v1/sos', headers=UPLOAD, json=p).status_code == 201
    target = packets[1]
    assert client.patch(f"/api/v1/sos/{target['message_id']}", headers=AUTH,
                        json={'version': 1, 'status': 'VERIFIED'}).status_code == 200

    searched = client.get('/api/v1/sos?q=KHU%20B&limit=1', headers=AUTH).json()
    assert searched['total'] == 1
    assert searched['items'][0]['message_id'] == target['message_id']
    filtered = client.get('/api/v1/sos?status=VERIFIED&limit=1', headers=AUTH).json()
    assert filtered['total'] == 1
    assert filtered['items'][0]['message_id'] == target['message_id']
    assert client.get('/api/v1/sos?status=INVALID', headers=AUTH).status_code == 422


def test_priority_reason_and_resolved_rejection(client):
    p = packet()
    client.post('/api/v1/sos', headers=UPLOAD, json=p)
    path = f"/api/v1/sos/{p['message_id']}"
    assert client.patch(path+'/priority', headers=AUTH, json={'version':1,'priority':1,'reason':'   '}).status_code == 422
    for version, status in enumerate(('VERIFIED','ASSIGNED','RESOLVED'),1):
        assert client.patch(path, headers=AUTH, json={'version':version,'status':status,'assigned_team':'Đội thử'}).status_code == 200
    assert client.patch(path+'/priority', headers=AUTH, json={'version':4,'priority':1,'reason':'thử sửa tin đóng'}).status_code == 422
    assert client.get('/api/v1/stats', headers=AUTH).json()['open_priorities'] == {}
    events = client.get(path+'/events', headers=AUTH).json()
    assert [e['event'] for e in events] == ['RECEIVED','VERIFIED','ASSIGNED','RESOLVED']

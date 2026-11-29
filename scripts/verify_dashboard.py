"""Real Chromium + HTTP acceptance checks against a local drill stack.

Requires: pip install playwright; playwright install chromium.
Uses .env locally; never prints credentials. Creates signed drill fixtures, retained
in the development database. No intercepted routes or mocked API responses.
"""
import argparse
import getpass
import json
import os
import sys
import time
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend' / 'tests'))
from test_api import packet


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://localhost:18080')
    parser.add_argument('--artifacts', type=Path, default=Path('artifacts/private/browser'))
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    settings = dict(line.split('=', 1) for line in (root / '.env').read_text().splitlines() if '=' in line and not line.startswith('#'))
    username = os.environ.get('RESCUELINK_TEST_USERNAME') or input('Dashboard username: ').strip()
    password = os.environ.get('RESCUELINK_TEST_PASSWORD') or getpass.getpass('Dashboard password: ')
    with httpx.Client(base_url=args.url, timeout=15) as auth_client:
        login = auth_client.post('/api/v1/auth/login', json={'username': username, 'password': password})
        if login.status_code != 200:
            raise SystemExit('Dashboard login failed. Initialize an admin account first; credentials were not printed.')
        auth = {'Authorization': 'Bearer ' + login.json()['access_token']}
    upload = {'X-Drill-Key': settings['DRILL_KEY']}
    args.artifacts.mkdir(parents=True, exist_ok=True)
    with httpx.Client(base_url=args.url, timeout=15) as api:
        # Enough real records to exercise both pages. Each has a distinct source key.
        total = api.get('/api/v1/stats', headers=auth).json()['total']
        for index in range(max(0, 101-total)):
            p = packet(priority=3, text=f'DIỄN TẬP: fixture phân trang {index}', location_text=f'Điểm kiểm thử trang {index}')
            response = api.post('/api/v1/sos', headers=upload, json=p)
            assert response.status_code == 201, response.status_code
            time.sleep(.25)
        fixture_place = f'Điểm nghiệm thu trình duyệt {time.time_ns()}'
        fixture = packet(priority=1, text='DIỄN TẬP: cần hỗ trợ kiểm thử giao diện', location_text=fixture_place)
        response = api.post('/api/v1/sos', headers=upload, json=fixture)
        assert response.status_code == 201
        target = '/api/v1/sos/' + fixture['message_id']
        checks = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
            page = browser.new_page(viewport={'width':1600,'height':1100}, accept_downloads=True)
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(args.url)
            page.get_by_label('Tên đăng nhập').fill(username)
            page.get_by_label('Mật khẩu').fill('invalid-password-which-is-long-enough')
            page.get_by_role('button', name='Đăng nhập →').click()
            expect(page.get_by_role('alert')).to_contain_text('không đúng')
            page.get_by_label('Mật khẩu').fill(password)
            page.get_by_role('button', name='Đăng nhập →').click()
            expect(page.locator('.sos-card')).to_have_count(100)
            checks.append('auth and list')
            page.get_by_role('button', name='Trang sau').click()
            expect(page.locator('.sync-line')).to_contain_text('Trang 2')
            expect(page.locator('.sos-card').first).to_be_visible()
            page.get_by_role('button', name='Trang trước').click()
            expect(page.locator('.sos-card')).to_have_count(100)
            checks.append('pagination')
            search = page.get_by_label('Tìm SOS')
            search.fill('không tồn tại zzzzzz')
            expect(page.get_by_role('heading', name='Chưa có yêu cầu')).to_be_visible()
            search.fill(fixture_place)
            expect(page.locator('.sos-card')).to_have_count(1)
            page.get_by_label('Lọc trạng thái').select_option('RESOLVED')
            expect(page.locator('.sos-card')).to_have_count(0)
            page.get_by_label('Lọc trạng thái').select_option('ALL')
            page.locator('.sos-card').click()
            expect(page.get_by_role('heading', name='Chi tiết yêu cầu')).to_be_visible()
            expect(page.locator('.map-pin')).to_have_count(1)
            page.get_by_role('button', name='Xem tất cả điểm').click()
            page.get_by_role('button', name='Xem heatmap').click()
            expect(page.get_by_role('button', name='Ẩn heatmap')).to_be_visible()
            page.get_by_role('button', name='Ẩn heatmap').click()
            checks.append('search/filter/empty/map/heatmap/detail')
            # A second real operator modifies the record before this browser saves.
            response = api.patch(target+'/priority', headers=auth, json={'version':1,'priority':1,'reason':'Cập nhật từ người trực thứ hai'})
            assert response.status_code == 200
            page.get_by_role('button', name='Xác nhận đã kiểm tra').click()
            expect(page.get_by_role('alert')).to_contain_text('Dữ liệu đã thay đổi')
            page.wait_for_timeout(5500)
            expect(page.get_by_role('alert')).to_contain_text('Dữ liệu đã thay đổi')
            checks.append('real conflict survives polling')
            page.get_by_role('button', name='Xác nhận đã kiểm tra').click()
            expect(page.get_by_label('Đội nhận nhiệm vụ')).to_be_visible()
            expect(page.get_by_role('button', name='Phân công đội')).to_be_disabled()
            page.get_by_label('Đội nhận nhiệm vụ').fill('Đội nghiệm thu Chromium')
            page.get_by_role('button', name='Phân công đội').click()
            expect(page.get_by_role('button', name='Xác nhận đã hoàn tất')).to_be_visible()
            page.get_by_label('Mức điều phối', exact=False).select_option('2')
            page.get_by_placeholder('Lý do điều chỉnh (bắt buộc)').fill('Đã kiểm tra tại điểm diễn tập')
            page.get_by_role('button', name='Lưu mức điều phối').click()
            expect(page.locator('.timeline')).to_contain_text('Đã kiểm tra tại điểm diễn tập')
            expect(page.locator('.timeline')).to_contain_text('Đội nghiệm thu Chromium')
            page.get_by_role('button', name='Xác nhận đã hoàn tất').click()
            expect(page.locator('.detail .state')).to_have_text('Đã hoàn tất')
            expect(page.locator('.timeline li')).to_have_count(6)
            checks.append('workflow/priority/reason/team/audit')
            page.get_by_placeholder('Nhập nội dung diễn tập…').fill('Diễn tập có người bất tỉnh cần giúp')
            page.get_by_role('button', name='Phân loại thử', exact=True).click()
            expect(page.locator('.research-panel')).to_contain_text('tfidf-logreg-demo-v0.2')
            with page.expect_download() as download:
                page.get_by_role('button', name='Xuất CSV', exact=False).click()
            csv_path = args.artifacts/'dashboard.csv'
            download.value.save_as(csv_path)
            assert fixture['message_id'] in csv_path.read_text(encoding='utf-8-sig')
            row = next(r for r in api.get('/api/v1/sos?limit=500', headers=auth).json()['items'] if r['message_id'] == fixture['message_id'])
            assert row['status'] == 'RESOLVED' and row['effective_priority'] == 2 and row['body']['priority'] == 1
            assert row['ai']['model_version'] == 'tfidf-logreg-demo-v0.2'
            checks.append('AI/CSV/persisted source unchanged')
            page.context.set_offline(True)
            page.get_by_role('button', name='Tải lại', exact=True).click()
            expect(page.locator('.sync-line')).to_contain_text('Mất đồng bộ:')
            page.context.set_offline(False)
            page.get_by_role('button', name='Tải lại', exact=True).click()
            expect(page.locator('.sync-line')).not_to_contain_text('Mất đồng bộ:')
            checks.append('network loss and recovery')
            page.screenshot(path=str(args.artifacts/'dashboard.png'), full_page=True)
            assert not errors, errors
            browser.close()
        report = {'checks':checks,'page_errors':errors,'message_id':fixture['message_id'],'url':args.url}
        (args.artifacts/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
        print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()

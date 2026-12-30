"""Download both Groups worksheets through the authenticated UI and read them back."""
import functools
import http.server
import json
import threading
from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1] / 'deployment' / 'workspace'
service = 'https://abcdefghijklmnopqrst.supabase.co'


def employee(group, key, lives, year=2026, status='ENROLLED'):
    return dict(group=group, email=key+'@example.test', name='PRIVATE NAME', phone='PRIVATE PHONE',
                status=status, lives=lives, state='NY', carrier='Aetna', effective=f'01/01/{year}',
                termination='', consent='2026-11-16')


baseline = [employee('North', 'one', 2), employee('South', 'two', 1),
            employee('West', 'three', 5), employee('Other', 'four', 4)]
current = [employee('North', 'one', 3, 2027), employee('North', 'five', 1, 2027),
           employee('South', 'six', 2, 2027), employee('West', 'three', 5, 2027, 'WAIVED'),
           employee('=1+2', 'seven', 2, 2027)]
state = dict(role='viewer', export_role='viewer', current=current, checks=0)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def handle(route):
    request = route.request
    headers = {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*',
               'Access-Control-Allow-Headers': 'apikey,authorization,content-type',
               'Access-Control-Allow-Methods': 'POST,GET,OPTIONS'}
    if request.method == 'OPTIONS':
        route.fulfill(status=204, headers=headers)
        return
    if request.url.endswith('/auth/v1/user'):
        result = dict(id='member', email='member@thebigplan.com')
    elif request.url.endswith('/load_dashboard'):
        result = dict(member=dict(id='member', email='member@thebigplan.com', role=state['role']),
                      baseline=baseline, current=state['current'], history=[], assignments={'North': 'Jordan', 'South': 'Sam'},
                      parents=dict(North='Portfolio', South='Portfolio', West='Portfolio'),
                      nonRenewals={}, members=[], invitations=[], revision=1)
    elif request.url.endswith('/dashboard_revision'):
        state['checks'] += 1
        result = dict(role=state['export_role'], revision=1)
    else:
        raise AssertionError(request.url)
    route.fulfill(status=200, headers=headers, body=json.dumps(result))


def open_groups(role):
    state.update(role=role, export_role=role)
    page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
    page.locator('#cloud-signout').wait_for()
    page.locator('[data-page=groups]').click()


def export(scope='started'):
    checks = state['checks']
    with page.expect_download(timeout=6000) as download:
        page.locator('#group-export').click()
    assert state['checks'] > checks
    assert download.value.suggested_filename.startswith('big-plan-groups-'+scope+'-')
    assert download.value.suggested_filename.endswith('.xlsx')
    book = load_workbook(BytesIO(download.value.path().read_bytes()))
    assert book.sheetnames == ['Parent Accounts', 'Child Accounts']
    for sheet in book:
        assert sheet.auto_filter.ref.startswith('A4:N') and sheet.freeze_panes == 'B5'
        assert '@example.test' not in str(list(sheet.values)) and 'PRIVATE' not in str(list(sheet.values))
    return book.worksheets


def counts(table):
    return table.locator('tfoot .enrolled-count, tfoot .lives-count').evaluate_all(
        "cells=>cells.map(c=>Number(c.textContent.replaceAll(',','')))")


server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1440, 'height': 1000}, reduced_motion='reduce')
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.route('**/config.js*', lambda route: route.fulfill(content_type='application/javascript',
               body='window.BIG_PLAN_CONFIG={supabaseUrl:"'+service+'",publishableKey:"sb_publishable_test"}'))
    page.route(service+'/**', handle)
    page.add_init_script('localStorage.setItem("big-plan-workspace-session",JSON.stringify({accessToken:"test-access",refreshToken:"test-refresh",expiresAt:Date.now()+3600000}))')
    open_groups('viewer')
    assert page.locator('#group-export').count() == 0
    assert 'requires account manager' in page.evaluate('downloadGroupWorkbook().then(()=>"unexpected",e=>e.message)')

    open_groups('account_manager')
    parents, children = export()
    assert list(parents.values)[4][2:] == (3, 2, 2, 3, 1, 3, 2, 3, 3, 6, .5, 1)
    assert list(parents.values)[4][0] == 'Portfolio'
    assert parents['M5'].number_format.startswith('0.0%')
    assert list(children.values)[4] == ('North', 'Portfolio', 'Jordan', 'Renewal', 1, 2, 1, 3, 1, 1, 2, 4, 1, 1)
    assert any(cell.value == '=1+2' and cell.data_type == 's' for cell in children['A'])
    grid = page.locator('[data-group-sort-table]')
    assert counts(grid) == list(list(parents.values)[-1][4:12]) == [2, 3, 1, 3, 3, 5, 4, 8]
    page.locator('#account-view').select_option('child')
    assert counts(grid) == list(list(children.values)[-1][4:12])
    page.locator('[data-group-sort=name]').click()
    _, sorted_children = export()
    assert [r[0] for r in list(sorted_children.values)[4:-1]] == grid.locator('tbody tr td:first-child b').all_text_contents()
    page.locator('#group-search').fill('Portfolio')
    page.locator('[data-filter=manager]').select_option('Jordan')
    parents, children = export()
    assert parents.max_row == children.max_row == 6
    assert children['A5'].value == 'North' and parents['K5'].value == 2
    assert 'Jordan' in children['A2'].value and 'Portfolio' in children['A2'].value

    page.locator('#reset').click()
    page.locator('[data-tab=missing]').click()
    parents, children = export('pending')
    assert parents.max_row == 6 and parents['A5'].value == 'Other'
    assert {r[0] for r in list(children.values)[4:-1]} == {'West', 'Other'}
    assert list(children.values)[-1][4:] == (2, 9, 0, 0, 0, 0, 0, 0, None, None)
    page.locator('#group-search').fill('Portfolio')
    parents, children = export('pending')
    assert parents.max_row == 4 and children['A5'].value == 'West'
    page.locator('#group-search').fill('zzz')
    page.locator('#group-export').click()
    assert 'No groups' in page.locator('#group-export-status').text_content()

    state['current'] = None
    open_groups('admin')
    parents, children = export('baseline')
    assert list(children.values)[-1][4:] == (4, 12, *([None]*8))
    state['export_role'] = 'viewer'
    page.locator('#group-export').click()
    page.wait_for_function('document.querySelector("#group-export-status").textContent.includes("requires account manager")')
    assert not errors, errors
    browser.close()
server.shutdown()
print('PASS Groups XLSX downloads, grid totals, growth, sorting, filters, pending and baseline accounts, role checks and literal strings.')

import os,time
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'],proxy={'server':os.environ['HTTPS_PROXY']});page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(f'https://israelmamann.github.io/dashboard/?check=remember-browser-{time.time_ns()}',wait_until='networkidle',timeout=60000)
 page.locator('#cloud-login-form').wait_for(timeout=15000)
 assert not page.locator('main').is_visible()
 assert page.locator('#cloud-email').is_visible()
 assert page.evaluate('sample.length')==0
 assert page.evaluate('finiteField("$1,234.50")')==1234.5
 assert page.evaluate('finiteField("$ 1,234.50")')==1234.5
 assert page.evaluate('normalize({premium:"$ 800.00",ichra_allotted:"$ 600.00"}).erAllowance')==600
 assert page.evaluate('normalize({premium:"123.50",full_premium:"999",ichra_allotted:"500"}).fullPremium')==123.5
 assert page.evaluate('contributionBasis')=='allowance'
 # Each enrollment column now has separate employee and lives sort controls.
 labels=page.evaluate('''() => {
  const table=document.createElement('div');
  table.innerHTML=parentTable(model());
  return [...table.querySelectorAll('thead [data-sort-label]')].map(button=>button.dataset.sortLabel);
 }''')
 for column in ('2026','2027 renewal','2027 new','Total 2027 enrollments'):
  assert column+' Employees' in labels and column+' Lives' in labels
 assert page.evaluate('typeof queueAssignment==="function" && Cloud.assignmentEdits.size===0')
 assert page.evaluate('cloudConfig()!==null')
 assert page.evaluate('cloudRedirectURL()')=='https://israelmamann.github.io/dashboard/'
 assert page.evaluate('typeof Cloud.readSession')=='function'
 assert 'keep you signed in' in page.locator('#auth-gate').inner_text()
 assert page.evaluate('typeof isNonRenewing')=='function'
 assert page.evaluate('filterUI(model()).includes("Chosen not to renew")')
 assert page.evaluate('managers(model()).includes("Accounts that chose not to renew")')
 from pathlib import Path
 page.goto('https://israelmamann.github.io/dashboard/renewal-setup/?check=nonrenewals-v1',wait_until='networkidle',timeout=60000)
 assert page.locator('#sql').input_value()==(Path(__file__).resolve().parent.parent/'backend/nonrenewal-migration.sql').read_text()
 assert page.locator('#copy').is_visible()
 assert not errors,errors
 print('PASS live HTTPS site renders the real verified-email login, uses the configured Supabase connection, hides private data before sign-in and embeds no real reports. Renewal-decision UI source and exact database migration helper verified. No verification email was sent.')
 b.close()

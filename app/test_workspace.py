from pathlib import Path
from urllib.parse import urlparse,parse_qs
import http.server,threading,functools,json,csv,io
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT.parent/'deployment'/'workspace')))
threading.Thread(target=server.serve_forever,daemon=True).start()
state={'baseline':None,'current':None,'history':[],'assignments':{},'parents':{},'nonRenewals':{},'revision':1,'members':[{'id':'owner','email':'israelmamann@gmail.com','role':'admin'},{'id':'viewer','email':'viewer@thebigplan.com','role':'viewer'}],'invitations':[]}
active={'email':None}
requests=[]
current_snapshots={}
def handle(route):
 request=route.request;url=request.url;headers={'Content-Type':'application/json','Access-Control-Allow-Origin':'*','Access-Control-Allow-Headers':'apikey,authorization,content-type','Access-Control-Allow-Methods':'POST,GET,OPTIONS'}
 if request.method=='OPTIONS':route.fulfill(status=204,headers=headers);return
 args=request.post_data_json if request.method=='POST' else {};requests.append((url,args))
 if '/auth/v1/otp' in url:
  if args['email']=='limited@thebigplan.com':route.fulfill(status=429,headers=headers,body=json.dumps({'msg':'email rate limit exceeded'}));return
  active['email']=args['email'];result={}
 elif '/auth/v1/verify' in url:
  if args['token']!='123456':route.fulfill(status=400,headers=headers,body=json.dumps({'msg':'Invalid code'}));return
  result={'access_token':'test-access','refresh_token':'test-refresh','expires_in':3600}
 elif '/auth/v1/token' in url:result={'access_token':'test-access-refreshed','refresh_token':'test-refresh-new','expires_in':3600}
 elif '/auth/v1/user' in url:
  if request.headers.get('authorization')=='Bearer rejected':route.fulfill(status=401,headers=headers,body=json.dumps({'msg':'Invalid access token'}));return
  result={'email':active['email']}
 elif '/auth/v1/logout' in url:result={}
 else:
  member=next(m for m in state['members'] if m['email']==active['email']);rpc=url.rsplit('/',1)[-1]
  if rpc=='ensure_membership':result=None
  elif rpc=='load_dashboard':result={**state,'member':member,'members':state['members'] if member['role']=='admin' else [],'invitations':state['invitations'] if member['role']=='admin' else []}
  elif rpc=='dashboard_revision':result={'revision':state['revision'],'role':member['role']}
  elif rpc=='save_report':
   if member['role']!='admin':route.fulfill(status=403,headers=headers,body=json.dumps({'message':'Only admins can upload reports'}));return
   state['revision']+=1
   if args['p_kind']=='current':
    current_snapshots[args['p_snapshot_date']]=args['p_rows']
    state['current']=current_snapshots[max(current_snapshots)]
    state['history']=[{'date':date,'n':len(rows),'uploadedAt':'2026-11-04T12:00:00Z','name':'Shared daily snapshot'} for date,rows in sorted(current_snapshots.items())]
   else:state['baseline']=args['p_rows']
   result='report-id'
  elif rpc=='set_nonrenewal':
   if member['role']!='admin':route.fulfill(status=403,headers=headers,body=json.dumps({'message':'Only admins can change renewal decisions'}));return
   state['nonRenewals'][args['p_employer']]=args['p_not_renewing'];state['revision']+=1;result=None
  elif rpc=='save_assignments':
   for row in args['p_assignments']:state['assignments'][row['employer_account']]=row['account_manager'];state['parents'][row['employer_account']]=row['parent_account']
   state['revision']+=1;result=len(args['p_assignments'])
  elif rpc=='invite_member':state['invitations'].append({'email':args['p_email'],'role':args['p_role']});state['revision']+=1;result={'existing_member':False}
  elif rpc=='export_contacts':
   if member['role']=='viewer':route.fulfill(status=403,headers=headers,body=json.dumps({'message':'Export requires account manager or admin access'}));return
   result=[{'Group':'Employer A','Employee name':'Test Person','Email':'employee@example.com','Phone':'202-555-0100'}]
  else:raise AssertionError('Unexpected API '+url)
 route.fulfill(status=200,headers=headers,body=json.dumps(result))
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1100});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.route('**/config.js*',lambda route:route.fulfill(content_type='application/javascript',body='window.BIG_PLAN_CONFIG={supabaseUrl:"https://abcdefghijklmnopqrst.supabase.co",publishableKey:"sb_publishable_test"}'))
 page.route('https://abcdefghijklmnopqrst.supabase.co/**',handle)
 page.goto(f'http://127.0.0.1:{server.server_port}/index.html');page.locator('#cloud-login-form').wait_for();assert not page.locator('main').is_visible()
 assert page.evaluate("""() => {
  const previous = {mode, uploads, assignment, detailFilter};
  try {
   mode = 'uploads';
   detailFilter = '';
   const prior = 'Example Therapy- 2026 only', next = 'Example Therapy-2027';
   const row = (group, email, status = 'ENROLLED') => ({group, email, status, lives:1});
   uploads = {
    base: [row(prior,'oneDelete@example.com'),row('Former Employer','deleteother@example.com'),
           row('Unrelated- 2026 only','unrelated@example.com')],
    current: [row(next,'one@example.com'),row(next,'changed@example.com','PAYMENT_READY'),
              row('Destination','other@example.com'),row('Destination','new@example.com'),
              row('Unrelated-2027','no-match@example.com')],
   };
   assignment = {[prior]:'Prior Manager'};
   const m = model(), detail = detailRows(m,next);
   return m.oldGroups.has(next) && !m.oldGroups.has(prior) && m.started.has(next)
    && !m.oldGroups.has('Unrelated-2027') && mgr(next)==='Prior Manager'
    && renewalSplit(m.now.filter(r=>r.group===next),m).returning.length===2
    && renewalSplit(m.now.filter(r=>r.group==='Destination'),m).added.length===1
    && groupRows(m,true).every(r=>r.g!==next&&r.g!==prior)
    && detail.length===2 && detail.every(r=>r.kind==='Returned');
  } finally {
   ({mode, uploads, assignment, detailFilter}=previous);
   model();
  }
 }""")
 assert page.evaluate("""() => {
  const previous = {mode, uploads, assignment, confirmedRolloverName};
  try {
   mode = 'uploads';
   const prior = 'Confirmed Account- 2026 only', next = 'Confirmed Account — 2027 only';
   confirmedRolloverName = group => group.startsWith('Confirmed Account');
   const row = (group, email, status = 'ENROLLED') => ({group, email, status, lives:1});
   const base = [row(prior,'prior@example.com'),row('Ordinary group','old@example.com')];
   assignment = {[prior]:'Prior Manager'};
   uploads = {base,current:[row(prior,'prior@example.com'),row(next,'changed@example.com','WAIVED_COVERAGE')]};
   let m = model();
   if (m.started.has(next) || !m.oldGroups.has(next) || groupRows(m,true).some(r=>r.g===next)
       || !groupRows(m,false).some(r=>r.g===next) || mgr(next)!=='Prior Manager'
       || !groupEnrollmentLabel(next,m).includes('awaiting enrollment data')) return false;
   uploads = {base,current:[row(next,'changed@example.com')]};
   m = model();
   if (!m.started.has(next) || type(next,m)!=='Renewal' || renewalSplit(m.now,m).added.length!==0) return false;
   uploads = {base,current:[]};
   m = model();
   return groupRows(m,true).map(r=>r.g).join() === 'Ordinary group'
    && groupRows(m,false).some(r=>r.g===prior)
    && enrollmentProgressStats(m).awaitingData.includes(prior);
  } finally {
   ({mode, uploads, assignment, confirmedRolloverName}=previous);
   model();
  }
 }""")
 assert page.evaluate("""() => {
  const previous = {mode, uploads, assignment, accountFingerprint};
  try {
   mode = 'uploads';
   const prior = 'Example Former Account', next = 'Example Current Account';
   const fingerprint = accountFingerprint;
   accountFingerprint = group => group===prior?287664816:group===next?1528570102:fingerprint(group);
   const row = (group, email) => ({group, email, status:'ENROLLED', lives:1});
   uploads = {base:[row(prior,'one@example.com')], current:[row(next,'one@example.com'),row(next,'new@example.com')]};
   assignment = {[prior]:'Prior Manager'};
   const m = model(), active = groupRows(m,false), split = renewalSplit(m.now,m);
   return active.length===1 && active[0].g===next && active[0].old.length===1
    && type(next,m)==='Renewal' && !m.oldGroups.has(prior)
    && groupRows(m,true).length===0 && mgr(next)==='Prior Manager'
    && split.returning.length===1 && split.added.length===1;
  } finally {
   ({mode, uploads, assignment, accountFingerprint}=previous);
   model();
  }
 }""")
 print('PASS renamed account continuation and returned employee classification')
 page.locator('#cloud-email').fill('limited@thebigplan.com');page.locator('#cloud-login-form button').click();page.get_by_text('Email delivery is currently rate-limited',exact=False).wait_for();count=len([u for u,a in requests if '/auth/v1/otp' in u]);page.locator('#cloud-login-form button').click();page.get_by_text('Please wait a minute',exact=False).wait_for();assert len([u for u,a in requests if '/auth/v1/otp' in u])==count
 page.reload();page.locator('#cloud-login-form').wait_for()
 print('PASS provider rate-limit guidance and no immediate repeat email request')
 def login(email):
  page.locator('#cloud-email').fill(email);page.locator('#cloud-login-form button').click();page.locator('#cloud-code').wait_for();page.locator('#cloud-code').fill('123456');page.locator('#cloud-verify-form button').click();page.locator('#cloud-signout').wait_for()
 login('israelmamann@gmail.com');assert all(parse_qs(urlparse(url).query).get('redirect_to')==['https://israelmamann.github.io/dashboard/'] for url,args in requests if '/auth/v1/otp' in url);assert page.evaluate('Cloud.member.role')=='admin';assert page.locator('#role').is_hidden();assert page.locator('#mode').is_hidden()
 premium=page.locator('#header-annual-premium')
 amount=premium.locator('.header-total-number')
 assert amount.inner_text()=='—' and 'Awaiting 2027 report' in premium.inner_text()
 pace=page.locator('#pace-comparison tbody tr')
 assert pace.first.locator('td').nth(2).inner_text()=='Awaiting report'
 page.evaluate("""() => {
  window.beforePremium=uploads;
  const row=(status,premium,group='A')=>normalize({
   company_name:group,employee_email:status+'@example.com',enrollment_status:status,
   premium,full_premium:'9999',ichra_consumed:'500',total_lives_on_plan:'4'
  });
  uploads={base:[{...row('ENROLLED','500'),effective:'01/01/2026'}],current:[
   row('ENROLLED','$ 1,234.56'),row('APPLICATION_READY','25.01','B'),
   row('PAYMENT_READY','0.03'),row('STUCK','0'),row('WAIVED_COVERAGE','9000'),row('TERMINATED','8000')
  ]};
  render();
 }""")
 assert amount.inner_text()=='$15,115.20'
 assert page.locator('#header-enrollment-total .header-total-number').inner_text()=='4'
 assert 'Partial' not in premium.inner_text()
 page.locator('[data-filter=type]').select_option('New')
 assert amount.inner_text()=='$15,115.20' and 'Whole company' in premium.inner_text()
 # Renewal and new applications in all four qualifying statuses count even without consent dates.
 assert pace.first.locator('td').all_inner_texts()==['Employees','Unavailable','4','—','—']
 assert pace.last.locator('td').nth(2).inner_text()=='16'
 page.locator('#reset').click()
 page.evaluate("uploads.current[0].fullPremium=null;render()")
 assert amount.inner_text()=='$300.48' and 'Partial' in premium.inner_text() and '1 of 4' in premium.inner_text()
 page.evaluate("uploads.current=uploads.current.slice(0,1);uploads.base=null;render()")
 assert amount.inner_text()=='—' and 'No premiums reported' in premium.inner_text()
 assert pace.first.locator('td').all_inner_texts()==['Employees','Unavailable','1','—','—']
 page.evaluate("uploads.current[0].fullPremium=0;render()")
 assert amount.inner_text()=='$0.00'
 page.evaluate("uploads.current[0].fullPremium=10288065.76;render()")
 assert amount.inner_text()=='$123,456,789.12'
 for width in (320,390,768,1152,1280,1440,1600):
  page.set_viewport_size({'width':width,'height':1100})
  assert amount.evaluate('el=>el.scrollWidth<=el.clientWidth && el.getBoundingClientRect().right<=innerWidth'),width
 page.set_viewport_size({'width':1440,'height':1100})
 page.evaluate("uploads=window.beforePremium;delete window.beforePremium;render()")
 print('PASS 2027 annual premium uses monthly premium once per qualifying enrollment, handles missing values and stays company-wide')
 page.evaluate("""() => {
  window.beforeRenames={uploads,assignment,parents,accountFingerprint,detailFilter};
  const codes={'Prior A':979580300,'Current A Site':1528570102,'Prior B':4281485955,'Current B':2601886906};
  accountFingerprint=name=>codes[name.trim().replace(/ +/g,' ')]??beforeRenames.accountFingerprint(name);
  const row=(group,email,status='ENROLLED')=>({group,email:email+'@example.com',name:email,status,lives:2});
  uploads={
   base:[row('Prior A','one'),row('Prior B','two'),row('Prior B','three'),row('Pending','four'),
         row('Other branch','five'),row('Started branch','six')],
   current:[row('Current A (Site)','one'),row('Current A Site','seven'),row('Current B-East','two'),
            row('Current B-West','new'),row('Current B-South','three','WAIVED_COVERAGE'),
            row('Current Bystander-West','other'),row('Started branch','six')]
  };
  assignment={'Prior B':'Manager'};
  parents={'Current A Site':'Prior A','Started branch':'Mixed','Other branch':'Mixed'};
  page='groups';render();
 }""")
 grid=page.locator('#app table[data-group-sort-table="parent"]')
 assert grid.locator('tbody tr.click').count()==4
 assert grid.locator('tr[data-group="Current A (Site)"] .enrolled-count').all_inner_texts()==['1','1','1','2']
 pooled=grid.locator('tr[data-group="Current B"]')
 assert pooled.locator('.enrolled-count').all_inner_texts()==['2','1','1','2']
 assert '3 locations' in pooled.inner_text() and '2 with enrollment' in pooled.inner_text()
 assert 'Manager' in pooled.inner_text()
 assert page.evaluate("""() => {
  const m=model(),s=enrollmentProgressStats(m);
  return s.started.includes('Current B')&&s.started.includes('Current A (Site)')
   &&!s.notStarted.some(g=>g.startsWith('Prior'))&&s.newGroups===1
   &&settingsEmployer('Current B')==='Prior B'&&m.now.length===6;
 }""")
 page.locator('#group-search').fill('Prior B')
 assert grid.locator('tbody tr.click').count()==1
 pooled.click()
 assert page.locator('[data-location="Current B-South"]').locator('xpath=../..').locator('.enrolled-count').last.inner_text()=='0'
 page.locator('[data-location="Current B-East"]').click()
 employees=page.locator('#modal table[data-group-sort-table=employees] tbody')
 assert employees.locator('tr').count()==1 and 'Returned' in employees.inner_text()
 with page.expect_download():
  page.locator('#export').click()
 assert [v for url,v in requests if url.endswith('/export_contacts')][-1]['p_selections']==[{'group':'Current B-East','email':'two@example.com'}]
 page.locator('[data-location="Current B-West"]').click()
 assert 'New enrollee' in employees.inner_text()
 page.locator('#close').click()
 page.locator('#group-search').fill('')
 page.locator('[data-tab=missing]').click()
 assert grid.locator('tbody tr.click').count()==1 and 'Pending' in grid.locator('tbody').inner_text()
 page.locator('#account-view').select_option('child')
 assert set(page.locator('#app tbody [data-group]').evaluate_all('(rows)=>rows.map(r=>r.dataset.group)'))=={'Pending','Other branch'}
 page.evaluate("""() => {
  ({uploads,assignment,parents,accountFingerprint,detailFilter}=beforeRenames);
  delete window.beforeRenames;
  groupTab='active';accountView='parent';page='overview';render();
 }""")
 print('PASS pooled baseline, concurrent renames, exclusive parent tabs, location breakdown and source-specific contact export')
 page.evaluate("""() => {
  window.wavePreviousUploads = uploads;
  uploads = {
   base: [
    {group:'Employer A',email:'employee@example.com',name:'Test Person',phone:'202-555-0100',status:'ENROLLED',lives:2},
    {group:'Employer A',email:'returned@example.com',name:'Already Returned',status:'ENROLLED',lives:1},
    {group:'Employer A',email:'waived@example.com',name:'Opted Out',phone:'202-555-0200',status:'ENROLLED',lives:1},
   ],
   current: [
    {group:'Employer A',email:'returned@example.com',name:'Already Returned',status:'ENROLLED',lives:1,consent:'2026-11-02'},
    {group:'Employer A',email:'new@example.com',name:'New Employee',status:'PAYMENT_READY',lives:3,consent:'2026-11-02'},
    {group:'Employer A',email:'returned@example.com',status:'WAIVED_COVERAGE'},
    {group:'Employer A',email:'waived@example.com',name:'Opted Out',status:'WAIVED_COVERAGE'},
   ],
  };
  render();
 }""")
 page.locator('[data-page=groups]').click()
 for scope in ('parent','child'):
  page.locator('#account-view').select_option(scope)
  grid=page.locator(f'table[data-group-sort-table="{scope}"]')
  button=grid.locator('[data-group-sort=currentEmployees]')
  index=button.evaluate('(button)=>button.closest("th").cellIndex')
  cells=grid.locator('tbody tr').first.locator('td')
  assert cells.nth(index-2).locator('.enrolled-count').inner_text()=='1'
  assert cells.nth(index-1).locator('.enrolled-count').inner_text()=='1'
  assert cells.nth(index).locator('.enrolled-count').inner_text()=='2'
  assert cells.nth(index).locator('.lives-count').inner_text()=='4'
  assert grid.locator('tfoot .enrolled-count').last.inner_text()=='2'
  button.click()
  assert button.locator('xpath=..').get_attribute('aria-sort')=='descending'
 page.locator('#account-view').select_option('parent')
 page.locator('[data-page=overview]').click()
 print('PASS total 2027 enrollment combines qualifying new and returning rows in both group grids')
 # Three employees with four lives become two employees with four lives.
 page.evaluate("assignment['Employer A']='Example manager'")
 page.locator('[data-page=managers]').click()
 basis=page.locator('#growth-basis')
 assert basis.input_value()=='employees'
 assert 'lives' not in ' '.join(page.locator('#app table').all_inner_texts()).lower()
 assert page.locator('#growth-ranking').evaluate('table=>table.scrollWidth<=table.parentElement.clientWidth')
 ranking=page.locator('#growth-ranking tbody tr').first.locator('td')
 assert ranking.all_inner_texts()[3:]==['3','2','-1','-33.33%','-33.3%','-1.0']
 employer=page.locator('#renewal-employer-lives')
 assert employer.locator('tfoot td').all_inner_texts()==['3 employees','2 employees','1 employee','-1']
 assert employer.locator('tbody td').all_inner_texts()[3:]==employer.locator('tfoot td').all_inner_texts()
 basis.select_option('lives')
 assert ranking.all_inner_texts()[3:]==['4','4','0','0.00%','0.0%','-1','0.0']
 assert employer.locator('tfoot .lives-count').all_inner_texts()==['4','4','3']
 basis.select_option('employees')
 assert ranking.last.inner_text()=='-1.0'
 page.evaluate("delete assignment['Employer A']")
 page.locator('[data-page=overview]').click()
 print('PASS manager grids default to covered employees and reconcile totals, growth and average with the selected measurement')
 for test_role in ('admin','account_manager','viewer'):
  state['members'][0]['role']=test_role
  page.evaluate("""testRole=>{Cloud.member.role=testRole;render()}""",test_role)
  page.locator('[data-wave-followup="1"][data-wave-list="outstanding"]').click()
  dialog=page.locator('.dialog')
  assert '202-555-0100' in dialog.inner_text() and 'employee@example.com' in dialog.inner_text()
  assert 'Already Returned' not in dialog.inner_text() and 'Opted Out' not in dialog.inner_text()
  if test_role=='viewer':
   assert dialog.locator('#export').is_disabled()
  else:
   with page.expect_download() as wave_download:dialog.locator('#export').click()
   download=wave_download.value
   assert download.suggested_filename=='renewal-wave-1-outstanding.csv'
   assert list(csv.DictReader(io.StringIO(Path(download.path()).read_text())))==[{'Group':'Employer A','Employee name':'Test Person','Email':'employee@example.com','Phone':'202-555-0100'}]
   assert [args for url,args in requests if url.endswith('/export_contacts')][-1]=={'p_selections':[{'group':'Employer A','email':'employee@example.com'}]}
  dialog.locator('#close').click()
  for list_key, name in [('waived','Opted Out'),('returned','Already Returned')]:
   page.locator(f'[data-wave-followup="1"][data-wave-list="{list_key}"]').click()
   assert dialog.locator('tbody tr').count()==1 and name in dialog.locator('tbody').inner_text()
   if test_role=='viewer':
    assert dialog.locator('#export').is_disabled()
   else:
    with page.expect_download() as export:dialog.locator('#export').click()
    assert export.value.suggested_filename==f'renewal-wave-1-{list_key}.csv'
   dialog.locator('#close').click()
 state['members'][0]['role']='admin'
 page.evaluate("Cloud.member.role='admin'; uploads=window.wavePreviousUploads; delete window.wavePreviousUploads; render()")
 print('PASS wave follow-up lists contact details and authorizes admin and account manager exports only')
 page.locator('[data-page=admin]').click();page.locator('#real-invite').wait_for()
 report='company_name,employee_email,first_name,last_name,enrollment_status,total_lives_on_plan,address_permanent_state,ssn,address_permanent_street,dependent_1_ssn,ichra_allotted,premium\nEmployer A,employee@example.com,Test,Person,ENROLLED,2,NY,SECRET-SSN,SECRET-STREET,SECRET-DEPENDENT,$ 600.00,$ 800.00\n'
 page.locator('#snapshot-date').fill('2026-11-19')
 for kind in ['base','current']:
  page.locator(f'[data-upload={kind}]').set_input_files({'name':kind+'.csv','mimeType':'text/csv','buffer':report.encode()});page.get_by_text('Saved to the shared workspace.',exact=True).wait_for()
  page.wait_for_function(f'uploads.{kind} !== null')
 assert page.locator('#stored-field-audit').is_visible()
 assert page.evaluate('Cloud.fieldAudit.baseline.rows')==1
 assert page.evaluate('Cloud.fieldAudit.baseline.unexpectedFields.length')==0
 assert page.evaluate('storedFieldAudit([{group:"A",ssn:"PRIVATE-SENTINEL"}]).unexpectedFields')==['ssn']
 assert 'PRIVATE-SENTINEL' not in page.locator('#stored-field-audit').inner_text()
 assert 'SECRET-' not in json.dumps(state)
 assert [args['p_kind'] for url,args in requests if url.endswith('/save_report')]==['baseline','current']
 page.locator('#snapshot-date').fill('2026-11-18')
 assert 'History only' in page.locator('#snapshot-date-hint').inner_text()
 older=report.replace('employee@example.com','older@example.com')
 page.locator('[data-upload=current]').set_input_files({'name':'older.csv','mimeType':'text/csv','buffer':older.encode()})
 page.get_by_text('Saved the 2026-11-18 snapshot to history. The dashboard still shows 2026-11-19, the newest snapshot date.',exact=True).wait_for()
 assert page.evaluate('uploads.current[0].email')=='employee@example.com'
 assert '2026-11-19' in page.locator('#upload-status').inner_text()
 page.locator('#snapshot-date').fill('2026-11-19')
 assert 'will replace the 2026-11-19 snapshot' in page.locator('#snapshot-date-hint').inner_text()
 assert all(len(r)==16 for r in state['baseline'])
 assert state['baseline'][0]['erAllowance']==600
 assert state['current'][0]['fullPremium']==800
 page.locator('[data-page=overview]').click()
 assert amount.inner_text()=='$9,600.00'
 page.locator('[data-page=admin]').click()
 assert page.evaluate('Cloud.fieldAudit.baseline.numericCoverage.erAllowance.numeric')==1
 # Hold the first save while editing the same row and moving to the next employer.
 state['baseline'].extend({**state['baseline'][0],'group':f'Employer {i:03}','email':f'row{i}@example.com'} for i in range(100))
 state['baseline'].append({**state['baseline'][0],'group':'Employer B','email':'other@example.com'})
 page.evaluate('Cloud.load()')
 page.locator('#employer-settings > summary').click()
 page.locator('#assignment-search').fill('Employer')
 manager=page.locator('[data-assign="Employer A"]')
 parent=page.locator('[data-parent-assign="Employer A"]')
 other=page.locator('[data-assign="Employer B"]')
 page.evaluate("""() => {
  window.originalRpc=Cloud.rpc;
  window.edits=[];
  const held=new Promise(resolve=>window.finishSave=resolve);
  Cloud.rpc=async(name,args)=>{
   if(name==='save_assignments'){
    const entry=args.p_assignments[0];
    edits.push(entry);
    if(edits.length===1)await held;
    if(entry.account_manager==='Retry manager'&&!window.retryAttempted){window.retryAttempted=true;throw Error('Save timed out')}
    if(entry.parent_account==='Invalid')throw Error('Use one parent level only');
   }
   return originalRpc(name,args);
  };
  window.originalGrid=document.querySelector('#assignments table');
 }""")
 loads=sum(url.endswith('/load_dashboard') for url,_ in requests)
 manager.evaluate('el=>el.scrollIntoView({block:"center"})')
 scroll=page.evaluate('scrollY')
 assert scroll>1000
 manager.fill('First manager')
 parent.click()
 page.wait_for_function('edits.length===1')
 assert parent.evaluate('el=>document.activeElement===el && !el.disabled'), 'Saving the manager interrupted the next click'
 parent.fill('Parent one')
 other.click()
 assert other.evaluate('el=>document.activeElement===el && !el.disabled')
 other.fill('Second manager')
 other.press('Tab')
 assert page.evaluate('document.activeElement.dataset.parentAssign')=='Employer B'
 page.keyboard.type('Still editing')
 page.evaluate('finishSave()')
 page.wait_for_function('assignment["Employer B"]==="Second manager"')
 page.evaluate('Cloud.poll()')
 assert page.evaluate('document.activeElement.value')=='Still editing'
 assert abs(page.evaluate('scrollY')-scroll)<3
 assert page.evaluate('originalGrid===document.querySelector("#assignments table")')
 assert page.locator('#assignment-search').input_value()=='Employer'
 assert state['assignments']['Employer A']=='First manager' and state['parents']['Employer A']=='Parent one'
 assert state['assignments']['Employer B']=='Second manager'
 assert sum(url.endswith('/load_dashboard') for url,_ in requests)==loads
 # A rejected row must leave the next field usable and the last saved value intact.
 parent.fill('Invalid')
 other.click()
 page.get_by_text('Use one parent level only',exact=False).first.wait_for()
 assert other.evaluate('el=>document.activeElement===el && !el.disabled')
 assert page.evaluate('parents["Employer A"]')=='Parent one'
 parent.fill('Parent two')
 parent.press('Tab')
 page.wait_for_function('parents["Employer A"]==="Parent two"')
 assert state['parents']['Employer A']=='Parent two' and state['parents']['Employer B']=='Still editing'
 assert 'Use one parent level only' not in page.locator('#employer-settings').inner_text()
 other.fill('Retry manager')
 other.press('Tab')
 page.get_by_text('Save timed out',exact=False).first.wait_for()
 assert state['assignments']['Employer B']=='Second manager'
 page.locator('#assignment-search').fill('Employer A')
 assert other.is_hidden()
 page.locator('#assignment-search').fill('Employer B')
 assert other.input_value()=='Retry manager'
 page.get_by_role('button',name='Retry failed saves').click()
 page.wait_for_function('assignment["Employer B"]==="Retry manager"')
 assert state['assignments']['Employer B']=='Retry manager'
 page.evaluate('Cloud.rpc=originalRpc; delete window.originalRpc; delete window.originalGrid')
 del state['baseline'][1:]
 page.evaluate('Cloud.load()')
 assert manager.input_value()=='First manager' and parent.input_value()=='Parent two'
 print('PASS rapid inline saves keep the next field focused, preserve typing and recover from a rejected parent')
 page.locator('[data-assign="Employer A"]').fill('Jordan');page.locator('[data-assign="Employer A"]').press('Tab');page.wait_for_function('assignment["Employer A"] === "Jordan"')
 page.locator('[data-parent-assign="Employer A"]').fill('Recover Care');page.locator('[data-parent-assign="Employer A"]').press('Tab');page.wait_for_function('parents["Employer A"] === "Recover Care"')
 page.locator('[data-nonrenew="Employer A"]').check();page.wait_for_function('nonRenewals["Employer A"] === true && !Cloud.busy')
 page.locator('[data-assign="Employer A"]').fill('Jordan');page.locator('[data-assign="Employer A"]').press('Tab');page.wait_for_function('!Cloud.busy')
 assert state['nonRenewals']['Employer A'] is True
 page.reload();page.locator('#cloud-signout').wait_for();page.locator('[data-page=admin]').click();assert page.locator('[data-nonrenew="Employer A"]').is_checked()
 page.locator('#real-invite-email').fill('newadmin@example.com');page.locator('#real-invite button').click();page.get_by_text('newadmin@example.com · Admin',exact=False).wait_for()
 original_history=state['history']
 state['history']=[
  {'date':'2026-11-18','n':2696,'name':'Shared daily snapshot'},
  {'date':'2026-11-19','n':8919,'name':'Shared daily snapshot'},
  {'date':'2026-12-08','n':8919,'name':'Shared daily snapshot'},
 ]
 page.evaluate('Cloud.load()')
 assert '2026-11-19 · Shared daily snapshot' not in page.locator('#app').inner_text()
 assert page.evaluate('snapshotSeries(model()).map(({date,n})=>[date,n])')==[['2026-11-18',2696],['2026-12-08',8919]]
 state['history'][1]['n']=3536
 page.evaluate('Cloud.load()')
 assert page.evaluate('snapshotSeries(model()).some(h=>h.date==="2026-11-19" && h.n===3536)')
 state['history']=original_history
 page.evaluate('Cloud.load()')
 print('PASS only the erroneous November 19 snapshot is omitted from history and charts')
 print('PASS explicit published-site email redirect, real auth API contract, hidden private UI before verification, server-loaded role, shared report saves, minimized payloads, assignments and invitations')
 page.locator('#cloud-signout').click();page.locator('#cloud-login-form').wait_for();assert page.evaluate('uploads.base === null && !Cloud.member');assert 'employee@example.com' not in page.locator('#app').inner_text();assert page.evaluate('sessionStorage.getItem("big-plan-workspace-session")===null && localStorage.getItem("big-plan-workspace-session")===null')
 login('viewer@thebigplan.com');assert page.evaluate('role')=='Viewer';assert page.evaluate('uploads.current.length')==1;assert page.evaluate('parents["Employer A"]')=='Recover Care';assert page.evaluate('nonRenewals["Employer A"]') is True
 page.locator('[data-page=groups]').click();page.locator('[data-parent="Recover Care"]').click();page.locator('.dialog [data-group="Employer A"]').click();assert page.locator('#export').is_disabled();page.locator('#close').click()
 result=page.evaluate('Cloud.rpc("export_contacts",{p_selections:[]}).then(()=>"BAD").catch(e=>e.message)');assert 'Export requires' in result
 page.locator('[data-page=admin]').click();assert page.locator('[data-upload]').count()==0
 page.reload();page.locator('#cloud-signout').wait_for();assert page.evaluate('role')=='Viewer';assert page.evaluate('uploads.current.length')==1
 print('PASS logout clears employee data/tokens, viewer sees shared persisted report on a separate login, server export denial, restricted admin UI and session restoration')
 page.locator('#cloud-signout').click()
 page.goto(f'http://127.0.0.1:{server.server_port}/index.html#access_token=verified-link-token&refresh_token=link-refresh&expires_in=3600');page.locator('#cloud-signout').wait_for();assert '#' not in page.url;assert page.evaluate('Cloud.member.role')=='viewer'
 page.goto(f'http://127.0.0.1:{server.server_port}/index.html#access_token=rejected&refresh_token=bad&expires_in=3600');page.locator('#cloud-login-form').wait_for();assert not page.locator('main').is_visible();assert '#' not in page.url;assert page.evaluate('sessionStorage.getItem("big-plan-workspace-session")===null && localStorage.getItem("big-plan-workspace-session")===null')
 print('PASS secure-link callback is verified against the auth service, tokens removed from URL, and invalid callbacks are cleared/denied')
 active['email']='israelmamann@gmail.com';state.pop('nonRenewals');page.goto(f'http://127.0.0.1:{server.server_port}/index.html#access_token=verified-link-token&refresh_token=link-refresh&expires_in=3600');page.locator('#cloud-signout').wait_for();page.locator('[data-page=admin]').click()
 page.locator('#employer-settings > summary').click()
 assert page.locator('[data-nonrenew="Employer A"]').is_disabled();assert page.locator('a[href="./renewal-setup/"]').is_visible()
 page.locator('#assignment-search').fill('Employer');assert page.locator('[data-nonrenew="Employer A"]').is_disabled()
 print('PASS shared renewal decisions survive reload, assignment updates and viewer login; missing database migration disables saves with setup guidance')
 page.set_viewport_size({'width':390,'height':844});assert not page.evaluate('document.documentElement.scrollWidth>innerWidth')
 assert not errors,errors;print('PASS responsive sign-in and no browser errors (mock service; live email and Supabase project still require verification)');b.close()

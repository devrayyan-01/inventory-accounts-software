"""Read-only browser sweep of every retained native navigation entry.

Operator coverage proves availability, never staff authorization or workflow completion.
Uses the existing synthetic site; creates no containers or business records.
"""
import json
import runpy
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
BASE = 'http://acceptance.localhost:8090'
OUT = ROOT / 'docs/evidence/production-readiness/operator-catalogue.json'


def run():
    sections = runpy.run_path(str(ROOT / 'apps/distribution_suite/distribution_suite/navigation.py'))['SECTIONS']
    rows, errors = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge', headless=True)
        page = browser.new_page(viewport={'width':1440,'height':900})
        page.on('pageerror', lambda err: errors.append({'message': str(err)[:400], 'stack': (getattr(err,'stack','') or '')[:800], 'url':page.url}))
        try:
            page.goto(BASE+'/login',wait_until='domcontentloaded')
            page.locator('#login_email').fill('Administrator')
            page.locator('#login_password').fill((ROOT/'.local/dev/acceptance.localhost.admin_password').read_text().strip())
            page.locator('section.for-login').get_by_role('button',name='Continue',exact=True).click()
            page.wait_for_url('**/desk**',timeout=90000)
            page.wait_for_function('window.frappe?.boot?.setup_complete')
            for _,area,_,_,entries in sections:
                for kind,name,label in entries:
                    case={'id':'CAT-'+kind+'-'+name,'area':area,'role':'Operator / Administrator','action':f'Open {label} ({name})','expected':'Native view loads; this does not verify completion of its business workflow','status':'blocked'}
                    start=len(errors)
                    try:
                        if kind=='DocType':
                            meta=page.evaluate('''async name => {await frappe.model.with_doctype(name);const m=frappe.get_meta(name);return {issingle:m.issingle,is_tree:m.is_tree}}''',name)
                            route=['Form',name,name] if meta.get('issingle') else ['Tree',name] if meta.get('is_tree') else ['List',name]
                        elif kind=='Report':route=['query-report',name]
                        elif kind=='Dashboard':route=['dashboard-view',name]
                        else:route=[name]
                        page.evaluate('r=>frappe.set_route(...r)',route)
                        if kind=='Report':
                            page.wait_for_function('n=>frappe.query_report?.report_name===n && frappe.query_report?.distribution_filter_report===n',arg=name,timeout=25000)
                            result=page.evaluate('''async name => {
                                const filters=frappe.query_report.get_filter_values(false);
                                const r=await fetch('/api/method/frappe.desk.query_report.run?report_name='+encodeURIComponent(name)+'&filters='+encodeURIComponent(JSON.stringify(filters)));
                                const data=await r.json();return {http:r.status,filters,rows:data.message?.result?.length,error:data.exc_type,server_messages:data._server_messages};
                            }''',name)
                            case.update(status='pass' if result['http']==200 else 'fail',observed=f"Native filter values executed report: HTTP {result['http']}; rows {result.get('rows')}",evidence=result)
                        else:
                            page.wait_for_function('r=>r.every((v,i)=>frappe.get_route()[i]===v)',arg=route,timeout=15000)
                            page.wait_for_timeout(700)
                            state=page.evaluate('''() => ({route:frappe.get_route(),title:document.querySelector('.page-container:not([style*="display: none"]) .title-text')?.textContent,body:document.body.innerText.slice(-1000),single:window.cur_frm?.doctype})''')
                            denied=any(s in state['body'].lower() for s in ['not permitted','insufficient permission','not found'])
                            case.update(status='fail' if denied else 'pass',observed='Native route displayed' if not denied else 'Native route displayed an error',evidence={'route':state['route'],'title':state['title'],'url':page.url})
                        if len(errors)>start:
                            case['status']='fail'
                            case['observed']+='; browser raised an error'
                            case['errors']=errors[start:]
                    except Exception as exc:
                        case.update(status='blocked',observed=f'Probe could not complete: {type(exc).__name__}',evidence={'error':str(exc)[:500],'url':page.url})
                    rows.append(case)
                    OUT.parent.mkdir(parents=True,exist_ok=True)
                    OUT.write_text(json.dumps({'rows':rows,'pageerrors':errors},indent=2),encoding='utf-8')
                    print(json.dumps({'id':case['id'],'status':case['status'],'observed':case.get('observed'),'error':case.get('evidence',{}).get('error')}),flush=True)
        finally:
            browser.close()
            OUT.parent.mkdir(parents=True,exist_ok=True)
            OUT.write_text(json.dumps({'site':'acceptance.localhost','mode':'operator read-only navigation and native-filter report execution','rows':rows,'pageerrors':errors,'limits':['Does not assert staff authorization, accounting correctness, or successful business writes.']},indent=2),encoding='utf-8')
    print(json.dumps({'rows':len(rows),'counts':{s:sum(r['status']==s for r in rows) for s in ['pass','fail','blocked']},'pageerrors':len(errors)}))


if __name__=='__main__':run()

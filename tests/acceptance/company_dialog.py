"""Company chooser remains compact while using the native Link field and dialog."""
import argparse,json
from pathlib import Path
from playwright.sync_api import sync_playwright

p=argparse.ArgumentParser();p.add_argument('--target',choices=['test','demo','dev'],default='test');args=p.parse_args()
root=Path(__file__).resolve().parents[2]
site,port,env={'test':('restore.localhost',8091,'test'),'demo':('demo.localhost',8090,'dev'),'dev':('company-a.localhost',8090,'dev')}[args.target]
checks={}
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1440,'height':900})
    errors=[];page.on('pageerror',lambda e:errors.append(type(e).__name__))
    try:
        page.goto(f'http://{site}:{port}/login')
        page.locator('#login_email').fill('Administrator')
        page.locator('#login_password').fill((root/'.local'/env/f'{site}.admin_password').read_text().strip())
        page.locator('section.for-login').get_by_role('button',name='Continue',exact=True).click()
        page.wait_for_url('**/desk**',timeout=120000)
        page.wait_for_function("document.body.classList.contains('distribution-simple')")
        page.evaluate('frappe.after_ajax()')
        page.goto(f'http://{site}:{port}/desk/distribution-dashboard/dashboard-view/Accounts')
        page.wait_for_function("""() => ['Profit and Loss', 'Incoming Bills (Purchase Invoice)',
            'Outgoing Bills (Sales Invoice)', 'Accounts Payable Ageing'].every(name =>
                frappe.dashboard?.chart_group?.widgets_list?.some(w => w.chart_name === name && w.dashboard_chart))""")
        page.evaluate('frappe.after_ajax()')
        page.locator('.page-container:visible .chart-container svg').first.wait_for(state='visible')
        charts=page.evaluate("frappe.dashboard.chart_group.widgets_list.filter(w=>w.dashboard_chart).map(w=>({name:w.chart_name,colors:w.dashboard_chart.colors}))")
        colours={chart['name']:chart['colors'] for chart in charts}
        checks['profit_loss_distinct']=len(set(colours['Profit and Loss']))>=3
        checks['sales_purchase_distinct']=colours['Incoming Bills (Purchase Invoice)'][0]!=colours['Outgoing Bills (Sales Invoice)'][0]
        checks['ageing_distinct']=len(set(colours['Accounts Payable Ageing']))>=6
        page.screenshot(path=str(root/'.local/browser'/f'{args.target}-colourful-charts.png'),full_page=True)
        for mode in ['company','admin']:
            page.locator('.distribution-tools-handle').hover()
            page.locator('.distribution-'+mode).click()
            dialog=page.locator('.modal:visible')
            dialog.locator('.distribution-company-links a').first.wait_for(state='visible')
            metrics=dialog.evaluate("""e=>{
                const r=s=>e.querySelector(s).getBoundingClientRect();
                const intro=r('.modal-body p'),link=r('.distribution-company-links'),input=r('input[data-fieldname="company"]');
                return {gap:link.y-intro.bottom,alignment:Math.abs(input.x-intro.x),width:r('.modal-dialog').width};
            }""")
            checks[mode+'_compact']=0<=metrics['gap']<=24 and metrics['alignment']<2 and metrics['width']<=480
            page.screenshot(path=str(root/'.local/browser'/f'{args.target}-{mode}-dialog.png'))
            field=dialog.locator('input[data-fieldname="company"]')
            field.fill(dialog.locator('.distribution-company-links a').first.inner_text()[:-2])
            field.press('ArrowDown')
            dialog.locator('.awesomplete ul:visible').wait_for()
            checks[mode+'_native_suggestions']=True
            field.press('Escape')
            dialog.locator('.btn-modal-close').click()
            dialog.wait_for(state='hidden')
        page.set_viewport_size({'width':390,'height':844})
        page.locator('.distribution-tools-handle').hover();page.locator('.distribution-company').click()
        box=page.locator('.modal:visible .modal-dialog').bounding_box()
        checks['mobile_fits']=box['x']>=0 and box['x']+box['width']<=390
        checks['no_browser_errors']=not errors
        print(json.dumps({'target':args.target,'checks':checks,'passed':all(checks.values())}))
        assert all(checks.values()),checks
    finally: browser.close()

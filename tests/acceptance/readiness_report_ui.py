"""Offline report UI verification, independent of ERP business data."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
REPORT=ROOT/'docs/evidence/production-readiness/report.html'
OUT=ROOT/'.local/readiness-report-ui'

def run():
    OUT.mkdir(parents=True,exist_ok=True)
    rows=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True)
        try:
            for width in (1440,768,390):
                page=browser.new_page(viewport={'width':width,'height':1000})
                errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto(REPORT.as_uri())
                initial=page.locator('#rows tr').count()
                assert initial>100
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
                page.locator('#status').select_option('fail')
                fail_count=page.locator('#rows tr').count()
                assert fail_count>0 and fail_count<initial
                assert page.locator('#rows .badge').all_text_contents()==['fail']*fail_count
                page.locator('#search').fill('no-such-test-xyz-unique')
                assert page.locator('#rows').inner_text()=='No checks match these filters.'
                page.locator('#search').fill('')
                page.locator('#status').select_option('')
                page.locator('#category').select_option('Security & permissions')
                assert page.locator('#rows tr').count()>0
                page.locator('#category').select_option('')
                page.locator('#role').select_option(label='Warehouse')
                assert page.locator('#rows tr').count()>0
                page.locator('#role').select_option('')
                page.locator('#rows details').first.locator('summary').click()
                assert page.locator('#rows details').first.get_attribute('open') is not None
                page.locator('#rows details').first.locator('summary').click()
                page.evaluate('scrollTo(0,0)')
                page.screenshot(path=str(OUT/f'report-{width}.png'))
                assert not errors,errors
                rows.append({'width':width,'status':'pass','rows':initial,'fail_filter_rows':fail_count,'pageerrors':len(errors),'horizontal_page_overflow':False})
                page.close()
        finally:browser.close()
    print(json.dumps(rows))
    (ROOT/'docs/evidence/production-readiness/report-ui.json').write_text(json.dumps(rows,indent=2))

if __name__=='__main__':run()

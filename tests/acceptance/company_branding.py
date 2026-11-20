"""Native logo upload/save/clear and shared section/tab styling on acceptance only."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[2]
checks={}
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    context=browser.new_context(viewport={'width':1440,'height':950})
    page=context.new_page()
    page.goto('http://acceptance.localhost:8090/login')
    page.locator('#login_email').fill('Administrator')
    page.locator('#login_password').fill((root/'.local/dev/acceptance.localhost.admin_password').read_text().strip())
    page.locator('section.for-login').get_by_role('button',name='Continue',exact=True).click()
    page.wait_for_url('**/desk**',timeout=120000)
    page.goto('http://acceptance.localhost:8090/desk/system-administration/company/Phase%201%20Evaluation%20A')
    page.wait_for_function("window.cur_frm?.doctype==='Company' && frappe.distribution_live?.ready")
    page.evaluate('Promise.race([frappe.after_ajax(),new Promise((_,reject)=>setTimeout(()=>reject(Error("Ajax did not settle")),20000))])')
    original=page.evaluate("cur_frm.doc.company_logo || ''")
    company=page.evaluate('cur_frm.doc.name')
    assert company=='Phase 1 Evaluation A'
    field=page.locator('.form-layout .frappe-control[data-fieldname="company_logo"]')
    checks['logo_field_visible']=field.is_visible()
    checks['native_attach_image']=page.evaluate("cur_frm.fields_dict.company_logo.df.fieldtype==='Attach Image'")
    checks['simple_settings_label']=page.evaluate("frappe.boot.module_sidebars['System Administration'].items.find(i=>i.link_to==='Company').label==='Company settings'")
    reader=context.new_page()
    reader.goto('http://acceptance.localhost:8090/desk/distribution-dashboard/dashboard-view/Accounts')
    reader.wait_for_function('frappe.distribution_live?.ready')
    upload=None
    try:
        print('stage: upload',flush=True)
        upload=page.evaluate('''async company=>{
            const bytes=Uint8Array.from(atob('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a9ZkAAAAASUVORK5CYII='),c=>c.charCodeAt(0));
            const data=new FormData();
            data.append('file',new Blob([bytes],{type:'image/png'}),'company-logo-acceptance.png');
            data.append('doctype','Company');data.append('docname',company);data.append('is_private','0');
            const response=await fetch('/api/method/upload_file',{method:'POST',headers:{'X-Frappe-CSRF-Token':frappe.csrf_token},body:data});
            if(!response.ok) throw Error('Native upload failed');
            return (await response.json()).message;
        }''',company)
        def save_logo(url):
            print('stage: saving logo',flush=True)
            page.evaluate('Promise.race([frappe.after_ajax(),new Promise((_,reject)=>setTimeout(()=>reject(Error("Ajax did not settle")),20000))])')
            page.evaluate('cur_frm.reload_doc()')
            page.evaluate('Promise.race([frappe.after_ajax(),new Promise((_,reject)=>setTimeout(()=>reject(Error("Ajax did not settle")),20000))])')
            page.evaluate("async url=>{if ((cur_frm.doc.company_logo || '') === url) return; await cur_frm.set_value('company_logo',url);await cur_frm.save();}",url)
            page.evaluate('Promise.race([frappe.after_ajax(),new Promise((_,reject)=>setTimeout(()=>reject(Error("Ajax did not settle")),20000))])')
        save_logo(upload['file_url'])
        print('stage: reader update',flush=True)
        reader.wait_for_function("url=>{const img=document.querySelector('#desk-dock .header-logo img');return img && new URL(img.src).pathname===url && img.complete && img.naturalWidth>0}",arg=upload['file_url'])
        checks['saved_logo_updates_other_open_tab']=True
        checks['uploaded_logo_keeps_colours']=reader.locator('#desk-dock .header-logo img').evaluate("e=>getComputedStyle(e).filter==='none'")
        save_logo('')
        reader.wait_for_function("!document.querySelector('#desk-dock .header-logo img') && !document.querySelector('.distribution-company-mark img')")
        checks['clear_leaves_empty_no_fallback']=True
        save_logo(original)
        page.evaluate('cur_frm.reload_doc()')
        page.evaluate('Promise.race([frappe.after_ajax(),new Promise((_,reject)=>setTimeout(()=>reject(Error("Ajax did not settle")),20000))])')
        assert not page.locator('.modal:visible').count(),page.locator('.modal:visible').all_inner_texts()
        head=page.locator('.form-section .section-head').filter(has_text='Address & Contact').first
        checks['rounded_themed_section']=head.evaluate("e=>{const s=getComputedStyle(e);return s.borderRadius==='12px' && s.borderInlineStartWidth==='3px' && s.backgroundColor!=='rgba(0, 0, 0, 0)'}")
        head.click(); page.evaluate('Promise.race([frappe.after_ajax(),new Promise((_,reject)=>setTimeout(()=>reject(Error("Ajax did not settle")),20000))])')
        checks['section_expands']=not head.evaluate("e=>e.classList.contains('collapsed')")
        head.click()
        tabs=page.locator('.form-tabs-list:visible .nav-link')
        tabs.filter(has_text='Accounts').first.click()
        checks['one_active_tab']=page.locator('.form-tabs-list:visible .nav-link.active').count()==1
        checks['flat_active_without_glow']=page.locator('.form-tabs-list:visible .nav-link.active').evaluate("e=>{const s=getComputedStyle(e);return s.backgroundColor==='rgba(0, 0, 0, 0)' && s.boxShadow==='none' && s.outlineStyle==='none'}")
        tabs.filter(has_text='Details').click()
        page.screenshot(path=str(root/'.local/browser/company-settings-polish.png'),full_page=True)
        print(json.dumps({'checks':checks,'passed':all(checks.values())}))
        assert all(checks.values()),checks
    finally:
        print('stage: cleanup',flush=True)
        page.evaluate("async data=>frappe.xcall('frappe.client.set_value',{doctype:'Company',name:data.company,fieldname:'company_logo',value:data.url})",{'company':company,'url':original})
        if upload: page.evaluate("async name=>frappe.xcall('frappe.client.delete',{doctype:'File',name})",upload['name'])
        browser.close()

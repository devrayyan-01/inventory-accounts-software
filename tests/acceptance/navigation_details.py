"""Host browser checks for grouping, folder lines, charts and product image control."""
import argparse
import json
import traceback
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser()
parser.add_argument('--candidate', action='store_true')
parser.add_argument('--site', default='demo.localhost')
args = parser.parse_args()
password = (ROOT / f'.local/dev/{args.site}.admin_password').read_text().strip()
public = ROOT / 'apps/distribution_suite/distribution_suite/public'

with sync_playwright() as p:
    browser = p.chromium.launch(channel='msedge', headless=True,
                               args=['--host-resolver-rules=MAP *.localhost 127.0.0.1'])
    page = browser.new_page(viewport={'width':1440,'height':1000})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e).replace(password, '[redacted]')))
    if args.candidate:
        js = (public / 'js/chart_colours.mjs').read_text().replace('export ', '')
        js += '\n' + '\n'.join(line.replace('export ', '') for line in (public / 'js/chart_appearance.mjs').read_text().splitlines() if not line.startswith('import '))
        js += '\n' + (public / 'js/product_tags.mjs').read_text().replace('export ', '')
        js += '\n' + (public / 'js/comment_controls.js').read_text()
        js += '\n' + '\n'.join(line for line in (public / 'js/navigation_details.bundle.js').read_text().splitlines() if not line.startswith('import '))
        def candidate(route):
            route.fulfill(body=(public/'js/distribution_navigation.bundle.js').read_text()+'\n'+js,content_type='application/javascript')
        page.route('**/distribution_navigation.bundle.*.js', candidate)
        page.route('**/navigation_details.bundle.*.js', lambda route: route.fulfill(body='',content_type='application/javascript'))
        def style(route):
            response = route.fetch()
            route.fulfill(response=response, body=response.text()+'\n'+(public/'css/navigation_details.bundle.css').read_text())
        page.route('**/distribution_desk.bundle.*.css', style)
        page.route('**/navigation_details.bundle.*.css', lambda route: route.fulfill(body=(public/'css/navigation_details.bundle.css').read_text(),content_type='text/css'))
    try:
        page.goto(f'http://{args.site}:8090/login')
        page.locator('#login_email').fill('Administrator')
        page.locator('#login_password').fill(password)
        page.locator('section.for-login').get_by_role('button',name='Continue',exact=True).click()
        page.locator('#page-dashboard-view').wait_for(state='visible',timeout=60000)
        page.wait_for_function("document.querySelector('#desk-dock [data-distribution-module]')")
        page.evaluate('frappe.after_ajax()')
        back=page.locator('.page-container:visible .page-head .page-actions .distribution-back')
        back.wait_for(state='visible')
        assert back.bounding_box()['x'] > page.viewport_size['width']/2
        assert page.locator('.page-container:visible .page-title .distribution-back').count()==0
        assert page.locator('.page-container:visible .page-title').evaluate("el=>!!el.textContent.trim()")
        for small in [False, True]:
            page.evaluate('(small)=>document.body.classList.toggle("distribution-rail-small",small)',small)
            assert page.locator('#desk-dock .dock-utilities').evaluate("el=>getComputedStyle(el).borderBottomWidth === '1px'")
            admin = page.locator('#desk-dock [data-distribution-module="System Administration"]')
            assert admin.evaluate("el=>getComputedStyle(el,'::before').height === '1px'")
        page.evaluate('document.body.classList.remove("distribution-rail-small")')
        admin_box = page.locator('#desk-dock [data-distribution-module="System Administration"]').bounding_box()
        reports_box = page.locator('#desk-dock [data-distribution-module="Distribution Reports"]').bounding_box()
        profile_box = page.locator('#desk-dock .dock-user').bounding_box()
        assert admin_box['y'] - (reports_box['y'] + reports_box['height']) > 80
        assert 0 <= profile_box['y'] - (admin_box['y'] + admin_box['height']) <= 20
        rail = page.locator('#desk-dock .dock-items')
        for section in ['Reports','System Administration']:
            rail.get_by_role('button',name=section,exact=True).click()
            page.wait_for_function('frappe.app.sidebar.sidebar_expanded')
            folder = page.locator('.body-sidebar .section-item').first
            nested = folder.locator(':scope > .nested-container')
            if not nested.is_visible():
                folder.locator(':scope > .standard-sidebar-item > .item-anchor').click()
            assert nested.is_visible()
            child = nested.locator(':scope > .sidebar-item-container').first
            assert child.evaluate("el=>getComputedStyle(el,'::before').borderInlineStartWidth === '1px'")
            assert child.locator(':scope > .standard-sidebar-item').evaluate("el=>getComputedStyle(el,'::before').width === '12px'")
            assert page.evaluate('frappe.app.sidebar.sidebar_expanded')
            child.locator('a[href]').first.click()
            page.evaluate('frappe.after_ajax()')
            assert page.evaluate('frappe.app.sidebar.sidebar_expanded'), 'Sub-item navigation must keep the secondary sidebar open'
            if section=='Reports':
                geometry=page.evaluate("""()=>{
                    const refresh=frappe.query_report.refresh_button[0].getBoundingClientRect();
                    const back=document.querySelector('.page-container:not([style*="display: none"]) .distribution-back');
                    const b=frappe.query_report.page.page_actions.find('.distribution-back')[0].getBoundingClientRect();
                    return {refresh:refresh.height,back:b.height,offset:Math.abs(refresh.y+refresh.height/2-b.y-b.height/2)};
                }""")
                assert geometry['refresh']==geometry['back']==36 and geometry['offset']<1,geometry
            page.screenshot(path=f'.local/navigation-details-{section.replace(" ", "-")}.png')
            rail.get_by_role('button',name='Dashboard',exact=True).click()
        page.screenshot(path='.local/navigation-details-charts.png',full_page=True)
        page.evaluate("""()=>{
            const host=document.createElement('div');host.id='distribution-chart-check';
            document.body.appendChild(host);
            window.chartCheck=new frappe.Chart(host,{type:'bar',height:200,animate:false,
                data:{labels:['Positive','Negative'],datasets:[{name:'Net Profit/Loss',values:[12,-4]}]}});
        }""")
        page.wait_for_function("[...document.querySelectorAll('#distribution-chart-check .bar')].map(e=>e.style.fill).join(',')==='rgb(34, 197, 94),rgb(239, 68, 68)'")
        page.evaluate("chartCheck.update({labels:['Positive','Negative'],datasets:[{name:'Net Profit/Loss',values:[-8,5]}]})")
        page.wait_for_function("[...document.querySelectorAll('#distribution-chart-check .bar')].map(e=>e.style.fill).join(',')==='rgb(239, 68, 68),rgb(34, 197, 94)'")
        assert page.locator('#distribution-chart-check .bar').first.evaluate("e=>getComputedStyle(e).filter.includes('drop-shadow')")
        page.evaluate("document.getElementById('distribution-chart-check').remove()")
        page.evaluate("frappe.set_route('Form','Item','new-item')")
        page.wait_for_function("window.cur_frm?.doctype === 'Item' && cur_frm.fields_dict.image?.$wrapper.is(':visible')")
        assert page.locator('[data-fieldname="image"] .control-label').inner_text().strip() == 'Product image'
        tabs = page.locator('.page-container:visible .form-tabs-list .nav-link')
        tabs.filter(has_text='Inventory').click()
        active = page.locator('.page-container:visible .form-tabs-list .nav-link.active')
        assert active.evaluate("el=>getComputedStyle(el).boxShadow === 'none' && getComputedStyle(el).outlineStyle === 'none' && getComputedStyle(el).backgroundColor === 'rgba(0, 0, 0, 0)'")
        tabs.filter(has_text='Details').click()
        page.locator('[data-fieldname="image"]').get_by_role('button',name='Attach',exact=True).click()
        page.locator('.file-uploader').wait_for(state='visible')
        page.screenshot(path='.local/product-image-upload.png')
        page.locator('.modal:visible .btn-modal-close').click()
        page.locator('.file-uploader').wait_for(state='hidden')
        # A replaced history entry must not send Back outside the internal route log.
        page.evaluate('history.replaceState(history.state,"",location.href)')
        page.get_by_role('button',name='Go back',exact=True).click()
        page.wait_for_function("frappe.get_route()[0] === 'dashboard-view'")
        if args.site == 'demo.localhost':
            page.evaluate("frappe.set_route('Form','Item','DMD-TABLETS')")
            page.wait_for_function("window.cur_frm?.doc?.name === 'DMD-TABLETS' && !!cur_frm.tags?.tags")
            page.get_by_role('button',name='Details & attachments',exact=True).click()
            # Rendering-only tag refresh invokes no tag mutation endpoint.
            tag_checks = page.evaluate("""() => {
                const editor=cur_frm.tags, original=editor.user_tags;
                editor.refresh('Surgical,Fast moving,Imported,Sterile,Disposable,Medical');
                const tags=[...editor.wrapper[0].querySelectorAll('.distribution-product-tag')];
                const colours=tags.map(el=>getComputedStyle(el).backgroundColor);
                const nativeList=frappe.views.ListView.prototype.get_tags_html.call({doctype:'Item'},'Surgical,Fast moving',2,true);
                const html=document.createElement('div');html.innerHTML=nativeList;
                const listColours=[...html.children].map(el=>el.style.getPropertyValue('--distribution-tag-hue'));
                const result={count:tags.length,unique:new Set(colours).size,listUnique:new Set(listColours).size};
                editor.refresh(original);
                return result;
            }""")
            assert tag_checks == {'count':6,'unique':6,'listUnique':2}, tag_checks
            page.evaluate("cur_frm.comment_box.quill.setText('Layout check — unsent draft')")
            button=page.locator('.page-container:visible .btn-comment')
            button.wait_for(state='visible')
            editor=page.locator('.page-container:visible .comment-input-container .ql-editor')
            box, action=editor.bounding_box(),button.bounding_box()
            assert box['height'] >= 96
            assert action['y'] >= box['y']+box['height'] and abs(action['x']+action['width']-box['x']-box['width']) < 3
            editor.scroll_into_view_if_needed()
            page.screenshot(path='.local/comment-layout.png')
            page.set_viewport_size({'width':1280,'height':720})
            editor.scroll_into_view_if_needed()
            box, action=editor.bounding_box(),button.bounding_box()
            assert action['y'] >= box['y']+box['height'] and abs(action['x']+action['width']-box['x']-box['width']) < 3
            avatar=page.locator('#desk-dock .dock-user').bounding_box()
            assert avatar['y']+avatar['height'] <= 720
            page.set_viewport_size({'width':1440,'height':1000})
            page.evaluate("cur_frm.comment_box.quill.setText('')")
            page.evaluate("frappe.route_options={doc_type:'Item'};frappe.set_route('Form','Customize Form')")
            search=page.locator('.form-builder-container input[placeholder="Search properties..."]')
            # Select a native field to open the properties panel.
            page.locator('.form-builder-container .field').first.wait_for(state='visible')
            page.locator('.form-builder-container .field').first.click()
            search.wait_for(state='visible')
            geometry=search.evaluate("""el=>{
                const r=el.getBoundingClientRect(), icon=el.parentElement.querySelector('.search-icon').getBoundingClientRect();
                return {inset:parseFloat(getComputedStyle(el).paddingLeft),iconRight:icon.right-r.left,vertical:Math.abs(icon.y+icon.height/2-r.y-r.height/2)};
            }""")
            assert geometry['inset'] > geometry['iconRight'] and geometry['vertical'] < 2, geometry
            page.screenshot(path='.local/customize-form-search.png')
        assert not errors, errors
        print(json.dumps({'site':args.site,'separators':True,'admin_above_profile':True,'flat_tabs':True,'folder_lines':True,'native_image_uploader':True,'internal_back':True,'tags_comments_builder':args.site=='demo.localhost','browser_errors':errors}))
    except Exception as error:
        page.screenshot(path='.local/navigation-details-failure.png')
        print(json.dumps({'type':type(error).__name__,'line':traceback.extract_tb(error.__traceback__)[0].lineno,'route':page.evaluate('frappe.get_route()'),'message':str(error).replace(password,'[redacted]')[:700],'browser_errors':errors}))
        raise SystemExit(1) from None
    finally:
        browser.close()

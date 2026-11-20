"""Native comment keyboard, visibility, mentions and post/delete smoke on Demo."""
import argparse
import json
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('--candidate',action='store_true')
parser.add_argument('--socket-gap',action='store_true')
args=parser.parse_args()
password=(ROOT/'.local/dev/demo.localhost.admin_password').read_text().strip()
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror',lambda e:errors.append(type(e).__name__))
    if args.candidate:
        public=ROOT/'apps/distribution_suite/distribution_suite/public'
        def js(route):
            response=route.fetch()
            extra=(public/'js/comment_controls.js').read_text() if (public/'js/comment_controls.js').exists() else ''
            route.fulfill(response=response,body=response.text()+'\n'+extra)
        page.route('**/navigation_details.bundle.*.js',js)
        page.route('**/navigation_details.bundle.*.css',lambda r:r.fulfill(body=(public/'css/navigation_details.bundle.css').read_text(),content_type='text/css'))
    token='Comment check '+uuid4().hex
    posted=[]
    page.on('request',lambda r:posted.append(True) if 'frappe.desk.form.utils.add_comment' in r.url else None)
    try:
        page.goto('http://demo.localhost:8090/login')
        page.locator('#login_email').fill('Administrator')
        page.locator('#login_password').fill(password)
        page.locator('section.for-login').get_by_role('button',name='Continue',exact=True).click()
        page.locator('#page-dashboard-view').wait_for(state='visible',timeout=60000)
        page.evaluate("frappe.set_route('Form','Item','DMD-TABLETS')")
        page.wait_for_function("cur_frm?.doc?.name==='DMD-TABLETS' && !!cur_frm.comment_box?.quill")
        editor=page.locator('.page-container:visible .comment-box .ql-editor')
        assert editor.is_visible(), 'Comments should be visible without Details'
        toggle=page.get_by_role('button',name='Close comments',exact=True)
        toggle.click()
        assert not editor.is_visible()
        page.get_by_role('button',name='View comments',exact=True).click()
        assert editor.is_visible()
        page.get_by_role('button',name='Details & attachments',exact=True).click()
        page.get_by_role('button',name='Details & attachments',exact=True).click()
        assert editor.is_visible()
        alignment=editor.evaluate("e=>({padding:getComputedStyle(e).paddingLeft,placeholder:getComputedStyle(e,'::before').left,indent:getComputedStyle(e.querySelector('p')).textIndent})")
        assert alignment['padding']==alignment['placeholder'] and alignment['indent']=='0px',alignment
        # Exercise the native mention dropdown with a synthetic suggestion, without notifying anyone.
        page.route('**/api/method/frappe.desk.search.get_names_for_mentions',lambda r:r.fulfill(json={'message':[{'id':'ui-check@example.invalid','value':'UI Check','email':'ui-check@example.invalid','link':'/desk/user/ui-check@example.invalid'}]}))
        editor.click()
        page.keyboard.type('@UI')
        page.wait_for_function("cur_frm.comment_box.quill.getModule('mention').isOpen")
        page.keyboard.press('Enter')
        page.wait_for_function("!!cur_frm.comment_box.quill.root.querySelector('.mention')")
        assert not posted,'Selecting a mention must not post the comment'
        page.evaluate("cur_frm.comment_box.quill.setText('')")
        if args.socket_gap:
            page.evaluate("frappe.realtime.socket.disconnect()")
        editor.click()
        page.keyboard.type(token)
        page.keyboard.press('Shift+Enter')
        page.keyboard.type('Second line')
        assert not posted
        assert '\nSecond line' in page.evaluate('cur_frm.comment_box.quill.getText()')
        with page.expect_response('**/api/method/frappe.desk.form.utils.add_comment') as response:
            page.keyboard.press('Enter')
        result=response.value.json()['message']
        page.wait_for_function("cur_frm.comment_box.quill.getText().trim()===''",timeout=15000)
        assert len(posted)==1,posted
        saved=page.evaluate("name=>frappe.db.get_doc('Comment',name)",result['name'])
        assert token in saved['content'] and 'Second line' in saved['content']
        assert not saved.get('published'),'Posting must not expose internal comments to the website'
        page.wait_for_function('(token)=>cur_frm.timeline.wrapper.text().includes(token)',arg=token,timeout=5000)
        assert page.locator(f'.timeline-item[data-name="{result["name"]}"]').is_visible()
        # A delayed native socket add must not duplicate the confirmed response.
        page.evaluate("doc=>frappe.realtime.socket.emitEvent(['docinfo_update',{doc,key:'comments',action:'add'}])",result)
        assert page.locator(f'.timeline-item[data-name="{result["name"]}"]').count()==1
        assert page.evaluate("name=>cur_frm.get_docinfo().comments.filter(c=>c.name===name).length",result['name'])==1
        menus=page.locator('.page-container:visible .new-timeline .more-actions .dropdown-menu')
        assert all('Publish' not in text and 'Unpublish' not in text for text in menus.all_text_contents())
        page.keyboard.press('Enter')
        assert len(posted)==1
        # Failed saves keep the draft and do not add a success card.
        failed='Unsent '+uuid4().hex
        page.route('**/api/method/frappe.desk.form.utils.add_comment',lambda r:r.fulfill(status=403,json={'exc_type':'PermissionError'}))
        editor.fill(failed)
        page.keyboard.press('Enter')
        page.wait_for_function("cur_frm.comment_box.quill.isEnabled() && !cur_frm.comment_box.button.prop('disabled')")
        assert failed in page.evaluate('cur_frm.comment_box.quill.getText()')
        assert not page.evaluate('(text)=>cur_frm.timeline.wrapper.text().includes(text)',failed)
        page.screenshot(path=str(ROOT/'.local/comment-controls.png'))
        assert not errors,errors
        print(json.dumps({'default_visible':True,'independent_toggle':True,'caret_aligned':True,'enter_posts':True,'shift_enter_newline':True,'mention_selection':True,'no_publication_menu':True,'socket_gap':args.socket_gap,'immediate_visible':True,'delayed_event_deduplicated':True,'failed_draft_preserved':True,'browser_errors':errors}))
    finally:
        if posted:
            names=page.evaluate("token=>frappe.db.get_list('Comment',{filters:{reference_doctype:'Item',reference_name:'DMD-TABLETS',content:['like','%'+token+'%']},fields:['name']})",token)
            for row in names:
                page.evaluate("name=>frappe.xcall('frappe.client.delete',{doctype:'Comment',name})",row['name'])
        browser.close()

"""Check the shared Desk scrollbar grip without changing business data."""
from pathlib import Path

from playwright.sync_api import sync_playwright


root = Path(__file__).resolve().parents[2]
css_dir = root / "apps/distribution_suite/distribution_suite/public/css"

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="msedge", headless=True, ignore_default_args=["--hide-scrollbars"])
    page = browser.new_page(viewport={"width": 600, "height": 500})
    page.set_content("""<body class="distribution-desk"><div id="scroll" tabindex="0"
        style="width:240px;height:180px;overflow:scroll"><div style="width:1200px;height:1200px"></div></div></body>""")
    page.add_style_tag(content=(css_dir / "scroll_grips.css").read_text(encoding="utf-8"))
    scroller = page.locator("#scroll")
    initial = scroller.evaluate("""el => ({
        background: getComputedStyle(el, '::-webkit-scrollbar-thumb').backgroundImage,
        width: getComputedStyle(el, '::-webkit-scrollbar').width,
        button: getComputedStyle(el, '::-webkit-scrollbar-button').display
    })""")
    assert initial["background"] == "none", initial
    assert initial["width"] == "6px", initial
    assert initial["button"] == "none", initial
    scroller.hover(position={"x": 100, "y": 80})
    hovered = scroller.evaluate("""el => ({
        native: getComputedStyle(el).scrollbarColor,
        background: getComputedStyle(el, '::-webkit-scrollbar-thumb').backgroundImage,
        vertical: getComputedStyle(el, '::-webkit-scrollbar-thumb').backgroundSize
    })""")
    assert hovered["native"] == "auto", hovered
    assert "linear-gradient" in hovered["background"], hovered
    assert hovered["vertical"] == "4px 44px", hovered
    box = scroller.bounding_box()
    page.mouse.move(box["x"] + 20, box["y"] + box["height"] - 3)
    page.mouse.down()
    page.mouse.move(box["x"] + 90, box["y"] + box["height"] - 3, steps=8)
    page.mouse.up()
    assert scroller.evaluate("el => el.scrollLeft") > 0
    scroller.focus()
    page.keyboard.press("Home")
    page.keyboard.press("PageDown")
    page.wait_for_function("document.querySelector('#scroll').scrollTop > 0")
    page.mouse.wheel(0, 100)
    page.wait_for_function("document.querySelector('#scroll').scrollTop > 100")
    page.emulate_media(forced_colors="active")
    assert scroller.evaluate("el => getComputedStyle(el).scrollbarWidth") == "thin"
    browser.close()
print("Scrollbar grip styling, drag, keyboard and wheel passed")

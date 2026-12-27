"""Run against a local simulation with python tests/browser.py."""

import os
from playwright.sync_api import sync_playwright, expect

expect.set_options(timeout=45000)
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROME", "/usr/bin/chromium"), args=["--no-sandbox"]
    )
    p = b.new_page(viewport=dict(width=390, height=815))
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(90000)

    def start(k):
        p.goto(os.getenv("BASE", "http://localhost:3100") + "/?try=" + k)
        expect(p.locator("#phone")).to_be_visible()
        assert p.locator("#phone").evaluate("(el)=>el.scrollWidth<=el.clientWidth")

    def click(msg):
        p.locator(f'#phone [data-value="{msg}"]').first.click()

    def action(key):
        p.locator(f'#phone [data-action="{key}"]').first.click()

    def confirm():
        click("Confirm changes")
        expect(p.locator("#pinned")).to_contain_text("Confirmed")

    def type_msg(msg):
        p.fill("#message input", msg)
        p.press("#message input", "Enter")

    start("late")
    p.screenshot(path="/tmp/fresh.png")
    p.locator(".replylist button").first.click()
    expect(p.locator(".receipt")).to_be_visible()
    action("expand")
    p.screenshot(path="/tmp/review.png")
    action("expand")
    action("edit")
    click("Call before arrival")
    expect(p.locator(".receipt")).to_contain_text("Call before arrival")
    confirm()
    start("addr")
    action("address")
    p.fill("[name=line1]", "Flat 320, Green Heights")
    p.fill("[name=landmark]", "Near park")
    p.fill("[name=pincode]", "999999")
    p.locator("#repair button").click()
    expect(p.locator("#thread")).to_contain_text("serviceable")
    action("address")
    p.fill("[name=pincode]", "560038")
    p.locator("#repair button").click()
    expect(p.locator("mark").first).to_be_visible()
    confirm()
    start("cod")
    click("Pay online")
    expect(p.locator(".receipt")).to_contain_text("Payment unverified")
    confirm()
    start("want")
    click("I never ordered this")
    click("Return shipment")
    confirm()
    start("future")
    action("calendar")
    p.locator("#choices>button").last.click()
    confirm()
    p.set_viewport_size(dict(width=1340, height=870))
    start("late")
    type_msg("Kal shaam")
    expect(p.locator("#thread")).to_contain_text("shaam", ignore_case=True)
    action("menu")
    action("language")
    click("ta")
    expect(p.locator("#thread")).to_contain_text("டெலிவரி")
    action("menu")
    click("STOP")
    expect(p.locator("#message")).to_be_hidden()
    start("late")
    action("back")
    p.get_by_text("Take over conversation").click()
    expect(p.locator("#draft")).to_be_visible()
    p.get_by_text("Customer chat ↗").click()
    type_msg("hello")
    expect(p.locator(".out")).to_contain_text("hello")
    assert p.locator(".in").count() == 1
    action("back")
    p.fill("#draft", "Hello from ops")
    p.get_by_role("button", name="Send", exact=True).click()
    expect(p.locator(".history")).to_contain_text("Hello from ops")
    assert not errors, errors
    print(
        "5 journeys, mobile and desktop, correction, translation, STOP, takeover passed"
    )
    b.close()

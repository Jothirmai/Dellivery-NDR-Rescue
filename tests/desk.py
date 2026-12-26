import os
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROME", "/usr/bin/chromium"), args=["--no-sandbox"]
    )
    p = b.new_page(viewport={"width": 1440, "height": 950})
    p.set_default_timeout(20000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto(os.getenv("BASE", "http://localhost:3200"))

    def click(name):
        p.get_by_role("button", name=name, exact=True).click()

    expect(p.locator(".copilot")).to_be_visible()
    p.screenshot(path="/tmp/desk.png")
    p.fill("#q", "8124")
    expect(p.locator(".pad")).to_contain_text("8124")
    click("Take over conversation")
    expect(p.locator("#draft")).to_be_visible()
    click("Internal note")
    p.fill("#draft", "private-text")
    click("Save note")
    expect(p.locator(".history")).to_contain_text("private-text")
    click("Customer chat ↗")
    expect(p.locator("#thread")).not_to_contain_text("private-text")
    click("Back to ops")
    click("Insert draft")
    assert p.input_value("#draft")
    click("Timeline")
    assert p.input_value("#draft")
    p.select_option("#who", "Fatima")
    expect(p.locator("#lead")).to_be_visible()
    p.screenshot(path="/tmp/lead.png")
    r = p.locator("tr").filter(has_text="8124")
    r.locator("select").select_option("Rohit")
    r.get_by_text("Transfer").click()
    expect(r.locator("td").nth(3)).to_have_text("Rohit")
    p.select_option("#who", "Rohit")
    p.locator(".metric.me").click()
    expect(p.locator("#queue")).to_contain_text("8124")
    expect(p.locator("#draft")).to_be_visible()
    assert not p.input_value("#draft")
    click("Resume AI")
    expect(p.locator("#draft")).not_to_be_visible()
    p.fill("#q", "nothing")
    expect(p.locator("#empty")).to_be_visible()
    click("Clear filters")
    p.set_viewport_size({"width": 375, "height": 760})
    click("All shipments")
    p.locator(".case").first.click()
    expect(p.locator(".copilot")).to_be_visible()
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    click("← Queue")
    expect(p.locator("#queue")).to_be_visible()
    assert not errors, errors
    print("Desk OK")

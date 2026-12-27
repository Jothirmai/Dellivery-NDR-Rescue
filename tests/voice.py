import os
from playwright.sync_api import sync_playwright, expect

expect.set_options(timeout=45000)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROME", "/usr/bin/chromium"), args=["--no-sandbox"])
    p = b.new_page(viewport={"width": 390, "height": 800})
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(60000)
    p.goto(os.environ["BASE"] + "/?try=voice")

    def click(a):
        p.locator(f'[data-voice="{a}"]').click()

    click("demo")
    click("answer")
    p.wait_for_function("!promptAudio.paused && promptAudio.currentTime>0.1")
    print("Answered with playing audio", flush=True)
    click("slot")
    p.locator("#choices>button").last.click()
    p.locator('[data-value="Confirm changes"]').first.click()
    expect(p.locator("#pinned")).to_contain_text("Confirmed", timeout=25000)
    assert not errors, errors
    print("Voice to confirmed chat passed")
    b.close()

import asyncio
from playwright.async_api import async_playwright

async def run_task(prompt, send_log, send_browser):
    await send_log(f"Received prompt: {prompt}")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        await send_log("Navigating to Google...")
        await page.goto("https://google.com")

        for _ in range(10):  # Capture screenshots for ~10 seconds
            img = await page.screenshot()
            await send_browser(img)
            await asyncio.sleep(1)

        await send_log("Task finished.")
        await browser.close()
"""Capture the visible road route from the public Google Maps directions page."""
import asyncio
from collections import OrderedDict
import re
import sys
from time import monotonic
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit

from playwright.async_api import Error, async_playwright

BROWSER_CHANNEL = "chromium" if sys.platform == "linux" else "chrome"

UNAVAILABLE = "Google Maps 路线截图暂不可用，请重试或打开 Google Maps / Route capture unavailable. Retry or open Google Maps."


class RouteCaptures:
    def __init__(self):
        self.slots = asyncio.Semaphore(3)
        self.cache = OrderedDict()
        self.pending = {}
        self.failed = set()

    def ready(self, url):
        item = self.cache.get(url)
        return bool(item and monotonic() - item[0] < 3600)

    def warm(self, url):
        if self.ready(url) or url in self.pending:
            return
        self.failed.discard(url)
        task = asyncio.create_task(self._capture(url))
        self.pending[url] = task
        task.add_done_callback(self._settled)

    @staticmethod
    def _settled(task):
        if not task.cancelled():
            task.exception()

    async def _capture(self, url):
        try:
            async with self.slots:
                image = await capture_route(url)
                self.cache[url] = (monotonic(), image)
                self.cache.move_to_end(url)
                if len(self.cache) > 96:
                    self.cache.popitem(last=False)
                return image
        except ValueError:
            self.failed.add(url)
            raise
        finally:
            self.pending.pop(url, None)

    async def get(self, url):
        if self.ready(url):
            self.cache.move_to_end(url)
            return self.cache[url][1]
        self.warm(url)
        return await asyncio.shield(self.pending[url])

    async def close(self):
        tasks = list(self.pending.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def capture_route(url):
    parsed = urlsplit(url)
    query = parse_qs(parsed.query)
    if ((parsed.scheme, parsed.netloc, parsed.path) != ("https", "www.google.com", "/maps/dir/")
            or query.get("travelmode") != ["driving"]):
        raise ValueError(UNAVAILABLE)
    query["hl"] = ["en"]
    url = urlunsplit(parsed._replace(query=urlencode(query,doseq=True),fragment=""))
    try:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(channel=BROWSER_CHANNEL, headless=True, timeout=15000)
            try:
                page = await browser.new_page(viewport={"width":1450,"height":720},
                                              locale="en-SG", device_scale_factor=2)
                await page.goto(url, wait_until="domcontentloaded", timeout=25000)
                reject = page.get_by_role("button", name="Reject all", exact=True)
                if await reject.is_visible():
                    await reject.click(timeout=3000)
                directions = page.locator('[aria-label="Directions"]:visible').first
                await directions.wait_for(timeout=20000)
                await directions.get_by_text(re.compile(r"^\d+(?:[.,]\d+)?\s*(?:km|m|mi|ft)$")).first.wait_for(timeout=20000)
                await page.locator('canvas:visible').first.wait_for(timeout=6000)
                await page.get_by_text(re.compile("Map data.*Google", re.I)).first.wait_for(timeout=6000)
                if urlsplit(page.url).netloc != "www.google.com":
                    raise ValueError(UNAVAILABLE)
                panel = await directions.bounding_box()
                if panel is None:
                    raise ValueError(UNAVAILABLE)
                x = round(panel["x"] + panel["width"])
                if not 0 <= x < 800:
                    raise ValueError(UNAVAILABLE)
                await page.mouse.move(1050, 125)
                return await page.screenshot(clip={"x":x,"y":0,"width":1450-x,"height":720},
                                             animations="disabled",scale="device",timeout=10000)
            finally:
                await browser.close()
    except Error:
        raise ValueError(UNAVAILABLE) from None


async def driving_duration(page, url):
    """Read the selected driving route estimate shown in Google Maps."""
    await page.goto(url + "&hl=en", wait_until="domcontentloaded", timeout=20000)
    reject = page.get_by_role("button", name="Reject all", exact=True)
    if await reject.is_visible():
        await reject.click(timeout=3000)
    details = page.locator('[aria-label="Directions"]:visible').first.get_by_role("button", name="Details", exact=True).first
    await details.wait_for(timeout=18000)
    if urlsplit(page.url).netloc != "www.google.com":
        raise ValueError(UNAVAILABLE)
    label = await details.evaluate(r"""e => {
      const time = /^(?:(?:\d+\s*(?:hr|h|hour)s?)(?:\s+\d+\s*min)?|\d+\s*min)$/i;
      const distance = /^\d+(?:[.,]\d+)?\s*(?:km|m|mi|ft)$/i;
      for (let i=0; e && i<8; i++, e=e.parentElement) {
        const lines=e.innerText.split('\n').map(x=>x.trim());
        if (lines.some(x=>distance.test(x))) return lines.find(x=>time.test(x)) || '';
      }
      return '';
    }""")
    hours = re.search(r"(\d+)\s*h",label,re.I)
    minutes = re.search(r"(\d+)\s*min",label,re.I)
    if not hours and not minutes:
        raise ValueError(UNAVAILABLE)
    return (int(hours[1]) * 3600 if hours else 0) + (int(minutes[1]) * 60 if minutes else 0)

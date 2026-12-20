import json,re,time
from http.server import BaseHTTPRequestHandler,HTTPServer
from urllib.parse import quote
from playwright.sync_api import sync_playwright

cache={}
def search(title):
    if title in cache and time.time()-cache[title][0]<1800:
        return cache[title][1]
    page=browser.new_page(locale='ru-RU')
    try:
        page.route("**/*",lambda r:r.abort() if r.request.resource_type in ("image","media","font") else r.continue_())
        page.goto("https://vkvideo.ru/search?q="+quote(title,safe=""),wait_until="domcontentloaded",timeout=9000)
        links=page.locator('a[href*="/video-"]')
        links.first.wait_for(state="attached",timeout=6000)
        page.wait_for_timeout(650)
        result=[]
        for url,label in links.evaluate_all("els=>els.slice(0,80).map(e=>[e.href,e.innerText.slice(0,240)])"):
            m=re.fullmatch(r"https://vkvideo.ru/video(-\d+_\d+)(?:\?.*)?",url)
            duration=re.search(r"(\d+):(\d\d):(\d\d)$",label)
            if m and duration:
                h,mi,s=map(int,duration.groups())
                result.append(dict(id=m[1],title=label[:duration.start()].strip(),duration=h*3600+mi*60+s))
        if len(cache)>80:cache.clear()
        if result:cache[title]=time.time(),result
        return result
    finally:
        page.close()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_POST(self):
        if self.path!="/vk" or not 1<=int(self.headers.get("Content-Length",0))<=512:
            self.send_error(400);return
        try:
            title=json.loads(self.rfile.read(int(self.headers["Content-Length"])))["title"]
            if not isinstance(title,str) or not 1<=len(title)<=85:raise ValueError()
            data=json.dumps(search(title)).encode()
        except Exception:
            self.send_error(503);return
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

with sync_playwright() as p:
    browser=p.chromium.launch()
    HTTPServer(("0.0.0.0",8790),Handler).serve_forever()

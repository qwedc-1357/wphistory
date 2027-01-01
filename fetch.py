#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch zh.wikipedia articles on CCP history and build offline HTML bundle."""
import json, os, re, base64, time, urllib.request, urllib.parse, hashlib

API = "https://zh.wikipedia.org/w/api.php"
UA = {"User-Agent": "OfflineHistoryBot/1.0 (educational use)"}
OUT = "site"
os.makedirs(OUT, exist_ok=True)

ARTICLES = [
 "中国共产党","中国共产党历史","中国共产党章程","中国共产党纲领","中共一大","中共二大","中共三大",
 "中共四大","中共五大","中共六大","中共七大","中共八届十一中全会","中共九届二中全会 (1970年)",
 "八七会议","遵义会议","瓦窑堡会议","洛川会议","古田会议","三湾改编","延安整风运动","西柏坡会议",
 "南昌起义","秋收起义","广州起义 (1927年)","井冈山革命根据地","长征","中央苏区","五次反围剿战役",
 "西安事变","抗日战争","第二次国共内战","重庆谈判","三大战役","渡江战役","中国人民政治协商会议",
 "土地改革运动","抗美援朝","三大改造","反右运动","大跃进","庐山会议 (1959年)","七千人大会",
 "文化大革命","九一三事件","批林批孔运动","四五运动","两个凡是","实践是检验真理的唯一标准",
 "十一届三中全会","改革开放","中苏交恶","珍宝岛事件","中国共产党第十次全国代表大会",
 "中国共产党第十一次全国代表大会","中国共产党第十二次全国代表大会","中国共产党第十三次全国代表大会",
 "中国共产党第十四次全国代表大会","中国共产党第十五次全国代表大会","中国共产党第十六次全国代表大会",
 "中国共产党第十七次全国代表大会","中国共产党第十八次全国代表大会","中国共产党第十九次全国代表大会",
 "中国共产党第二十次全国代表大会",
 "六四事件","赵紫阳","胡耀邦","天安门广场","四二六社论","学潮","中国民主运动","文化大革命","林彪事件","江青","四人帮","首都戒严","天安门母亲运动",
]

def api(params):
    qs = urllib.parse.urlencode(params, "utf-8")
    for i in range(4):
        try:
            req = urllib.request.Request(API + "?" + qs, headers=UA)
            return json.load(urllib.request.urlopen(req, timeout=40))
        except Exception as e:
            print("retry", params.get("page"), e); time.sleep(3)
    return None

def get(url, binary=False):
    for i in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            return urllib.request.urlopen(req, timeout=60).read()
        except Exception as e:
            print("img retry", e); time.sleep(3)
    return b"" if binary else ""

def fetch(title):
    d = api({"action":"parse","page":title,"format":"json","prop":"text|displaytitle",
             "variant":"zh-cn","redirects":"1","disablelimitreport":"1"})
    if not d or "parse" not in d: return None, None
    return d["parse"]["title"], d["parse"]["text"]["*"]

IMG_RE = re.compile(r'(src)="(//upload\.wikimedia\.org/[^"]+)"')
def process(html, seen_imgs):
    def repl(m):
        url = "https:" + m.group(2)
        # force thumb to 640px
        url = re.sub(r'/(images/\S+?)/(\d+)px-', r'/\1/640px-', url)
        if not "640px" in url and "/thumb/" in url:
            url = url.rsplit("/",1)[0] + "/640px-" + url.rsplit("/",1)[1]
        h = hashlib.md5(url.encode()).hexdigest()[:16]
        path = "/tmp/imgs/%s" % h
        if h not in seen_imgs:
            os.makedirs("/tmp/imgs", exist_ok=True)
            data = get(url, True)
            if data and len(data) < 4000000:
                open(path,"wb").write(data); seen_imgs[h] = len(data)
            else:
                seen_imgs[h] = 0
        if seen_imgs[h]:
            b64 = base64.b64encode(open(path,"rb").read()).decode()
            return 'src="data:image/%s;base64,%s"' % ("png" if url.endswith(".png") else "jpeg", b64)
        return 'src=""'
    return IMG_RE.sub(repl, html)

CSS = """body{font-family:'PingFang SC','Microsoft YaHei',sans-serif;max-width:800px;margin:0 auto;padding:16px;line-height:1.75;color:#222}
h1,h2,h3{color:#1a1a1a} table{border-collapse:collapse;max-width:100%} td,th{border:1px solid #ccc;padding:4px 8px;font-size:.9em}
img{max-width:100%;height:auto} .thumb{margin:8px 0} a{color:#36c;text-decoration:none} .navbox,.metadata,.mbox-small,.noprint,.mw-editsection,#toc{display:none}
sup.reference{display:none} .infobox{float:right;margin:0 0 8px 12px;background:#f8f9fa;font-size:.85em;max-width:320px}
.thumbcaption{font-size:.85em;color:#555} """

def page_html(title, body):
    return "<!DOCTYPE html><html lang=zh><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>%s</title><style>%s</style></head><body><article>%s</article></body></html>" % (title, CSS, body)

seen = {}
entries = []
for t in ARTICLES:
    real, body = fetch(t)
    if not body:
        print("MISS:", t); entries.append((t, None)); continue
    body = process(body, seen)
    fn = hashlib.md5(real.encode()).hexdigest()[:12] + ".html"
    open(os.path.join(OUT, fn), "w", encoding="utf-8").write(page_html(real, body))
    entries.append((real, fn))
    print("OK:", real, len(body))
    time.sleep(4)

idx = ["<!DOCTYPE html><html lang=zh><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>中共党史 · 维基百科离线资料</title><style>%s</style></head><body>" % CSS]
idx.append("<h1>中共党史 · 维基百科离线资料</h1><p>来源：中文维基百科（离线快照，含图片）</p><ul>")
for real, fn in entries:
    if fn: idx.append('<li><a href="%s">%s</a></li>' % (fn, real))
idx.append("</ul></body></html>")
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write("\n".join(idx))
print("DONE", len([e for e in entries if e[1]]), "articles,", len(seen), "images")
images")

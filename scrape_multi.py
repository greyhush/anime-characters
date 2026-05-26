#!/usr/bin/env python3
"""
scrape_multi.py — 三源并行爬取：AniList / Pixiv / Danbooru
每个角色分别存一张：name_anilist.jpg / name_pixiv.jpg / name_danbooru.jpg
"""

import os, sys, json, time, re, urllib.request, urllib.parse, hashlib, secrets
from io import BytesIO
from PIL import Image

try:
    import openpyxl
except ImportError:
    sys.exit("pip install openpyxl")

EXCEL = os.path.expanduser("~/.hermes/cache/documents/doc_b379fd27eb0b_第四届实萌海选赛名单分组 - 终.xlsx")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
PROXY = "http://172.25.224.1:7890"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
PIXIV_UA = "PixivAndroidApp/5.0.234 (Android 13; Pixel 7)"

# ═══ Pixiv OAuth ═══
PIXIV_CID = "MOBrBDS8blbauoSck0ZfDbtuzpyT"
PIXIV_CSEC = "lsACyCD94FhDUtGTXi3QzcFE2uU1hqtDaKeqrdwj"
PIXIV_REFRESH = "jsZ10yIAUbLzVxIa0uMLD1pkkjmfkzmvR3SbQG3TMk4"

# ═══ 名字映射 ═══
try:
    from name_map import CHAR_NAME_MAP
except:
    CHAR_NAME_MAP = {}

# ═══ 网络 ═══
def proxy_get(url, headers=None, timeout=15, user_agent=UA):
    ph = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
    opener = urllib.request.build_opener(ph)
    h = {"User-Agent": user_agent}
    if headers: h.update(headers)
    req = urllib.request.Request(url, headers=h)
    return opener.open(req, timeout=timeout)

def proxy_post(url, body, ct="application/x-www-form-urlencoded", user_agent=UA):
    ph = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
    opener = urllib.request.build_opener(ph)
    data = body.encode() if isinstance(body, str) else body
    req = urllib.request.Request(url, data=data,
                                headers={"User-Agent": user_agent, "Content-Type": ct})
    return opener.open(req, timeout=15)

def download_img(url, referer=None):
    try:
        h = {"User-Agent": UA}
        if referer: h["Referer"] = referer
        data = proxy_get(url, headers=h).read()
        return Image.open(BytesIO(data))
    except:
        return None

def crop_square(img):
    w, h = img.size; s = min(w, h)
    return img.crop(((w-s)//2, (h-s)//2, (w-s)//2+s, (h-s)//2+s))

def safe_name(name):
    return re.sub(r'[/\\:*?"<>| ]', '_', name)

# ═══ AniList ═══
def search_anilist(name):
    jp = CHAR_NAME_MAP.get(name, name)
    query = "query($s:String){Character(search:$s){name{full}image{large}}}"
    body = json.dumps({"query": query, "variables": {"s": jp}})
    try:
        resp = proxy_post("https://graphql.anilist.co", body, "application/json")
        char = json.loads(resp.read()).get("data", {}).get("Character")
        if char and char.get("image", {}).get("large"):
            return char["image"]["large"]
    except:
        pass
    return None

# ═══ Pixiv ═══
_pixiv_token = {"t": None, "ts": 0}

def _pixiv_refresh():
    now = time.time()
    if _pixiv_token["t"] and now - _pixiv_token["ts"] < 2800:
        return _pixiv_token["t"]
    try:
        data = urllib.parse.urlencode({
            "client_id": PIXIV_CID, "client_secret": PIXIV_CSEC,
            "grant_type": "refresh_token", "refresh_token": PIXIV_REFRESH,
            "device_token": hashlib.md5(secrets.token_bytes(16)).hexdigest(),
        }).encode()
        resp = proxy_post("https://oauth.secure.pixiv.net/auth/token", data, user_agent=PIXIV_UA)
        result = json.loads(resp.read())
        t = result.get("access_token")
        if t:
            _pixiv_token["t"] = t
            _pixiv_token["ts"] = now
            return t
    except:
        pass
    return None

def search_pixiv(name):
    token = _pixiv_refresh()
    if not token:
        return None
    jp = CHAR_NAME_MAP.get(name, name)
    # 搜索策略：先中文名，没结果再试英文名
    keywords = [name]
    if jp != name:
        keywords.append(jp)
    
    for keyword in keywords:
        params = urllib.parse.urlencode({
            "word": keyword, "search_target": "partial_match_for_tags",
            "sort": "popular_desc", "filter": "for_ios",
        })
        url = f"https://app-api.pixiv.net/v1/search/illust?{params}"
        try:
            resp = proxy_get(url, headers={"Authorization": f"Bearer {token}"}, user_agent=PIXIV_UA)
            for ill in json.loads(resp.read()).get("illusts", [])[:10]:
                # 过滤NSFW: sanity_level 2=全年龄, 3=R-15, 4+=R-18
                sanity = ill.get("sanity_level", 6)
                if sanity > 2:
                    continue
                # 额外检查标签
                tags = [t.get("name", "") for t in ill.get("tags", [])]
                if any(t in tags for t in ["R-18", "R-18G", "ロリ", "loli"]):
                    continue
                img = ill.get("image_urls", {}).get("large") or ill.get("image_urls", {}).get("medium")
                if img:
                    return img
        except urllib.error.HTTPError as e:
            if e.code == 403:
                _pixiv_token["t"] = None  # force refresh next time
        except:
            pass
        time.sleep(1)  # 避免请求过快
    return None

# ═══ Danbooru ═══
# 作品名 → Danbooru franchise后缀 (Danbooru用括号格式)
FRANCHISE_MAP = {
    "原神": "genshin_impact", "Genshin Impact": "genshin_impact",
    "小林家的龙女仆": "maidragon", "龙女仆": "maidragon",
    "BanG Dream": "bang_dream", "BanG Dream系列": "bang_dream",
    "Re:0": "re:zero", "Re:Zero": "re:zero",
    "命运石之门": "steins;gate",
    "Fate": "fate/stay_night",
    "五等分的新娘": "go_toubun_no_hanayome",
    "境界的彼方": "kyoukai_no_kanata",
    "轻音少女": "k-on",
    "偶像大师": "the_idolmaster",
    "公主连结": "princess_connect",
    "约会大作战": "date_a_live",
    "少女☆歌剧": "shoujo_kageki_revue_starlight",
    "ATRI": "atri:_my_dear_moments",
    "Lain": "serial_experiments_lain",
}

def search_danbooru(name, franchise=""):
    jp = CHAR_NAME_MAP.get(name, name)
    # 尝试多种标签格式
    franchise_suffix = FRANCHISE_MAP.get(franchise, "")
    tag_candidates = []
    
    # Danbooru格式: name_(franchise)
    if franchise_suffix:
        tag_candidates.append(f"{jp.lower().replace(' ', '_')}_({franchise_suffix})")
    tag_candidates.append(jp.lower().replace(" ", "_"))
    
    for tag in tag_candidates:
        tags = urllib.parse.quote(tag)
        url = f"https://danbooru.donmai.us/posts.json?tags={tags}&limit=5"
        try:
            # Danbooru屏蔽标准UA，需要特殊处理
            resp = proxy_get(url, user_agent="Danbooru/1.0")
            for p in json.loads(resp.read()):
                u = p.get("file_url") or p.get("large_file_url")
                if u and p.get("image_width", 0) >= 300:
                    return u
        except:
            pass
        time.sleep(0.3)
    return None

# ═══ 主流程 ═══
def scrape_one(name, franchise=""):
    """搜索三个源，返回 {anilist: url, pixiv: url, danbooru: url}"""
    results = {}
    
    # AniList
    url = search_anilist(name)
    if url: results["anilist"] = url
    time.sleep(0.3)
    
    # Pixiv
    url = search_pixiv(name)
    if url: results["pixiv"] = url
    time.sleep(1.5)  # Pixiv rate limit
    
    # Danbooru (需要franchise来拼标签)
    url = search_danbooru(name, franchise)
    if url: results["danbooru"] = url
    time.sleep(0.5)
    
    return results

def save_multi(name, urls):
    """下载并保存多个源的图片"""
    os.makedirs(OUT, exist_ok=True)
    fn = safe_name(name)
    saved = []
    
    for source, url in urls.items():
        referer = "https://www.pixiv.net/" if source == "pixiv" else None
        img = download_img(url, referer=referer)
        if img and min(img.size) >= 100:
            cropped = crop_square(img).resize((512, 512), Image.Resampling.LANCZOS)
            path = os.path.join(OUT, f"{fn}_{source}.jpg")
            if cropped.mode == "RGBA":
                cropped = cropped.convert("RGB")
            cropped.save(path, quality=95)
            saved.append(source)
    return saved

def load_chars():
    wb = openpyxl.load_workbook(EXCEL)
    ws = wb.active
    chars = []
    g = None
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is not None: g = row[0]
        if row[1]:
            chars.append({"group": g, "name": str(row[1]).strip(),
                         "source": str(row[2]).strip() if row[2] else ""})
    return chars

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--name", type=str, default="")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()
    
    chars = load_chars()
    
    if args.list:
        for i, c in enumerate(chars):
            print(f"{i+1:3d}. {c['name']} ({c['source']})")
        return
    
    if args.name:
        chars = [c for c in chars if c["name"] == args.name]
    elif not args.all:
        if args.limit: chars = chars[:args.limit]
        else: chars = chars[:10]
    
    stats = {"anilist": 0, "pixiv": 0, "danbooru": 0, "fail": 0}
    
    for i, c in enumerate(chars):
        name = c["name"]
        src = c["source"]
        print(f"[{i+1}/{len(chars)}] 🔍 {name} ({src})", end=" ", flush=True)
        
        urls = scrape_one(name, c.get("source", ""))
        saved = save_multi(name, urls)
        
        tags = []
        for s in ["anilist", "pixiv", "danbooru"]:
            if s in saved:
                stats[s] += 1
                tags.append(f"{s}✅")
        
        if not saved:
            stats["fail"] += 1
            print("❌")
        else:
            print(" ".join(tags))
    
    print(f"\n📊 结果: AniList={stats['anilist']} Pixiv={stats['pixiv']} Danbooru={stats['danbooru']} 失败={stats['fail']}")
    print(f"📁 图片保存在: {OUT}")

if __name__ == "__main__":
    main()

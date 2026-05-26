"""Pixiv API 封装 — 用 refresh_token 获取 access_token 并搜索/下载图片"""

import json
import time
import urllib.request
import urllib.parse
import base64
import hashlib
import secrets

PROXY = "http://172.25.224.1:7890"
UA = "PixivAndroidApp/5.0.234 (Android 13; Pixel 7)"

# Pixiv OAuth endpoints
CLIENT_ID = "MOBrBDS8blbauoSck0ZfDbtuzpyT"
CLIENT_SECRET = "lsACyCD94FhDUtGTXi3QzcFE2uU1hqtDaKeqrdwj"
LOGIN_URL = "https://app-api.pixiv.net/web/v1/login"
AUTH_TOKEN_URL = "https://oauth.secure.pixiv.net/auth/token"

REFRESH_TOKEN = "jsZ10yIAUbLzVxIa0uMLD1pkkjmfkzmvR3SbQG3TMk4"


def _proxy_opener():
    ph = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
    return urllib.request.build_opener(ph)


def _gen_device_token():
    return hashlib.md5(secrets.token_bytes(16)).hexdigest()


def refresh_access_token():
    """用 refresh_token 换取 access_token"""
    device_token = _gen_device_token()
    
    data = urllib.parse.urlencode({
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "grant_type": "refresh_token",
        "refresh_token": REFRESH_TOKEN,
        "device_token": device_token,
    }).encode()
    
    req = urllib.request.Request(
        AUTH_TOKEN_URL,
        data=data,
        headers={
            "User-Agent": UA,
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    
    opener = _proxy_opener()
    resp = opener.open(req, timeout=15)
    result = json.loads(resp.read())
    return result.get("access_token")


_access_token_cache = {"token": None, "ts": 0}


def get_access_token():
    """获取 access_token（带缓存）"""
    now = time.time()
    if _access_token_cache["token"] and now - _access_token_cache["ts"] < 3000:
        return _access_token_cache["token"]
    
    token = refresh_access_token()
    _access_token_cache["token"] = token
    _access_token_cache["ts"] = now
    return token


def pixiv_search(keyword, limit=5):
    """搜索Pixiv插画，返回图片URL列表"""
    token = get_access_token()
    if not token:
        return []
    
    params = urllib.parse.urlencode({
        "word": keyword,
        "search_target": "exact_match_for_tags",
        "sort": "popular_desc",
        "filter": "for_ios",
    })
    
    url = f"https://app-api.pixiv.net/v1/search/illust?{params}"
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Authorization": f"Bearer {token}",
    })
    
    try:
        opener = _proxy_opener()
        resp = opener.open(req, timeout=15)
        data = json.loads(resp.read())
        
        results = []
        for illust in data.get("illusts", [])[:limit]:
            # 取中图或大图
            img_urls = illust.get("image_urls", {})
            img_url = img_urls.get("large") or img_urls.get("medium")
            if img_url:
                results.append({
                    "url": img_url,
                    "title": illust.get("title", ""),
                    "author": illust.get("user", {}).get("name", ""),
                    "illust_id": illust.get("id"),
                })
        return results
    except Exception as e:
        return []


def pixiv_download(url):
    """下载Pixiv图片（需要加 Referer）"""
    req = urllib.request.Request(url, headers={
        "User-Agent": "PixivAndroidApp/5.0.234",
        "Referer": "https://www.pixiv.net/",
    })
    opener = _proxy_opener()
    resp = opener.open(req, timeout=15)
    return resp.read()

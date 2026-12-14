# -*- coding: utf-8 -*-
# ==============================================================================
#  ARIYAN Guest Generator — extract from main.py
#  Drop-in replacement for guest_generator.py
# ==============================================================================

import os, sys, json, time, random, string, hashlib, hmac, uuid, re, base64, threading
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
import urllib3
from requests.adapters import HTTPAdapter
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ─────────────────────────── CONSTANTS (main.py) ────────────────────────────
_J_BASE_NAME    = "ARIYAN"
_J_NAME_LEN     = 12
_J_PASSWORD_PFX = "ARIYAN_"
_J_REGIONS      = {"1": ("BD", "bn"), "2": ("IND", "hi"), "BD": ("BD", "bn"), "IND": ("IND", "hi")}
_J_API_BASE     = "https://100067.connect.garena.com"
_J_MAJOR_BASE   = "https://loginbp.ppmainecoonghj.com"
_J_CLIENT_BASE  = "https://clientbp.ppmainecoonghj.com"
_J_API_KEY      = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
_J_DEF_AES_KEY  = bytes([89,103,38,116,99,37,68,69,117,104,54,37,90,99,94,56])
_J_DEF_AES_IV   = bytes([54,111,121,90,68,114,50,50,69,51,121,99,104,106,77,37])

_J_REG_HEADERS = {
    "Connection": "Keep-Alive",
    "Accept": "application/json",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json; charset=utf-8",
    "Host": "100067.connect.garena.com",
}

_J_COOKIE_POOL = [
    "datadome=y23Z3X17pgkMHEt5zY8dqxC6BIf7WJMgC0RXNbqifHT7t9zajKe_hegFb1Ie9_7JixXpz7FRGVodOn~mWPk_NrqIIhUOXDYqKOahzoRQcyEy77GWEMcdA9_MqPJeM5qv",
    "datadome=oYpIhVco_RFvLHe_T9KFd5wuY0gcQuNfrlt4rHJY5QOkwv4TGt8gPMK32MbHuBdzJyfXnXlfzNZT_2tHr2kys8AMYT2~T71QP1S78_7Pdx4JLOXdSrflPT6cOX2vsyJh",
    "datadome=xJ8LmPnQvRtYbKc2dWfGhS4eZa9iUjM3oXpN6qT1vR7yL5kC8mB0nD4fH2gE6aJ",
]

_J_MAJOR_HEADERS = {
    "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
    "Accept-Encoding": "deflate, gzip",
    "X-GA-SV": "1789535859",
    "Authorization": "Bearer",
    "X-GA": "v1 1",
    "ReleaseVersion": "OB55",
    "Content-Type": "application/x-www-form-urlencoded",
    "X-Unity-Version": "2018.4.12f1",
}

_J_FIELD_22 = bytes.fromhex(
    "4747524501010100620200001052aa0d669c6a368f08338060d2ee0690053af84a41edcd3558556ec10f24f4"
    "6c93ac64ca41a16732c46a2cb071246a79b8929032f9e1b6f4ef331bd53cabf29b09b97349a46e9863c0314e"
    "1a0d80819fef8aabf03876b3d037db354a7ccb5c1bce96411fb3753f6f50e44c69c4ed617fa30efb8ffc0517"
    "ff2f636739be1f304d999cfd6fd48bf69454199794c3dc88f55a4bdbd66534d5a061359cdfd1fb680cd37918"
    "df9fdb3cf7d80067b0a3506c90063cf62b2ccec11e23913a2fd7c4ef091331967bb518a5ad1e551146b90821"
    "be800883abadde39d6c80a5d798611466c748f075481806c5842ce45e6bd4e3368ec08fe2ec41ceb880cd862"
    "49eb71693f79f0bccf9e590c3fae12519fe08c7a1905d0927690109e0df28574bb14847225db1a59230e6662"
    "ed7730e15ff9a6c815cb41b420edeada735a4b03e181037c37c2c850257311df2f07b0a56e759372cbd0268e"
    "3f13a292ee4373e38ab5096e0342a5e0d7fec6da2bbc265d74baadd2b24ee4f74862f82c21d6694bac53f8ce"
    "80312a30068a6276a641c19b11d0305c6fe2f531ac7de578b29f543697f5c73663e6f23aa15277b6122dcd4d"
    "4171e38f9ac0b173f39c58416a16c5c1f4a35acd065ce78f449cf538a249339e763272d458e4ed86c976591a"
    "9c066b3a37111e44091eb6b5a795249f3e5145db022a6055f2cc675936391312f688f89627845df222a91156"
    "555225be36f9714a0ba50246d0f003bda3c9c1292ab73b4f79635ddd023218eda93a302d79e023404c143965"
    "44a930b98ed54771aca7fec10d095587685b473e81a9619764fad9256529dcd6e911f4f4629612287d4ee3ec"
    "5389f6ec4ec020b0e2aac017232a9197be9e46239ce690fe5d4872b2e98e651510c971667f3aca8b59f3e9d5"
    "0e43"
)

_J_XOR_KS = bytes([
    0x30,0x30,0x30,0x32,0x30,0x31,0x37,0x30,
    0x30,0x30,0x30,0x30,0x32,0x30,0x31,0x37,
    0x30,0x30,0x30,0x30,0x30,0x32,0x30,0x31,
    0x37,0x30,0x30,0x30,0x30,0x30,0x32,0x30
])

_J_DEVICES = [
    "SM-S918B", "SM-S908B", "SM-S928B", "SM-S921B", "SM-S911B",
    "OnePlus 11", "OnePlus 10 Pro", "Pixel 7 Pro", "Pixel 7", "iQOO 11"
]
_J_LANGS = ["en", "hi", "bn"]
_J_SUP_MAP = {
    "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴",
    "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹"
}

_j_session_pool = []
_j_pool_lock = threading.Lock()


def _j_make_session():
    s = requests.Session()
    s.verify = False
    from urllib3.util.retry import Retry
    retry = Retry(total=0, connect=0, read=0, redirect=0, status=0,
                  backoff_factor=0.0, status_forcelist=[],
                  allowed_methods=None, raise_on_status=False)
    adapter = HTTPAdapter(max_retries=retry, pool_connections=20, pool_maxsize=40, pool_block=False)
    s.mount('https://', adapter)
    s.mount('http://', adapter)
    s.headers.update({"Connection": "Keep-Alive", "Accept-Encoding": "gzip, deflate"})
    return s


def _j_get_session():
    with _j_pool_lock:
        if _j_session_pool:
            return _j_session_pool.pop()
    return _j_make_session()


def _j_release_session(s):
    if s is None:
        return
    with _j_pool_lock:
        if len(_j_session_pool) < 20:
            _j_session_pool.append(s)
            return
    try:
        s.close()
    except Exception:
        pass


def _j_make_name() -> str:
    need = max(1, _J_NAME_LEN - len(_J_BASE_NAME))
    digits = ''.join(random.choices(string.digits, k=need))
    return _J_BASE_NAME + ''.join(_J_SUP_MAP[d] for d in digits)


def _j_sign(payload: str) -> str:
    return hmac.new(_J_API_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()


def _j_encrypt(plain_hex: str, key=None, iv=None) -> bytes:
    plain = bytes.fromhex(plain_hex)
    if key is None: key = _J_DEF_AES_KEY
    if iv  is None: iv  = _J_DEF_AES_IV
    return AES.new(key, AES.MODE_CBC, iv).encrypt(pad(plain, AES.block_size))


def _j_gen_password() -> str:
    return _J_PASSWORD_PFX + ''.join(random.choices(string.ascii_letters + string.digits, k=8))


def _j_ua() -> str:
    return (f"GarenaMSDK/4.0.44({random.choice(_J_DEVICES)} ;Android "
            f"{random.choice(['11','12','13','14'])};{random.choice(_J_LANGS)};IND;"
            f"app 2.127.1 2019118047;)")


def _j_varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n: b |= 0x80
        out.append(b)
        if not n: break
    return bytes(out)


def _j_field(fn: int, v) -> bytes:
    if isinstance(v, int):
        return _j_varint((fn << 3) | 0) + _j_varint(v)
    if isinstance(v, (str, bytes)):
        ev = v.encode('utf-8') if isinstance(v, str) else v
        return _j_varint((fn << 3) | 2) + _j_varint(len(ev)) + ev
    return b''


def _j_build(d: dict) -> bytes:
    return b''.join(_j_field(k, v) for k, v in d.items())


def _j_decode_varint(data: bytes, offset: int):
    result = 0; shift = 0
    while offset < len(data):
        b = data[offset]; offset += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, offset
        shift += 7
        if shift > 64:
            return None, offset
    return None, offset


def _j_decode_pb(data: bytes) -> dict:
    result = {}; offset = 0
    while offset < len(data):
        tag, offset = _j_decode_varint(data, offset)
        if tag is None: break
        wt = tag & 7; fn = str(tag >> 3)
        if wt == 0:
            v, offset = _j_decode_varint(data, offset)
            result[fn] = {"type": "int", "data": v}
        elif wt == 2:
            ln, offset = _j_decode_varint(data, offset)
            if ln is None or offset + ln > len(data): break
            vb = data[offset:offset+ln]; offset += ln
            try: result[fn] = {"type": "str", "data": vb.decode('utf-8')}
            except Exception: result[fn] = {"type": "bytes", "data": vb}
        else: break
    return result


def _j_field14(open_id: str) -> bytes:
    ob = open_id.encode('utf-8')
    return bytes([ob[i] ^ _J_XOR_KS[i % 32] for i in range(len(ob))])


def _j_major_login_proto(open_id, access_token, lang, region):
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    model = random.choice(_J_DEVICES)
    android_ver = random.choice(["11", "12", "13", "14"])
    api_level = 30 + int(android_ver) - 11
    rand_ip = f"{random.randint(27,223)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"
    rand_ad = f"Google|{uuid.uuid4()}"
    reg = str(region or "BD").upper()
    if reg == "IND":
        client_ver = "1.134.21"
        os_str = f"Android OS {android_ver} / API-{api_level}"
        region_field = "IND"
    else:
        client_ver = "1.132.21"
        os_str = f"Android OS {android_ver} / API-{api_level} (SP1A.210812.016.C2)"
        region_field = "BD"

    fields = {
        3: now, 4: "free fire", 5: 1,
        7: client_ver, 8: os_str, 9: "Handheld",
        10: "WIFI", 11: "WIFI", 12: 1610, 13: 720, 14: "272",
        15: "ARM64 FP ASIMD AES | 5606 | 8",
        16: 7659, 17: "Adreno (TM) 610",
        18: "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)",
        19: rand_ad, 20: rand_ip, 21: lang,
        22: open_id, 23: "4", 24: "Handheld", 25: model,
        26: region_field, 29: access_token, 30: 1,
        41: "WIFI", 42: "WIFI",
        57: "7428b253defc164018c604a1ebbfebdf",
        60: 105308, 61: 71075, 62: 2425, 64: 71203,
        65: 105308, 66: 71203, 67: 105308,
        73: 2, 74: "/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/lib/arm64",
        76: 1,
        77: "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/base.apk",
        78: 3, 79: 2, 81: "64", 83: "2019121229", 85: 3,
        86: "OpenGLES2", 87: 4095, 88: 4, 92: 10123,
        93: "android",
        94: "KqsHT/JBfwCTDMrgzKaDGNvGCbzfv1uZ2UygUeRU+Tgdrz78N42mIyaTLaKXIJ2Wx1WsVrUvLhxBcq2OO0dMoVwxYeruFFxb/8ByahXQZzVgE5Vq",
        95: 111207,
        96: '{"cur_rate":[60,90,120],"support_etc2":false}',
        97: 1, 99: "4", 100: "4",
        104: 49863, 105: 1,
        106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066",
        107: "1.7808b26c4b1c200c",
    }
    return _j_encrypt(_j_build(fields).hex())


def _j_extract_key_iv(resp_bytes: bytes, offset: int = 0):
    try:
        buf = resp_bytes[offset:]
        pos = 0
        raw_fields = {}
        while pos < len(buf):
            tag, pos = _j_decode_varint(buf, pos)
            if tag is None: break
            fn, wt = tag >> 3, tag & 7
            if wt == 0: _, pos = _j_decode_varint(buf, pos)
            elif wt == 2:
                ln, pos = _j_decode_varint(buf, pos)
                if ln is None or pos + ln > len(buf): break
                raw_fields[fn] = buf[pos:pos+ln]; pos += ln
            elif wt == 1: pos += 8
            elif wt == 5: pos += 4
            else: break
        for kf, vf in ((22, 23), (24, 25), (6, 7)):
            k = raw_fields.get(kf); v = raw_fields.get(vf)
            if (isinstance(k, (bytes, bytearray)) and len(k) == 16 and
                isinstance(v, (bytes, bytearray)) and len(v) == 16):
                return bytes(k), bytes(v)
    except Exception: pass
    return _J_DEF_AES_KEY, _J_DEF_AES_IV


def _j_register_one(region: str, lang: str):
    import re
    session = None
    try:
        name = _j_make_name()
        session = _j_get_session()
        cookie = random.choice(_J_COOKIE_POOL)
        password = _j_gen_password()
        user_agent = _j_ua()

        reg_payload = '{"app_id":100067,"client_type":2,"password":"%s","source":2}' % password
        h = dict(_J_REG_HEADERS)
        h["User-Agent"] = user_agent
        h["Cookie"] = cookie
        h["Authorization"] = f"Signature {_j_sign(reg_payload)}"
        r = session.post(f"{_J_API_BASE}/api/v2/oauth/guest:register",
                         headers=h, data=reg_payload, timeout=15, verify=False)
        if r.status_code == 429:
            time.sleep(1.0); return None
        if r.status_code != 200: return None
        j = r.json()
        if j.get("code") != 0: return None
        uid = j["data"]["uid"]

        hx = "0123456789abcdef"
        device_id = (
            "02-" + "".join(random.choice(hx) for _ in range(8)) + "-" +
            "".join(random.choice(hx) for _ in range(4)) + "-" +
            "".join(random.choice(hx) for _ in range(4)) + "-" +
            "".join(random.choice(hx) for _ in range(4)) + "-" +
            "".join(random.choice(hx) for _ in range(12))
        )
        tok_payload = (
            '{"client_id":100067,"client_secret":"%s","client_type":2,'
            '"device_id":"%s","password":"%s","response_type":"token","uid":%s}'
        ) % (_J_API_KEY, device_id, password, uid)
        th = dict(h)
        th["Authorization"] = f"Signature {_j_sign(tok_payload)}"
        th["Cookie"] = random.choice(_J_COOKIE_POOL)
        r = session.post(f"{_J_API_BASE}/api/v2/oauth/guest/token:grant",
                         headers=th, data=tok_payload, timeout=15, verify=False)
        if r.status_code != 200: return None
        j = r.json()
        if j.get("code") != 0: return None
        access_token = j["data"]["access_token"]
        open_id = j["data"]["open_id"]

        proto = _j_build({
            1: name, 2: access_token, 3: open_id,
            5: 102000007, 6: 4, 7: 1, 13: 1,
            14: _j_field14(open_id), 15: lang, 16: 1, 22: _J_FIELD_22,
        })
        enc_major = _j_encrypt(proto.hex())
        mh = dict(_J_MAJOR_HEADERS)
        mh["Host"] = "loginbp.ppmainecoonghj.com"
        mh["User-Agent"] = _j_ua()
        mh["Content-Type"] = "application/octet-stream"
        mh["Authorization"] = f"Bearer {access_token}"
        r = session.post(f"{_J_MAJOR_BASE}/MajorRegister",
                         headers=mh, data=enc_major, timeout=15, verify=False)
        if r.status_code != 200: return None

        enc_login = _j_major_login_proto(open_id, access_token, lang, region)
        r = session.post(f"{_J_MAJOR_BASE}/MajorLogin",
                         headers=mh, data=enc_login, timeout=15, verify=False)
        if r.status_code != 200 or not r.content or len(r.content) < 20:
            return None
        body = r.content

        best = None; best_score = -1; best_off = 0
        for off in [0, 64, 48, 32, 80, 16, 128, 8]:
            if off >= len(body): continue
            cand = _j_decode_pb(body[off:])
            if not cand: continue
            score = len(cand) + (100 if "8" in cand else 0) + (50 if "10" in cand else 0)
            if score > best_score:
                best, best_score, best_off = cand, score, off
            if "8" in cand and "10" in cand: break
        if not best: return None

        jwt_val = best.get("8", {}).get("data") if "8" in best else None
        if isinstance(jwt_val, bytes):
            jwt_val = jwt_val.decode("utf-8", errors="ignore")
        if not jwt_val:
            m = re.search(rb"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", body)
            if m: jwt_val = m.group(0).decode("utf-8", errors="ignore")
        if not jwt_val: return None

        acc_id_v = best.get("1", {}).get("data") if "1" in best else None
        server_url_v = best.get("10", {}).get("data") if "10" in best else None
        server_time_v = best.get("21", {}).get("data") if "21" in best else None
        if isinstance(server_url_v, bytes):
            server_url_v = server_url_v.decode("utf-8", errors="ignore")
        if not acc_id_v:
            try:
                pb = jwt_val.split(".")[1]
                dj = json.loads(base64.urlsafe_b64decode(pb + "=" * (-len(pb) % 4)))
                acc_id_v = dj.get("account_id") or dj.get("external_id") or dj.get("uid")
            except Exception: pass
        if not acc_id_v: return None

        ak, iv = _j_extract_key_iv(body, best_off)
        surl = str(server_url_v) if server_url_v else _J_CLIENT_BASE
        if not surl.startswith(("http://", "https://")): surl = "https://" + surl
        surl = surl.rstrip("/")

        level, exp, likes = 2, 48, 0
        func_addrs = "202.81.106.94:39699"
        info_addrs = "202.81.106.13:39801"
        try:
            ld_proto = _j_major_login_proto(open_id, access_token, lang, region)
            ld_headers = dict(mh)
            ld_headers["Host"] = surl.replace("https://", "").replace("http://", "").split("/")[0]
            ld_headers["Authorization"] = f"Bearer {jwt_val}"
            r2 = session.post(f"{surl}/GetLoginData",
                              headers=ld_headers, data=ld_proto, timeout=12, verify=False)
            if r2.status_code == 200 and r2.content and len(r2.content) > 10:
                for off in [0, 64, 48, 32, 80, 16]:
                    if off >= len(r2.content): continue
                    ld = _j_decode_pb(r2.content[off:])
                    if ld and len(ld) >= 3:
                        def _gf(k, d=None):
                            v = ld.get(str(k))
                            return v["data"] if isinstance(v, dict) and "data" in v else d
                        lv = _gf(6); ex = _gf(7); lk = _gf(8)
                        fa = _gf(14); ia = _gf(32)
                        if lv: level = int(lv)
                        if ex: exp = int(ex)
                        if lk: likes = int(lk)
                        if fa: func_addrs = str(fa)
                        if ia: info_addrs = str(ia)
                        break
        except Exception: pass

        return {
            "uid": int(uid),
            "password": password,
            "account_id": str(acc_id_v),
            "name": name,
            "region": region,
            "jwt_token": jwt_val,
            "server_url": surl,
            "functional_addrs": func_addrs,
            "informational_addrs": info_addrs,
            "access_token": access_token,
            "aes_ak": ak.hex() if isinstance(ak, (bytes, bytearray)) else "",
            "iv_i": iv.hex() if isinstance(iv, (bytes, bytearray)) else "",
            "server_time": int(server_time_v) if (server_time_v and str(server_time_v).isdigit()) else int(time.time()),
            "level": level, "exp": exp, "likes": likes,
            "date_created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    except Exception:
        return None
    finally:
        _j_release_session(session)


# ───────────────────── PUBLIC API: AccountGenerator ─────────────────────
class AccountGenerator:
    @staticmethod
    def generate_batch(count=4, region="BD", prefix="ARIYAN",
                       active_mode=True, callback=None,
                       clan_id=None, bio=None,
                       owner_username="", group_id="",
                       workers=None, max_attempts=0,
                       **kwargs):
        reg, lang = _J_REGIONS.get(str(region or "BD").upper(), ("BD", "bn"))
        count = max(1, int(count or 4))

        def _cb(msg):
            if callback:
                try: callback(msg)
                except Exception: pass

        _cb(f"[GEN] Starting {count} accounts (region={reg})...")

        results = [None] * count
        t_start = time.time()
        cycle = 1

        def _slot(idx):
            return idx, _j_register_one(reg, lang)

        with ThreadPoolExecutor(max_workers=count) as ex:
            futures = [ex.submit(_slot, i) for i in range(count)]
            for fut in as_completed(futures):
                try: idx, acc = fut.result()
                except Exception: continue
                if acc:
                    results[idx] = acc
                    _cb(f"[GEN] Account {idx+1}/{count} created | UID: {acc['uid']} | Name: {acc['name']}")
                else:
                    _cb(f"[GEN] Account {idx+1}/{count} failed — will retry")

        missing = [i for i, a in enumerate(results) if a is None]
        retry = 0
        CYCLE_SECONDS = 240

        while missing:
            if max_attempts > 0 and retry >= max_attempts:
                _cb(f"[GEN] max_attempts={max_attempts} reached"); break

            if time.time() - t_start > CYCLE_SECONDS * cycle:
                cycle += 1
                _cb(f"[GEN] Cycle {cycle} — still need {len(missing)} account(s)")

            retry += 1
            _cb(f"[GEN] Retry #{retry}: {len(missing)} account(s) needed")
            time.sleep(0.5)

            with ThreadPoolExecutor(max_workers=len(missing)) as ex:
                futures = [ex.submit(_slot, i) for i in missing]
                for fut in as_completed(futures):
                    try: idx, acc = fut.result()
                    except Exception: continue
                    if acc:
                        results[idx] = acc
                        _cb(f"[GEN] Account {idx+1}/{count} created | UID: {acc['uid']} | Name: {acc['name']}")

            missing = [i for i, a in enumerate(results) if a is None]

        final = [a for a in results if a is not None]
        _cb(f"[GEN] Done: {len(final)}/{count} accounts created in {time.time()-t_start:.1f}s")
        return final


# ───────────────────── PUBLIC API: build_login_and_data_payloads ─────────────────────
def build_login_and_data_payloads(access_token, open_id, platform=4, version=None,
                                  lang_code="en", region="BD",
                                  client_ip=None, device_id=None):
    """
    app.py-তে import করা হয়। main.py-এর `_j_major_login_proto()` কল করে
    (major_payload, login_payload) রিটার্ন করে।
    """
    reg = str(region or "BD").upper()
    lang = lang_code or _J_REGIONS.get(reg, ("BD", "bn"))[1]
    major_payload = _j_major_login_proto(open_id, access_token, lang, reg)
    login_payload = _j_major_login_proto(open_id, access_token, lang, reg)
    return major_payload, login_payload
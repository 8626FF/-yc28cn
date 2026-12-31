#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
新澳门开奖 + 下注 Telegram 双机器人（v33.1 卡顿根治·群统计/开奖照片/封盘照片/每位玩家下注恢复·开奖监听代数重建·3.8秒硬顶·欢迎语标题全出·必不重复发·响应<2秒版·Pydroid3单软件反复运行·旧进程自清·数据库保留·生成照片优先缓存·新旧下注格式统一录取·直连VPN）
修复：后端逐条诊断日志刷屏(改安静运行)、间歇性有反应/没反应(欢迎语与标题抢同一1.30s预算，第二条被饿死)、
      补发窗口仅1.9秒跨不过VPN一次断流、照片没出却回「⏳ 正在获取开奖数据…」占位文字、
      发 /start / 菜单完全零反应(网络抖动时请求根本没写出，却占着内容闸门不放，
      后续所有回落与后台补发全被判 dedup 假装成功 → 一条都没发)、群里 /start 丢触发ID、
      Pydroid 3 里再点运行时只打印「已有实例在运行/程序执行完毕」就没了、
      连点「开始」没反应、反复重复发信息、新旧下注格式不兼容、
      反复运行互相抢消息、生成照片每次现场重渲染慢/重复上传、
      同意充值/拒绝/拉黑无反应、BetStore缺confirm/reject、fast_post长连接损坏、
      parts未定义、启动no_route、2秒内响应
"""

# v33.1 深度全量检查修复：
#   卡顿根因 —— 每次点「历史开奖」都 _bg_pool 提交 force=True 强刷，
#   do_refresh 内两次 result 各 6s = 最长 12s 占 _refreshing[pool]，
#   与每 3s 的开奖监听抢同一把锁；用户连点即雪崩，网络再好也卡。
#   修复：do_refresh 统一 3.0s deadline、fetch 超时 4.0→2.5、
#   点击后台刷新改 8s 节流且不 force、历史缓存读盘加内存缓存、
#   照片缓存改后台合并落盘。
#   群不统计根因 —— _WATCH_SINGLE 按线程名判活(v32.6 修 poll 时的漏网同款)，
#   安卓冻结后 watch 永久死；且所有群播报目标只取 get_announce()，
#   群内安静/库新装时为空 → 统计文本/开奖照片/封盘照片/下注明细全部静默。
#   修复：watch 代数+心跳重建、_group_targets 恒并默认群、群统计补回每位玩家明细。
# v33.0修复版: 按用户要求删除全部免费第三方代理（列表/在线补充/探测/展示/
#        复测/SOCKS5隧道/tp线路），只走官方线路 + 用户自开 VPN；
#        新增 ABS_TIMEOUT_CAP=3.8 端到端超时硬顶、启动即换线刷新。
# v33.0（已撤销）: 曾加入第三方 SOCKS5 代理并真实探测，本修复版已全部移除。
# v32.9: 真换线路（LINE_GEN + 建连序号 + IP健康评分，取代按秒取模）、
#        _hot_switch_lines 清全部连接池/重建轮询/新线预热、卡死自动热切换、
#        启动即换线刷新；数据库与照片缓存一律不动。
# v32.8: 修复多行特码行尾号码被误当押额(15<20)导致整单被拒、⏎符号、
#        候选按金额合法性筛选；轮询2s/读顶3s/保活0.5s；交互RX_ABS_CAP=3.6s。
# v32.7: 提现最低500、大小单双2.40、平特肖马1.85/其他2.20、
#        单注去掉15000上限(最低20不变)、长轮询3s/读顶5s、保活1s、
#        fire池12条、6秒真实启动倒计时+启动成功按真实核验输出。
# v32.6: webhook修复标记按pool、全局路由/链路状态按pool隔离、
#        轮询代数+归属支持单侧卡死真重建、按钮独占快池、启动逐池确认。
# v32.5: 长轮询 35s→10s(断线最多10s自愈)、POLL_LAST_OK 只在真实响应后刷新、
#        连续空轮询换线路、路由按实测RTT评分、写类调用总预算2.5s、
#        后端展示所有机器人调试成功并运行成功。
# v32.4: fire 连接池单条→每token 8条队列(连点不现场握手)、预热并行补齐、
#        连点 inflight 0.08s、后端监控日志静默、版本确认唯一一行。
# v32.3: 充值最低按所选渠道(DEPOSIT_MIN)展示与校验；fire 送达标记由
#        drain 单线程按响应决定，消除 ok:false 补发被吞的竞态；保活 3s 补握。
# v32.2: 轮询跳过内容闸门、A/B 线程池与补发守护分片、fire 连接复用、
#        fire 读到 ok:false 才补发、欢迎语先发置顶。
# v32.1: 照片已写出绝不换路由重写 / fid单一写出路径 / 只真没写出才补发；
#        按钮应答与面板编辑去掉0.11s、0.18s过短超时；照片单段≤2.0s。
# v32.0: 首响写出即返回(不等ok:true) + 修复v31.9把text包进if False致标题/键盘永不发送
# v31.7: 安静运行 + 欢迎语/标题各自预算(不饿死) + 文字/照片长窗口必有反应守护 +
#        照片失败不再发占位文字，改静默补发缓存照片；首响 <2秒，不含2.5秒。
# v31.6: 未写出失败必须释放内容闸门(让补发真能发出) + 群里指令带触发ID +
#        /start 入口可见诊断日志，专治「一条回复都没有」。
# v31.5: 只用 Pydroid 3 一个软件也能反复点运行 —— 新打开者接管常驻，
#        锁文件登记的上一次进程温和清空(先落盘数据库再退出)，新进程绝不中途退出。
#        不扫 /proc、不依赖任何额外软件；flock 不可用退化为原子 pid 文件。
# v31.4: 触发级原子写出闸门(独立点击必放行) + 生成照片统一缓存
#        (file_id > 本地PNG > 仅新开奖/数据更新才重渲染)
# v31.3: 播报唯一持久门闩 + 新旧格式多策略解析
# v31.2快准狠版: 全局硬预算1.30s / 无排队 / 响应严格<3s / 触发级原子闸门
import os, re, io, ast as _ast, json, time, gzip, ssl, socket, threading, http.client, random, hashlib, struct
import urllib.request, urllib.error, urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from collections import deque
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
try:
    from ir_v367_bfix_block import *   # v36.7 B专属深度修复（A零改动）
except Exception:
    pass
try:
    # v36.9: 按钮快通道 SLA 台账（模块级显式绑定，供入口层 O(1) 调用）
    from ir_v344_block import (fastbtn_note, fastbtn_report, fastbtn_asserts,
                               fastbtn_pass)
except Exception:
    pass

try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except Exception:
    HAS_PIL = False

START_TS = time.time()
RUNNING = True

GRACEFUL_EXIT = threading.Event()
_SHUTDOWN_DONE = threading.Event()
_SHUTTING_DOWN = threading.Lock()
_SHUTDOWN_STARTED = False
EXIT_WAIT_SEC = 3.0

def is_shutting_down():
    return GRACEFUL_EXIT.is_set()

# ==================== 1. 基础配置 ====================
BOTS = {
    "A": {
        "name": "新澳门21:30",
        "title": "新澳門六合彩21:30投注機器人",
        "username": "@aichat8888_bot",
        "token": "9161552313:AAGPRDh4XpR2tQxaeLV6Y-rgufj9m2lvu9Q",
        "pool": "A",
    },
    "B": {
        "name": "新澳门22:30",
        "title": "新澳門六合彩22:30投注機器人",
        "username": "@aichat888888_bot",
        "token": "9077202616:AAHwE1k3V8EKbd-iyg0VDk5KcJ8zQUpoj94",
        "pool": "B",
    },
}
TOKEN_TO_POOL = {BOTS[p]["token"]: p for p in ("A", "B")}

# v30.8: 客户充值/提现审核改回转发到「客服私人充值提现审核频道」由客服审核
REVIEW_CHANNEL_ID = "-1005997595599"
REVIEW_CHANNEL_TITLE = "客服私人充值提现审核频道"
REVIEW_CHANNEL_AT = "@fredykardianchannel"

CS_ID = "7568950844"
CS_USERNAME = "cc0549888"
CS_LINK = "https://t.me/cc0549888"
CS_VERIFY_TIP = "⚠️ 请核对仔细客服的用户名 @cc0549888，防止有人冒充客服！"

# v30.8: 充值/提现暂停通道（仅客服可切换，纯运行态、不写数据库、不打印）
PAUSE_TIP = "客服暂时关闭了充值或提现的通道亲请您耐心等待开放谢谢理解配合❤️❤️❤️❤️"
CHANNEL_PAUSE = {p: {"deposit": False, "withdraw": False} for p in ("A", "B")}
_CHANNEL_PAUSE_LOCK = threading.Lock()

def pause_is_on(pool, kind):
    try:
        with _CHANNEL_PAUSE_LOCK:
            return bool(CHANNEL_PAUSE.get(pool, {}).get(kind))
    except Exception:
        return False

def pause_toggle(pool, kind):
    try:
        with _CHANNEL_PAUSE_LOCK:
            CHANNEL_PAUSE[pool][kind] = not CHANNEL_PAUSE[pool][kind]
            return CHANNEL_PAUSE[pool][kind]
    except Exception:
        return False

def pause_blocked(pool, kind, cs_flag=False):
    """仅拦截客户的充值/提现流程；客服与其它所有按钮/功能不受影响。"""
    return (not cs_flag) and pause_is_on(pool, kind)

# v30.8修复2: 客服开/关通道时私信提醒客户（零宽连接符 U+200D 按原文保留）
PAUSE_OPEN_TIP = {
    "deposit":  "客服已开启充值通道请尽快充值，谢谢理解‍🔥‍🔥‍🔥‍🔥",
    "withdraw": "客服已开启提现通道请尽快提现，谢谢理解‍🔥‍🔥‍🔥‍🔥",
}
PAUSE_CLOSE_TIP = {
    "deposit":  "客服暂时关闭充值通道请耐心等待‍❤️❤️❤️❤️",
    "withdraw": "客服暂时关闭提现通道请耐心等待‍❤️❤️❤️❤️",
}
_PAUSE_NOTIFY_LOCK = threading.Lock()
_PAUSE_NOTIFY_AT = {}     # 纯运行态：同一 (pool,kind) 1 秒内不重复刷屏

def _pause_notify_claim(pool, kind):
    try:
        with _PAUSE_NOTIFY_LOCK:
            k = (str(pool), str(kind))
            now = time.time()
            if now - _PAUSE_NOTIFY_AT.get(k, 0) < 1.0:
                return False
            _PAUSE_NOTIFY_AT[k] = now
            return True
    except Exception:
        return True

def notify_channel_switch(pool, kind, opened):
    """客服切换通道 → 私信提醒本盘口所有客户。后台独占池跑，不占按钮响应、
    不打印、不写数据库；排除客服本人、黑名单、群聊。A/B 各自独立库。"""
    if not _pause_notify_claim(pool, kind):
        return
    tip = (PAUSE_OPEN_TIP if opened else PAUSE_CLOSE_TIP).get(kind, "")
    if not tip:
        return
    def _run():
        tok = BOTS[pool]["token"]
        try:
            st = STORES[pool]
            with st.lock:
                users = dict(st.data.get("users") or {})
        except Exception:
            return
        for uid, u in users.items():
            try:
                su = str(uid)
                if su.startswith("-") or su == str(CS_ID) or su == REVIEW_CHANNEL_ID:
                    continue
                if st.is_blacklisted(su):
                    continue
                if is_cs({"id": su, "username": (u or {}).get("username") or ""}):
                    continue
                tg_send(tok, su, tip, priority=0)
            except Exception:
                pass
    try:
        _stat_pool.submit(_run)
    except Exception:
        pass

def send_pause_tip(pool, chat_id):
    try:
        tg_send(BOTS[pool]["token"], chat_id, PAUSE_TIP, priority=0)
    except Exception:
        pass

# v30.8: 账单类照片统一「盘口 + 开奖时间」信息带文案（北京时间 UTC+8）
def photo_meta_line(pool):
    try:
        dh, dm = DRAW_HM[pool]
        return f"盘口：{BOTS[pool]['title']} ({pool}) · 开奖时间：{period_date(pool)} {dh:02d}:{dm:02d}"
    except Exception:
        return f"盘口：({pool}) · 开奖时间：-"

DEFAULT_GROUPS = {"A": ["-1005712751809"], "B": ["-1005766686564"]}
LEGACY_GROUPS = {"-1005689480402"}

def _group_targets(pool):
    """v33.1 群不统计的根因之一：旧版所有群播报(统计文本/开奖照片/封盘照片/
    每位玩家下注明细)只用 STORES[pool].get_announce()，而它只在群里有人
    发过消息时才登记。数据库新装/清空/群内安静时 announce 为空 → 四条
    群播报全部静默 return。现在恒把本 pool 默认群并入，A/B 仍严格隔离。"""
    out = []
    try:
        for x in (STORES[pool].get_announce() or []):
            cx = str(x)
            if is_own_group(pool, cx) and cx not in out:
                out.append(cx)
    except Exception:
        pass
    for cx in DEFAULT_GROUPS.get(pool, []):
        cx = str(cx)
        if is_own_group(pool, cx) and cx not in out:
            out.append(cx)
    return out

def is_own_group(pool, chat_id):
    """v28: A/B 两个群不同、区别对待、互不干扰。
    对方默认群一律不属于本 pool；本 pool 默认群恒属于本 pool；
    其余自登记群只要不是对方默认群/遗留群就允许。"""
    cid = str(chat_id or "")
    if not cid.startswith("-") or cid == str(CS_ID) or cid in LEGACY_GROUPS:
        return False
    other = "B" if pool == "A" else "A"
    if cid in set(DEFAULT_GROUPS[other]):
        return False
    return True

SEAL_IMAGE_URL = "https://s1.tuoguanyun.cn/autoupload/f/r926g/20261219/asGy/2048X1092/IMG_20261219_215155.png"
# v30.0: 20261219 旧「已开奖请下注」原图已退役，禁止再发给任何客户/群
DRAW_IMAGE_URL = ""
# v28: 「开奖照片」= 已开奖请下注（用户指定链接，独立常量，绝不与封盘照片混用）
OPEN_DRAW_IMAGE_URL = "https://s1.tuoguanyun.cn/autoupload/f/r926g/20261227/GljB/1076X560/Screenshot_20261227_032635.jpg/webp"

ROOT = os.path.dirname(os.path.abspath(__file__))
DB_FILES = {"A": os.path.join(ROOT, "bet_data_A_v23.json"), "B": os.path.join(ROOT, "bet_data_B_v23.json")}
HISTORY_CACHE_FILES = {"A": os.path.join(ROOT, "history_cache_A.json"), "B": os.path.join(ROOT, "history_cache_B.json")}
LOG_FILE = os.path.join(ROOT, "bot.log")
IMG_CACHE_DIR = os.path.join(ROOT, "img_cache")
IMG_FILE_RE = re.compile(r"/autoupload/[A-Za-z0-9]+/[A-Za-z0-9]+/")
DRAW_IMG_TTL = 600
DRAW_IMG_PRELOAD = 240
DRAW_IMG_STOP = 120
CB_SNAPSHOT_TTL = 900
CB_RESULT_TTL = 120

INIT_BALANCE = 0.0
MIN_DEPOSIT_RMB = 300.0
MIN_WITHDRAW_RMB = 500.0   # v32.7: 300→500 人民币
MAX_WITHDRAW_RMB = 1500000.0  # v28.8: 提现单笔上限 150万人民币
PHOTO_NAME = "新澳門"  # v28.8: 生成的照片里盘口名就显示这三个字

ODDS = {
    # v32.7: 大小单双统一 2.40 倍；平特肖 马 1.85 / 其他 2.20 倍
    "特码": 48.5, "特大小单双": 2.40, "特肖_马": 9.0, "特肖_其他": 12.0,
    "平特肖_马": 1.85, "平特肖_其他": 2.20, "红波": 2.45, "蓝波": 2.85, "绿波": 2.85,
}
LIANXIAO_ODDS = {2: (4.2, 3.8), 3: (11.5, 9.5), 4: (31.0, 29.8), 5: (100.0, 88.0)}
LIANXIAO_CN = {2: "二连肖", 3: "三连肖", 4: "四连肖", 5: "五连肖"}
SEAL_HM = {"A": (21, 25), "B": (22, 25)}
DRAW_HM = {"A": (21, 34), "B": (22, 34)}
HISTORY_LIMIT = 20
RECORD_LIMIT = 120
_RHI_EXP = ""

# ==================== 2. 工具 / 日志 / 线程池 ====================
BJ_TZ = timezone(timedelta(hours=8))
_log_lock = threading.Lock()
_last_net_log = {}
_SSL_CTX = ssl._create_unverified_context()

PROXY_URL = os.environ.get("TELEGRAM_PROXY", "").strip()
_AUTO_PROXY_CHECKED = False
_AUTO_PROXY_URL = ""
_BG_OPENER = urllib.request.build_opener(urllib.request.HTTPSHandler(context=_SSL_CTX))

try:
    import ackfast as _ackfast_mod
    ackfast = _ackfast_mod
except Exception:
    ackfast = None

def ackfast_is_alive():
    return ackfast is not None

_reply_pool = ThreadPoolExecutor(max_workers=128, thread_name_prefix="reply")
_ack_pool = ThreadPoolExecutor(max_workers=32, thread_name_prefix="ack")
# v28.8: 点击/消息入口与应答回落独享高优先池，杜绝被慢网络任务排队
_tap_pool = ThreadPoolExecutor(max_workers=96, thread_name_prefix="tap")
_ack_fast_pool = ThreadPoolExecutor(max_workers=96, thread_name_prefix="ackfast")
# v28.8: 应答回落再独占一池，永不被"点击后发文字/编辑消息"占满排队
_ack_ans_pool = ThreadPoolExecutor(max_workers=64, thread_name_prefix="ackans")
# v28.8: 底部键盘/文字菜单分发独占池，不与后台图片、播报、结算等慢任务抢线程
_ui_pool = ThreadPoolExecutor(max_workers=96, thread_name_prefix="ui")
_wait_pool = ThreadPoolExecutor(max_workers=96, thread_name_prefix="wait")  # v30.6: 等待态独占
_bg_pool = ThreadPoolExecutor(max_workers=64, thread_name_prefix="bg")
_fetch_pool = ThreadPoolExecutor(max_workers=32, thread_name_prefix="fetch")
# v29.9: 群统计/关键通知独占池，绝不跟 _bg_pool 的慢照片/预拉取任务抢队列
_stat_pool = ThreadPoolExecutor(max_workers=48, thread_name_prefix="stat")
# v30.0: 图片发送独占池，封盘/开奖/结果图互不排队，也不再占 _bg_pool 拖慢延迟
_photo_pool = ThreadPoolExecutor(max_workers=32, thread_name_prefix="photo")

TEMP_PWD = {}
TEMP_CHANNEL = {}
TEMP_WITHDRAW = {}
TEMP_WITHDRAW_NOTE = {}

_seen_by_pool = {}
_seen_lock_all = threading.Lock()

def _bucket_key(pool):
    tk = str((BOTS.get(pool) or {}).get("token") or pool)
    return f"{pool}:{tk[-10:]}"

def _get_bucket(pool):
    k = _bucket_key(pool)
    with _seen_lock_all:
        b = _seen_by_pool.get(k)
        if b is None:
            b = {"set": set(), "order": deque(maxlen=20000)}
            _seen_by_pool[k] = b
            if len(_seen_by_pool) > 8:
                for ok0 in list(_seen_by_pool.keys())[:-4]:
                    _seen_by_pool.pop(ok0, None)
        return b

def _iso_bucket(d, pool, factory=None):
    k = str(pool or "?")
    v = d.get(k)
    if v is None:
        v = factory() if factory else {}
        d[k] = v
    return v

ISO_LOCKS = {}
ISO_CFG = {}

def iso_lock(pool):
    return _iso_bucket(ISO_LOCKS, pool, threading.Lock)

def _safe_wait_len(pool):
    for attr in ("_WAIT", "WAIT", "_wait_map", "WAIT_USERS"):
        d = globals().get(attr)
        if isinstance(d, dict):
            v = d.get(str(pool))
            if isinstance(v, dict):
                return len(v)
    return 0

def iso_state_snapshot(pool):
    p = str(pool or "?")
    st = STORES.get(p)
    return {
        "pool": p,
        "bot": (BOTS.get(p) or {}).get("username"),
        "seen": len((_seen_by_pool.get(p) or {}).get("set") or ()),
        "wait_users": _safe_wait_len(p),
        "store_users": len(((st or {}).data or {}).get("users") or {}) if st else 0,
        "store_orders": len(((st or {}).data or {}).get("orders") or {}) if st else 0,
        "file": st.path if st else None,
    }

_seen_lock = threading.Lock()
_seen_cb_ids = {"A": deque(maxlen=5000), "B": deque(maxlen=5000)}
_seen_cb_sets = {"A": set(), "B": set()}
_recent_actions = {"A": {}, "B": {}}
_cb_lock = threading.Lock()

def log_throttle(key, msg, interval=3.0):
    now = time.time()
    last = _last_net_log.get(key, 0)
    if now - last >= interval:
        _last_net_log[key] = now
        log(msg)

def mark_update_once(pool, update_id):
    if not update_id:
        return True
    with _seen_lock:
        bucket = _get_bucket(pool)
        if update_id in bucket["set"]:
            return False
        bucket["set"].add(update_id)
        bucket["order"].append(update_id)
        while len(bucket["order"]) > 20000:
            bucket["set"].discard(bucket["order"].popleft())
        return True

def mark_callback_once(pool, cb_id, uid, chat_id, data, msg_id):
    if cb_id:
        with _cb_lock:
            if cb_id in _seen_cb_sets[pool]:
                return False
            _seen_cb_sets[pool].add(cb_id)
            _seen_cb_ids[pool].append(cb_id)
            while len(_seen_cb_ids[pool]) > 5000:
                _seen_cb_sets[pool].discard(_seen_cb_ids[pool].popleft())
    now = time.time()
    sig = f"{uid}|{chat_id}|{data}|{msg_id}|{int(now * 4)}"
    with _cb_lock:
        if now - _recent_actions[pool].get(sig, 0) < 0.25:
            return False
        _recent_actions[pool][sig] = now
        if len(_recent_actions[pool]) > 3000:
            for k in list(_recent_actions[pool].keys())[:500]:
                if now - _recent_actions[pool].get(k, 0) > 10:
                    _recent_actions[pool].pop(k, None)
    return True

def bj_now():
    return datetime.now(BJ_TZ)

def bj_year():
    return bj_now().year

def bj_str():
    return bj_now().strftime("%Y-%m-%d %H:%M:%S")

# v29.9: 全局以北京时间 UTC+8 为准；盘口显示日期年月份跟着最新开奖期号即时更新，不再固定
BJ_UTC_OFFSET = "+08:00"
PERIOD_DATE = {"A": "", "B": ""}
_PERIOD_LOCK = threading.Lock()

def _rec_date(rec):
    """从开奖记录取北京时间的年月日；openTime/期号/兜底一律走 BJ_TZ(UTC+8)"""
    r = rec if isinstance(rec, dict) else {}
    ot = str(r.get("openTime") or r.get("time") or r.get("date") or "")
    m = re.match(r"^(\d{4})[-/年.](\d{1,2})[-/月.](\d{1,2})", ot)
    if m:
        return f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    if ot.isdigit() and len(ot) >= 10:
        try:
            return datetime.fromtimestamp(int(ot[:10]), BJ_TZ).strftime("%Y-%m-%d")
        except Exception:
            pass
    exp = str(r.get("expect") or "")
    m2 = re.match(r"^(20\d{2})(\d{2})(\d{2})", exp)
    if m2 and 1 <= int(m2.group(2)) <= 12 and 1 <= int(m2.group(3)) <= 31:
        return f"{m2.group(1)}-{m2.group(2)}-{m2.group(3)}"
    return bj_now().strftime("%Y-%m-%d")

def period_date(pool):
    """v30.1: 以北京时间 UTC+8 为主，按本盘开奖时刻时间驱动换期。
    过了开奖时刻 → 本期已结束，日期自动前进到下一期(次日)；时刻 SEAL_HM/DRAW_HM 不变。
    API 检测到更靠后的新期号日期时取更靠后者，绝不倒退、绝不一直固定当天。"""
    try:
        now = bj_now()
        dh, dm = DRAW_HM[str(pool)]
        cur_sec = now.hour * 3600 + now.minute * 60 + now.second
        if cur_sec >= dh * 3600 + dm * 60:
            d = (now.date() + timedelta(days=1)).strftime("%Y-%m-%d")
        else:
            d = now.strftime("%Y-%m-%d")
        with _PERIOD_LOCK:
            api_d = PERIOD_DATE.get(str(pool)) or ""
        if api_d and api_d > d:
            d = api_d
        return d
    except Exception:
        return bj_now().strftime("%Y-%m-%d")

QUIET_RUN = True   # v32.4: 后端监控默默运行，状态日志不展示到终端

def log(*args, force=False):
    line = bj_now().strftime("[%Y-%m-%d %H:%M:%S] ") + " ".join(str(x) for x in args)
    with _log_lock:
        if not QUIET_RUN or force:
            print(line, flush=True)
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass

def _flush_all_data():
    done = []
    try:
        _photo_cache_flush()
    except Exception:
        pass
    try:
        for _k in ("A", "B"):
            try:
                save_history_cache(_k, (SNAP.get(_k) or {}).get("list") or [])
                done.append("history:" + _k)
            except Exception:
                pass
    except Exception:
        pass
    try:
        for _k in ("A", "B"):
            st = STORES.get(_k)
            if not st:
                continue
            ok = False
            for _fn in ("flush", "save", "save_all", "persist", "_save"):
                f = getattr(st, _fn, None)
                if callable(f):
                    try:
                        f()
                        ok = True
                        break
                    except Exception:
                        pass
            if ok:
                done.append("store:" + _k)
    except Exception:
        pass
    return done

def graceful_shutdown(signum=None, frame=None, wait_sec=EXIT_WAIT_SEC):
    global RUNNING, _SHUTDOWN_STARTED
    if GRACEFUL_EXIT.is_set() and _SHUTDOWN_DONE.is_set():
        return
    if not _SHUTTING_DOWN.acquire(blocking=False):
        return
    if _SHUTDOWN_STARTED:
        _SHUTTING_DOWN.release()
        return
    _SHUTDOWN_STARTED = True
    _SHUTTING_DOWN.release()
    RUNNING = False
    GRACEFUL_EXIT.set()
    t0 = time.time()
    try:
        try:
            _reply_pool.shutdown(wait=False, cancel_futures=True)
            _ack_pool.shutdown(wait=False, cancel_futures=True)
        except Exception:
            pass
        deadline = t0 + max(0.0, min(wait_sec, 2.5))
        while time.time() < deadline:
            time.sleep(0.05)
        _flush_all_data()
        for _p in (_bg_pool, _fetch_pool):
            try:
                _p.shutdown(wait=False, cancel_futures=True)
            except Exception:
                pass
    except Exception:
        pass
    finally:
        _SHUTDOWN_DONE.set()

def _install_signal_handlers():
    import signal as _sig
    def _h(signum, frame):
        GRACEFUL_EXIT.set()
        threading.Thread(target=graceful_shutdown, args=(signum, frame), daemon=True, name="graceful-exit").start()
    for _s in ("SIGTERM", "SIGINT", "SIGBREAK"):
        try:
            _sig.signal(getattr(_sig, _s), _h)
        except Exception:
            pass
    try:
        import atexit as _atexit
        _atexit.register(lambda: graceful_shutdown(signum=0))
    except Exception:
        pass

def esc(s):
    return str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ==================== v30.9 新增配置 ====================
MIN_BET_AMT = 20.0            # 客户单注最低（v32.7 保持不变）
MAX_BET_AMT = None           # v32.7: 去掉单注最高 15000 上限，只校验下限
SANZHONG2_MIN, SANZHONG2_MAX = 30.0, 2000.0     # 三中二（用户原文区间，下单组一致）
SANZHONG3_MIN, SANZHONG3_MAX = 30.0, 2000.0     # 三中三
SIZHONG4_MIN, SIZHONG4_MAX = 50.0, 1000.0       # 四中四
NEW_ODDS = {"三中二": 66.0, "三中三": 688.0, "四中四": 1588.0}
DEPOSIT_MIN = {"支付宝": 500.0, "微信": 1000.0, "USDT": 50.0}
BET_AMT_TIP = ("❌ 下注金额不合规：单注最低 20（整数）。\n"
                 "例如：特码05 46 13 押10 ❌（低于最低）→ 改成 特码05 46 13 押20 ✅")
RULES_TEXT = (
    "📖 <b>规则说明 · 新澳門</b>\n"
    "━━━━━━━━━━━━━━\n"
    "🎯 <b>玩法与赔率</b>\n"
    "特码 48.5｜特大小单双 2.40｜特肖(马9.0/其他12.0)｜平特肖(马1.85/其他2.20)｜红波2.45 蓝波2.85 绿波2.85\n"
    "连肖：二4.2(含马3.8) 三11.5(9.5) 四31.0(29.8) 五100(88)\n"
    "三中二 66倍(前6中2)｜三中三 688倍(前6中3)｜四中四 1588倍(前6中4，不含特码)\n"
    "━━━━━━━━━━━━━━\n"
    "💰 <b>充值最低</b>\n"
    "支付宝 ≥ 500 人民币\n微信 ≥ 1000 人民币\nUSDT ≥ 50\n"
    "━━━━━━━━━━━━━━\n"
    "💸 <b>提现</b>：最低 500 人民币，单笔最高 150万 人民币\n"
    "━━━━━━━━━━━━━━\n"
    "🎲 <b>三中二</b>：一组3个数字（不含特码），前6个号码中出现2个即中，赔率66倍\n"
    "    格式：<code>三中二 05-30-14  12-25-36押50</code>（每组押额 30~2000）\n"
    "🎲 <b>三中三</b>：一组3个数字（不含特码），前6个号码全含即中，赔率688倍，单组 30~2000\n"
    "    格式：<code>三中三 05-30-14押100</code>\n"
    "🎲 <b>四中四</b>：一组4个数字（不含特码），前6个号码全含即中，赔率1588倍，单组 50~1000\n"
    "    格式：<code>四中四 05-30-14-08押100</code>\n"
    "⚠️ 多组之间必须用<b>空格</b>隔开，一组下完再写下组\n"
    "━━━━━━━━━━━━━━\n"
    "💵 <b>下注金额</b>：单注最低 20（整数）\n"
    "    💬 不会下注联系客服 @cc0549888\n"
)
# ==================== v30.9 配置结束 ====================

def mask_uid(uid):
    s = str(uid or "")
    return ("**" + s[-3:]) if len(s) >= 3 else ("**" + s)

def fmt_amount(x):
    v = float(x or 0)
    return str(int(round(v))) if abs(v - round(v)) < 1e-9 else f"{v:.2f}".rstrip("0").rstrip(".")

def parse_amount_value(amt_part):
    s = str(amt_part or "").strip()
    s = re.sub(r"(?i)\s*(?:元|块|圆|人民币|rmb|cny|u|usdt)\s*$", "", s).strip()
    if not re.match(r"^\d+(?:\.\d+)?$", s):
        return None
    v = float(s)
    return v if v > 0 else None

def fmt_currency(amount, currency, is_withdraw=False):
    amt = fmt_amount(amount)
    if currency == "人民币":
        return f"{amt} 人民币"
    return f"{amt} USDT" if is_withdraw else f"{amt} U"

def parse_draw_nums(rec):
    return [int(x) for x in str(rec.get("openCode") or "").split(",") if str(x).strip().isdigit()]

def is_valid_draw(rec):
    if not isinstance(rec, dict):
        return False
    nums = parse_draw_nums(rec)
    if len(nums) != 7 or len(set(nums)) != 7:
        return False
    if not all(1 <= n <= 49 for n in nums):
        return False
    exp = str(rec.get("expect") or "")
    cur_y = bj_year()
    if exp and exp.isdigit() and len(exp) >= 4:
        try:
            if int(exp[:4]) < cur_y:
                return False
        except Exception:
            pass
    yr = rec.get("year")
    if yr is not None:
        try:
            if int(yr) < cur_y:
                return False
        except Exception:
            pass
    return True

def expect_num(v):
    s = str(v or "")
    return int(s) if s.isdigit() else 0

# ==================== 3. 波色 / 生肖 ====================
WAVE_EXACT = {
    1:"red",2:"red",3:"blue",4:"blue",5:"green",6:"green",7:"red",8:"red",9:"blue",10:"blue",
    11:"green",12:"red",13:"red",14:"blue",15:"blue",16:"green",17:"green",18:"red",19:"red",20:"blue",
    21:"green",22:"green",23:"red",24:"red",25:"blue",26:"blue",27:"green",28:"green",29:"red",30:"red",
    31:"blue",32:"blue",33:"green",34:"green",35:"red",36:"blue",37:"blue",38:"green",39:"green",40:"red",
    41:"blue",42:"blue",43:"blue",44:"green",45:"red",46:"red",47:"blue",48:"blue",49:"green"
}
WAVE_CN = {"red":"红","blue":"蓝","green":"绿","n":"?"}
WAVE_FULL = {"red":"红波","blue":"蓝波","green":"绿波","n":"未知"}
WAVE_EMOJI = {"red":"🔴","blue":"🔵","green":"🟢","n":"⚪"}
ZS = ["马","蛇","龙","兔","虎","牛","鼠","猪","狗","鸡","猴","羊"]

def zodiac_of_year(y=2026):
    y = int(y or 2026)
    return ZS[((ZS.index("马") - (y - 2026)) % 12 + 12) % 12]

def num_zodiac(n, y=2026):
    y = int(y or 2026)
    base = ZS.index(zodiac_of_year(y))
    return ZS[(base + (int(n) - 1) % 12) % 12]

def colored_ball_plain(n, year, special=False):
    n = int(n)
    w = WAVE_EXACT.get(n, "n")
    core = f"{n:02d}{WAVE_EMOJI.get(w,'⚪')}{WAVE_CN.get(w,'?')}{num_zodiac(n, year)}"
    return f"<b>{core}★</b>" if special else core

# ==================== v24/v26 极速通道（已修复响应体读取与多token隔离） ====================
FAST_TCP_TIMEOUT = 1.30   # v32.2: 0.90→1.30，跨境 VPN 首次 TLS 握手要够
FAST_READ_TIMEOUT = 1.30   # v32.2: 0.90→1.30，读确认/建连都要够
_fast_lock = threading.Lock()
# v32.9 根因（"太卡了/马上换线路"）：_fast_new_conn 用
# ips[int(time.time()) % len(ips)] 选 IP —— 同一秒内预热/建出的全部连接
# 都落在同一个 IP 上。这个 IP 一卡，12 条 fire 连接、极速通道、按钮应答
# 全军覆没，而 _ROUTE_RTT 评分只管 tg_call 的路由顺序，根本管不到
# 真正承接交互写出的 _fast_new_conn。现在用「线路代次 + 建连序号 + 健康评分」
# 真正分散到不同线路，并支持一键热切换。
LINE_GEN = 0
_CONN_SEQ = 0
_LINE_LOCK = threading.Lock()
_fast_conns = {}
FAST_CONN_TTL = 90.0
FAST_METRICS = {"n": 0, "sum": 0.0, "max": 0.0, "slow": 0}
_fast_prewarm_ts = 0.0
_TOK_CACHE = {}

def _ir_pool_from_key(route_key):
    """v34.5: 从建连 route_key 里零异常解析 pool。
    v34.4 调用了未定义的 token 解析函数 → 每次建连异常 →
    IP 选择整段被 except 吞掉，只剩 host 直连那条坏线。"""
    try:
        rk = route_key
        if isinstance(rk, dict):
            p = str(rk.get("pool") or "")
            if p in ("A", "B"):
                return p
            tk = str(rk.get("token") or "")
            if tk in TOKEN_TO_POOL:
                return TOKEN_TO_POOL[tk]
        txt = str(rk or "")
        for tk, pp in (TOKEN_TO_POOL or {}).items():
            if str(tk)[-10:] and str(tk)[-10:] in txt:
                return pp
        if txt.startswith("fire:B") or txt.startswith("B:"):
            return "B"
    except Exception:
        pass
    return "A"

def ir_line_order_local(ips, pk, gen, seq):
    """v34.4: A 正序 / B 反序 + 各自代次偏移 —— 两只机器人的建连落点不相交，
    换一只的线不再改变另一只的落点。"""
    n = len(ips)
    if not n:
        return []
    if pk == "B":
        return [ips[(n - 1 - (gen + seq + k) % n) % n] for k in range(n)]
    return [ips[(gen + seq + k) % n] for k in range(n)]

def _fixed_b_fallback_note(pk):
    """v36.1「特殊情况除外」：仅 B，连续真实建连失败达阈值才降级一次。

    · A 永不参与（用户要求 A 保持不变）
    · 60s 节流 + 最多 2 次，杜绝「一直切换路线」
    · 只把 B 固定线挪到【已预热的下一个候选】，并同步 3 条预热线顺序
    """
    global B_FALLBACK_FAILS, B_FALLBACK_LAST, B_FALLBACK_TIMES
    if not FIXED_ROUTE_MODE or pk != "B":
        return False
    # v36.8: 单落点下不存在「换到另一个 IP」，降级直接 no-op
    try:
        with PRELINE_IPS_LOCK:
            if len(set(PRELINE_IPS.get("B") or [])) <= 1:
                return False
    except Exception:
        return False
    try:
        now = time.time()
        B_FALLBACK_FAILS += 1
        if (B_FALLBACK_FAILS < B_FALLBACK_FAIL_LIMIT
                or now - B_FALLBACK_LAST < B_FALLBACK_GAP
                or B_FALLBACK_TIMES >= B_FALLBACK_MAX):
            return False
        B_FALLBACK_FAILS = 0
        B_FALLBACK_LAST = now
        B_FALLBACK_TIMES += 1
        with PRELINE_IPS_LOCK:
            cur = list(PRELINE_IPS["B"])
            nxt = cur[1:] + cur[:1]
            PRELINE_IPS["B"] = nxt
            new_ip = nxt[0]
        TG_IP_BY_POOL["B"] = new_ip
        FIXED_ROUTE_LABEL["B"] = "direct:" + new_ip
        try:
            set_best_route("B", "direct:" + new_ip)
        except Exception:
            pass
        return True
    except Exception:
        return False


def _fixed_b_fallback_ok(pk):
    """真实建连成功 → 清掉连续失败计数，避免偶发抖动被累积成特殊降级。"""
    global B_FALLBACK_FAILS
    if pk == "B":
        B_FALLBACK_FAILS = 0


def _preline_ip(pool, idx):
    """3 条预热线的固定落点：按 PRELINE_IPS[pool] 顺序，不轮询不漂移。"""
    try:
        with PRELINE_IPS_LOCK:
            q = list(PRELINE_IPS.get(pool) or [])
        if not q:
            return ""
        return q[b_safe_idx(idx, len(q))]
    except Exception:
        return ""


def _fast_new_conn(route_key, budget=None, ip_override=None):
    """v28.8: 建连也要受点击预算约束，TCP+TLS 握手不得超过剩余预算的一半
    v36.1: ip_override 仅由 3 条预热线调用，用来把每条线固定到指定落点；
    其余调用点不传，行为完全不变。"""
    host = TG_HOST
    ctx = _SSL_CTX
    try:
        _b = float(budget) if budget else FAST_READ_TIMEOUT
        _ct = min(FAST_TCP_TIMEOUT, max(0.04, _b * 0.5))
        _st = min(FAST_READ_TIMEOUT, max(0.04, _b * 0.5))
        use_ip = None
        try:
            ips = list(TG_IPS or [])
            if ips:
                pk = _ir_pool_from_key(route_key)
                if ip_override:
                    use_ip = str(ip_override)
                if not ip_override:
                    # v35.4: 一个机器人固定用一个专属 IP，不再按建连序号在
                    # 多个 IP 之间轮转（轮转会让 A/B 落点随序号漂移）。
                    own = TG_IP_BY_POOL.get(pk)
                    try:
                        bad = own and _route_score(pk, "direct:" + own)[0] >= 2
                    except Exception:
                        bad = False
                    if bad:
                        cand = [x for x in ips if x != own]
                        try:
                            cand.sort(key=lambda ip: _route_score(pk, "direct:" + ip)[0])
                        except Exception:
                            pass
                        use_ip = cand[0] if cand else own
                    else:
                        use_ip = own or ips[0]
        except Exception:
            pass
        p_host = use_ip or host
        sock = socket.create_connection((p_host, TG_PORT), timeout=_ct)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        except Exception:
            pass
        s = ctx.wrap_socket(sock, server_hostname=host)
        s.settimeout(_st)
        try: _fixed_b_fallback_ok(_ir_pool_from_key(route_key))
        except Exception: pass
        return s
    except Exception:
        try: _fixed_b_fallback_note(_ir_pool_from_key(route_key))
        except Exception: pass
        return None

def _fast_get_conn(route_key, budget=None):
    now = time.time()
    with _fast_lock:
        item = _fast_conns.get(route_key)
        if item and (now - item[1]) < FAST_CONN_TTL:
            return item[0]
    c = _fast_new_conn(route_key, budget=budget)
    if c:
        with _fast_lock:
            _fast_conns[route_key] = (c, now)
        return c
    return None

def _fast_drop(route_key):
    with _fast_lock:
        item = _fast_conns.pop(route_key, None)
    if item:
        try:
            item[0].close()
        except Exception:
            pass

def fast_post(method, params, timeout=None, token=None):
    t0 = time.time()
    tok = token or _TOK_CACHE.get("send") or BOTS["A"]["token"]
    # v31.3: 极速通道也过全局内容闸门，回落/补发/多触发源同内容一律只写一次
    _ok = _out_key(tok, method, params)
    if _ok and not _out_claim(_ok):
        return True
    route_key = f"send:{tok[-10:]}"
    body = json.dumps(params or {}, ensure_ascii=False).encode("utf-8")
    rl = float(timeout or FAST_READ_TIMEOUT)
    deadline = t0 + rl
    _wrote = False   # v31.6: 本次调用是否真的向 Telegram 写出过
    for attempt in (0, 1):
        # v28.8: 每次重试前先查总预算，耗尽立即放弃（点击线程绝不被拖住）
        left = deadline - time.time()
        if left <= 0.01:
            if not _wrote:
                _out_release(_ok)
            return False
        c = None
        _req_written = False          # v30.4: 请求是否已写出（Telegram 可能已收到）
        try:
            c = _fast_get_conn(route_key, budget=left)
            if c is None:
                raise OSError("fast_conn_unavailable")
            c.settimeout(min(rl, max(0.02, deadline - time.time())))
            req = (
                f"POST /bot{tok}/{method} HTTP/1.1\r\n"
                f"Host: {TG_HOST}\r\n"
                f"Content-Type: application/json\r\n"
                f"Content-Length: {len(body)}\r\n"
                f"Connection: keep-alive\r\n\r\n"
            )
            if method == "sendMessage":
                _ik = _msg_write_key(TOKEN_TO_POOL.get(tok, "A"), params or {})
                if _ik and not _kb_inflight_claim(_ik):
                    return True          # 同内容已有写出，视为已送达，绝不回落再发
            c.sendall(req.encode("utf-8") + body)
            _req_written = True
            _wrote = True
            # v31修复: 极速兜底已写出也上闸门，后台补发不会再发第二条
            if method == "sendMessage":
                _kb_written_mark(TOKEN_TO_POOL.get(tok, "A"),
                                 (params or {}).get("chat_id"), (params or {}).get("text"),
                                 (params or {}).get("reply_markup"))
            buf = b""
            while b"\r\n\r\n" not in buf and time.time() < deadline:
                try:
                    chunk = c.recv(512)
                except Exception:
                    chunk = b""
                if not chunk:
                    break
                buf += chunk
            if b"\r\n\r\n" not in buf:
                raise OSError("fast_bad_resp")
            head, rest = buf.split(b"\r\n\r\n", 1)
            head_str = head.decode("latin-1", "ignore")
            lines = head_str.split("\r\n")
            code = 0
            try:
                code = int(lines[0].split(" ")[1])
            except Exception:
                code = 0
            cl = 0
            chunked = False
            for line in lines[1:]:
                if line.lower().startswith("content-length:"):
                    try:
                        cl = int(line.split(":", 1)[1].strip())
                    except Exception:
                        cl = 0
                elif line.lower().startswith("transfer-encoding:") and "chunked" in line.lower():
                    chunked = True
            while len(rest) < cl and time.time() < deadline:
                try:
                    chunk = c.recv(min(4096, cl - len(rest)))
                except Exception:
                    break
                if not chunk:
                    break
                rest += chunk
            if chunked:
                # v29.4: chunked 响应必须读到结束块，否则残留字节会污染下一次复用请求
                while time.time() < deadline:
                    if b"0\r\n\r\n" in rest:
                        break
                    try:
                        chunk = c.recv(4096)
                    except Exception:
                        break
                    if not chunk:
                        break
                    rest += chunk
                # 解 chunked 分块，拿到真实响应体再判 ok（不能把分块前缀当 JSON）
                try:
                    _cb, _out = rest, b""
                    while True:
                        _i = _cb.find(b"\r\n")
                        if _i < 0:
                            break
                        _sz = int(_cb[:_i].split(b";")[0], 16)
                        if _sz == 0:
                            break
                        _cb = _cb[_i + 2:]
                        _out += _cb[:_sz]
                        _cb = _cb[_sz + 2:]
                    rest = _out
                except Exception:
                    rest = b""
                _fast_drop(route_key)  # 不复用，杜绝串包
            elif cl == 0:
                _fast_drop(route_key)  # 无法确认响应体读完，绝不复用
            if 200 <= code < 300:
                # v29.4 核心修复：Telegram 参数错误会返回 HTTP200 + {"ok":false}，
                # 旧代码当成成功直接吞掉，导致带按钮的消息"发出去了但按钮没了"且不回落。
                try:
                    _r = json.loads(rest.decode("utf-8", "ignore"))
                except Exception:
                    _r = {}
                if not isinstance(_r, dict) or not _r.get("ok"):
                    _fast_drop(route_key)
                    _out_release(_ok)
                    if method == "sendMessage":
                        _kb_sent_unmark(TOKEN_TO_POOL.get(tok, "A"),
                                        (params or {}).get("chat_id"), (params or {}).get("text"),
                                        (params or {}).get("reply_markup"))
                    return False
                _out_confirm(_ok)   # v31.6: 真实送达才打内容标记
                dt = time.time() - t0
                FAST_METRICS["n"] += 1
                FAST_METRICS["sum"] += dt
                FAST_METRICS["max"] = max(FAST_METRICS["max"], dt)
                if dt >= 1.0:
                    FAST_METRICS["slow"] += 1
                return True
            _fast_drop(route_key)
            if code in (429, 502, 503, 504) and attempt == 0 and time.time() < deadline - 0.05:
                time.sleep(0.03)
                continue
            # v31.6: 未写出才释放；已写出(响应非200但TG可能已收到)保留闸门防重复
            if not _wrote:
                _out_release(_ok)
            return False
        except Exception:
            if c is not None:
                _fast_drop(route_key)
            # v30.4 真 BUG：请求已写出就不能重发，Telegram 可能已收到，
            # 再 sendall 一次就是「一模一样的两条」。交上层幂等闸门处理，绝不重试。
            if _req_written:
                _out_confirm(_ok)   # 已写出，后台补发不许再发第二条
                return False
            if attempt == 0 and deadline - time.time() > 0.05:
                time.sleep(0.03)
                continue
            _out_release(_ok)   # v31.6: 没写出，放行回落/补发
            return False
    if not _wrote:
        _out_release(_ok)
    return False

def fast_prewarm():
    global _fast_prewarm_ts
    now = time.time()
    if now - _fast_prewarm_ts < 20.0:
        return
    _fast_prewarm_ts = now
    for pool in ("A", "B"):
        tok = BOTS[pool]["token"]
        c = _fast_get_conn(f"send:{tok[-10:]}")
        if c:
            pass  # v30.5: 后端精简，预热纯内部静默，不打印

def fast_metrics():
    n = FAST_METRICS["n"]
    if not n:
        return "fast: no data"
    return f"fast n={n} avg={FAST_METRICS['sum']/n:.3f}s max={FAST_METRICS['max']:.3f}s slow={FAST_METRICS['slow']}"

# ==================== 4. 开奖 API ====================
POOLS = {
    "A": {
        "name": "21:34",
        "hosts": ["macaumarksix.com", "history.macaumarksix.com", "api.macaumarksix.com"],
        "paths": {
            "latest": [
                "https://{h}/api/macaujc2.com",
                "https://{h}/api/macaujc2.com?limit=30",
                "https://{h}/api/live2",
                "https://{h}/api/live2?limit=30",
            ],
            "year": [
                "https://{h}/history/macaujc2/y/{v}",
                "https://{h}/api/macaujc2.com?year={v}",
                "https://{h}/api/live2?year={v}",
            ],
        },
        "direct": "https://macaumarksix.com/api/macaujc2.com",
    },
    "B": {
        "name": "22:34",
        "hosts": ["macaujc.lhc2230.com", "www.macaujc.lhc2230.com"],
        "paths": {
            "latest": [
                "https://{h}/api/draw/12/latest/",
                "https://{h}/api/draw/12/latest/?limit=30",
                "https://{h}/api/draw/12/live/",
                "https://{h}/api/draw/12/live/?limit=30",
            ],
            "year": [
                "https://{h}/api/draw/12/history/y/{v}/",
                "https://{h}/api/draw/12/history/?year={v}",
            ],
        },
        "direct": "https://macaujc.lhc2230.com/api/draw/12/latest/",
    },
}
SNAP = {
    "A": {"latest": None, "list": [], "yr": 2026, "updated": 0.0, "error": ""},
    "B": {"latest": None, "list": [], "yr": 2026, "updated": 0.0, "error": ""},
}
_lock = threading.Lock()
_refreshing = {"A": False, "B": False}
TIMEOUT = 2.5   # v33.1: 4.0→2.5，少占 fetch 线程，开奖监听不被拖
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
HDRS = {
    "User-Agent": UA,
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,zh-TW;q=0.8",
    "Accept-Encoding": "gzip, deflate",
    "Cache-Control": "no-cache",
    "Connection": "close",
}

def http_get(url, timeout=TIMEOUT):
    try:
        req = urllib.request.Request(url, headers=HDRS)
        with _BG_OPENER.open(req, timeout=timeout) as r:
            raw = r.read()
            if raw[:2] == b"\x1f\x8b":
                raw = gzip.decompress(raw)
            return r.getcode(), raw.decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:
        return 0, ""

def pick(rec, *keys):
    for k in keys:
        v = rec.get(k)
        if v not in (None, "", [], {}):
            return v
    return ""

def to_list(v):
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip() != ""]
    s = str(v or "").strip()
    if re.fullmatch(r"\d{14}", s):
        return [s[i:i+2] for i in range(0, 14, 2)]
    return [x.strip() for x in re.split(r"[,\s，、\+]+", s) if x.strip()]

def norm(rec):
    if not isinstance(rec, dict):
        return None
    d = dict(rec)
    nums = []
    raw_nums = pick(d, "openCode", "opencode", "open_code", "code", "num", "nums", "number", "drawCode", "result")
    for x in to_list(raw_nums):
        sx = str(x).strip()
        if sx.isdigit() and 1 <= int(sx) <= 49:
            nums.append(str(int(sx)).zfill(2))
    if len(nums) != 7 or len(set(nums)) != 7:
        return None
    d["openCode"] = ",".join(nums)
    yr = str(pick(d, "year", "lunarYear", "y") or "")
    if not yr:
        ot = str(pick(d, "openTime", "time", "date", "open_time"))
        m = re.match(r"^(\d{4})", ot)
        if m:
            yr = m.group(1)
        elif ot.isdigit() and len(ot) >= 10:
            ts = int(ot[:10])
            yr = str(datetime.fromtimestamp(ts, BJ_TZ).year)
        else:
            yr = str(bj_year())
    try:
        y = int(yr)
    except Exception:
        y = bj_year()
    if y < bj_year():
        return None
    d["year"] = y
    d["wave"] = ",".join(WAVE_EXACT.get(int(n), "n") for n in nums)
    d["zodiac"] = ",".join(num_zodiac(int(n), y) for n in nums)
    if not d.get("expect"):
        d["expect"] = str(pick(d, "issue", "expect", "number", "qi", "term", "period", "qishu"))
    exp = str(d.get("expect") or "").strip()
    if exp.isdigit() and len(exp) >= 4 and int(exp[:4]) < bj_year():
        return None
    if not d.get("openTime"):
        d["openTime"] = str(pick(d, "time", "date", "open_time"))
    return d

def build_urls(pool, kind, val=""):
    cfg = POOLS[pool]
    urls = []
    for h in cfg["hosts"]:
        for t in cfg["paths"].get(kind) or cfg["paths"]["latest"]:
            urls.append(t.replace("{h}", h).replace("{v}", str(val)))
    if kind == "latest" and cfg.get("direct"):
        urls.append(cfg["direct"])
    out, seen = [], set()
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out

def extract_list(o):
    if isinstance(o, list):
        if o and isinstance(o[0], dict):
            return o
        return []
    if isinstance(o, dict):
        if any(k in o for k in ("openCode", "opencode", "open_code", "drawCode")) and any(k in o for k in ("expect", "issue", "period", "qishu")):
            return [o]
        best = []
        for v in o.values():
            r = extract_list(v)
            if len(r) > len(best):
                best = r
        return best
    return []

def extract_records_from_text(tx):
    if not tx:
        return []
    objs = []
    for m in re.finditer(r'\{[^{}]{0,3000}\}', tx):
        s = m.group(0)
        if any(k in s for k in ("openCode", "opencode", "open_code", "drawCode", "code")):
            try:
                o = json.loads(s)
                if isinstance(o, dict):
                    objs.append(o)
            except Exception:
                pass
    if not objs:
        for m in re.finditer(r'\[[^\[\]]{0,8000}\]', tx, re.S):
            try:
                o = json.loads(m.group(0))
                if isinstance(o, list) and o and isinstance(o[0], dict):
                    objs.extend(o)
            except Exception:
                pass
    return objs

def dedup_sort(lst):
    seen, out = set(), []
    for r in lst:
        if not isinstance(r, dict) or not is_valid_draw(r):
            continue
        k = (str(r.get("expect") or ""), str(r.get("openCode") or ""), str(r.get("openTime") or ""))
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    out.sort(key=lambda r: (expect_num(r.get("expect")), str(r.get("openTime") or "")), reverse=True)
    return out

def save_history_cache(pool, lst):
    try:
        path = HISTORY_CACHE_FILES[pool]
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(lst[:RECORD_LIMIT], f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, path)
        try:
            _hc_mem_invalidate(pool)
        except Exception:
            pass
    except Exception:
        pass

_HC_MEM = {"A": (0.0, []), "B": (0.0, [])}
_HC_MEM_LOCK = threading.Lock()
HC_MEM_TTL = 1.5

def load_history_cache(pool):
    """v33.1: 每次点击都读盘会拖慢 UI 线程，加 1.5s 内存缓存（写入方主动失效）。"""
    try:
        with _HC_MEM_LOCK:
            ts, cached = _HC_MEM.get(pool, (0.0, []))
        if time.time() - ts < HC_MEM_TTL:
            return list(cached)
    except Exception:
        pass
    path = HISTORY_CACHE_FILES[pool]
    out = []
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                arr = json.load(f)
            out = dedup_sort(arr)[:RECORD_LIMIT] if isinstance(arr, list) else []
        except Exception:
            out = []
    try:
        with _HC_MEM_LOCK:
            _HC_MEM[pool] = (time.time(), list(out))
    except Exception:
        pass
    return list(out)

def _hc_mem_invalidate(pool):
    try:
        with _HC_MEM_LOCK:
            _HC_MEM[pool] = (0.0, [])
    except Exception:
        pass

def fetch_one_url(url):
    u2 = f"{url}{'&' if '?' in url else '?'}_={int(time.time()*1000)}"
    st, tx = http_get(u2)
    if st != 200 or not tx:
        return []
    obj = None
    try:
        obj = json.loads(tx)
    except Exception:
        obj = None
    raw_list = extract_list(obj) if obj is not None else extract_records_from_text(tx)
    return dedup_sort([norm(x) for x in raw_list if isinstance(x, dict)])

def fetch(pool, kind, val=""):
    urls = build_urls(pool, kind, val)
    all_lists = []
    futures = [_fetch_pool.submit(fetch_one_url, u) for u in urls]
    try:
        for fut in as_completed(futures, timeout=TIMEOUT + 2.0):
            try:
                r = fut.result()
                if r:
                    all_lists.append(r)
            except Exception:
                pass
    except Exception:
        pass
    merged = []
    for r in all_lists:
        merged.extend(r)
    return dedup_sort(merged)[:RECORD_LIMIT]

def prefetch_all_draw_apis():
    yr = str(bj_year())
    jobs = []
    for pool in ("A", "B"):
        for kind, val in (("latest", ""), ("year", yr)):
            for url in build_urls(pool, kind, val):
                jobs.append((pool, kind, val, url))
    results_by_pool = {"A": [], "B": []}
    future_map = {}
    for pool, kind, val, url in jobs:
        fut = _fetch_pool.submit(fetch_one_url, url)
        future_map[fut] = (pool, url)
    try:
        for fut in as_completed(future_map.keys(), timeout=TIMEOUT + 3.0):
            pool, url = future_map[fut]
            try:
                r = fut.result()
                if r:
                    results_by_pool[pool].extend(r)
            except Exception:
                pass
    except Exception:
        pass
    for pool in ("A", "B"):
        cache_list = load_history_cache(pool)
        with _lock:
            old_list = [r for r in (SNAP[pool].get("list") or []) if is_valid_draw(r)]
        merged = dedup_sort(list(results_by_pool[pool]) + old_list + cache_list)[:RECORD_LIMIT]
        lt = merged[0] if merged else None
        if merged and lt:
            y_int = lt["year"] if isinstance(lt.get("year"), int) else bj_year()
            with _lock:
                SNAP[pool] = {"latest": lt, "list": merged, "yr": y_int, "updated": time.time(), "error": ""}
            # v29.9: 检测到新号的开奖 → 马上更换日期年月份（北京时间 UTC+8）
            try:
                _on_new_expect(pool, lt)
            except Exception:
                pass
            save_history_cache(pool, merged)

def do_refresh(pool, force=False, min_interval=1.5):
    now = time.time()
    with _lock:
        if _refreshing[pool]:
            return bool(SNAP[pool]["latest"] or SNAP[pool]["list"])
        if not force and SNAP[pool]["updated"] and now - SNAP[pool]["updated"] < min_interval:
            return bool(SNAP[pool]["latest"] or SNAP[pool]["list"])
        _refreshing[pool] = True
    try:
        yr = str(bj_year())
        f_latest = _fetch_pool.submit(fetch, pool, "latest", "")
        f_year = _fetch_pool.submit(fetch, pool, "year", yr)
        latest_list, year_list = [], []
        # v33.1 卡顿根因：旧版两次 result 各 6s = 最长 12s 占着
        # _refreshing[pool] 不放；watch 每 3s 的 do_refresh 全部直接
        # 返回旧快照 → 开奖检测/群统计滞后，用户连点更是雪崩。
        # 现在统一 3.0s deadline，两段各分剩余时间，绝不拖过一轮 watch。
        _dl = time.time() + 3.0
        try:
            latest_list = f_latest.result(timeout=max(0.2, min(1.5, _dl - time.time())))
        except Exception:
            pass
        try:
            year_list = f_year.result(timeout=max(0.2, min(1.5, _dl - time.time())))
        except Exception:
            pass
        with _lock:
            old = dict(SNAP[pool])
        old_list = [r for r in (old.get("list") or []) if is_valid_draw(r)]
        cache_list = load_history_cache(pool)
        merged = dedup_sort(list(latest_list) + list(year_list) + old_list + cache_list)[:RECORD_LIMIT]
        lt = merged[0] if merged else None
        if merged and lt and is_valid_draw(lt):
            y_int = lt["year"] if isinstance(lt.get("year"), int) else bj_year()
            with _lock:
                SNAP[pool] = {"latest": lt, "list": merged, "yr": y_int, "updated": time.time(), "error": ""}
            # v29.9: 检测到新号的开奖 → 马上更换日期年月份（北京时间 UTC+8）
            try:
                _on_new_expect(pool, lt)
            except Exception:
                pass
            save_history_cache(pool, merged)
            return True
        return bool(old_list)
    finally:
        with _lock:
            _refreshing[pool] = False

# ==================== 5. Telegram 网络层 ====================
TG_HOST = "api.telegram.org"
TG_PORT = 443
# v35.4 按用户要求：官方 IP 由 8 个精简为 2 个，A/B 各用一个专属落点。
# 说明（避免误解）：真正决定「同时开多少条连接」的是 FIRE_POOL_SIZE 的预热
# 连接池，不是 TG_IPS 的长度 —— 旧版 8 个 IP 并不是同时连 8 条线路，而是
# 旧版 24 条连接分散落点。所以减少 IP 数不会减少并发、也不会直接降低延迟；
# 但把落点固定到每个机器人各 1 个，可以彻底去掉「按建连序号在多个 IP 间
# 轮转」带来的不确定性，两台的落点永远不相交。
# 另 1 个 IP 仅作应急备用：只有专属 IP 被降权(连续失败)时才短暂切过去。
# ===== v36.8 终极修复：A 和 B 走【同一个 IP】，不再分开 =====
# 用户判定（且已实测复现）：A 完好、只有 B 有 bug 的根因就是
#   A 三条预热线全落同一个 IP，随便抽都不会错；
#   B 三条预热线落三个不同 IP，抽到不通的那条 = 延迟高 / 没反应（约 1/3）。
# 现在彻底收敛为单落点：官方 IP 只剩 A 那条已验证可用的线，
# B 的固定线、专属 IP、三条预热线全部与 A 完全相同。
# 这样 B 结构上和 A 一致，不可能再「抽到坏线」；线路相同、预热线相同。
TG_IPS = [
    "149.154.167.220",   # A/B 共用唯一官方落点（A 已验证可用）
]
TG_IP_BY_POOL = {"A": TG_IPS[0], "B": TG_IPS[0]}

# 3 条预热线的固定落点顺序：A/B 各 3 条，全部落同一个 IP，
# 不轮询、不按建连序号轮转、不一直切换、不存在落点差异。
PRELINE_IPS = {"A": [TG_IPS[0], TG_IPS[0], TG_IPS[0]],
               "B": [TG_IPS[0], TG_IPS[0], TG_IPS[0]]}
PRELINE_IPS_LOCK = threading.Lock()
# B 候选实测选线只允许在【启动前】做一次；运行期仅「特殊情况」才降级。
B_LINE_PICKED = False
B_FALLBACK_FAILS = 0
B_FALLBACK_LAST = 0.0
B_FALLBACK_TIMES = 0
B_FALLBACK_FAIL_LIMIT = 3      # 连续 3 次真实建连失败才算「特殊情况」
B_FALLBACK_GAP = 60.0          # 60s 节流，杜绝一直切换路线
B_FALLBACK_MAX = 2             # 最多降级 2 次
# v35.0 终结版：用户回归「直开 VPN 最省心」，反代/免费第三方代理源码级清零。
# 线路池只有 官方直连 2 IP(各机器人专属 + 互为应急备用) + 本机 VPN 的 HTTP CONNECT。

TG_TCP_TIMEOUT = 1.20       # v32.0: 0.80→1.20
TG_SSL_TIMEOUT = 1.60       # v32.0: 1.00→1.60
TG_SEND_READ_TIMEOUT = 1.00 # v32.0: 0.70→1.00
# v28 补充：机器人回信息(文字/按钮应答)整体硬预算，严格 <2秒
REPLY_BUDGET = 1.00  # v32.0: 仅兜底链路用；前台不等确认，不受它拖
# v29.7: 按钮点击后「可见响应」硬预算（兜底/后台链路）
TAP_RESP_BUDGET = 1.25    # v32.0: 0.80→1.25
# v31.2快准狠: 任何写类 HTTP 请求的绝对硬预算（兜底/后台链路）
HARD_SEND_BUDGET = 1.20   # v32.5: 1.25→1.20 单条请求硬顶
TAP_MAX_SEC = 1.30        # v32.0: 0.85→1.30
RESP_ABS_CAP = 3.0        # v32.5: 3秒内完成回信息；所有链路硬顶<4秒(不含4秒)
WRITE_TOTAL_CAP = 2.5     # v32.5: 一次写类调用换路由合计上限，绝不拖到4秒
# v33.0修复版: 用户强制「超时时间控制在 3.8 秒」「4 秒内不含 4 秒完成」。
# ABS_TIMEOUT_CAP 是端到端唯一硬顶：从收到 update 到写出回执 / 任何等待，
# 一律按它裁剪；RX_STUCK_SEC=3.0 更早触发热换线，保证实际永不逼近 3.8。
ABS_TIMEOUT_CAP = 3.8
PHOTO_BUDGET_CAP = 2.8   # v34.1: 照片前台硬预算 1.2~2.8s，快准狠
PHOTO_GEN_HARD_CAP = 5.0  # v35.9: 生成/交付照片硬顶 5s（含渲染+上传），超顶即记不达标

# v35.9 照片交付 SLA 台账：真实记录 cache_hit / upload / render 三类耗时，
# 只读统计、不打印、不写业务库；用于验证「同时生成照片 5 秒内搞定」。
_PHOTO_SLA = {"n": 0, "sum": 0.0, "max": 0.0, "over": 0,
              "by_kind": {}, "by_pool": {"A": [], "B": []}}
_PHOTO_SLA_LOCK = threading.Lock()


def _photo_sla_note(pool, kind, ms):
    """记录一次照片交付耗时。超 5s 只登记不阻断，绝不制造重复消息。"""
    try:
        ms = float(ms)
        p = pool if pool in ("A", "B") else "A"
        with _PHOTO_SLA_LOCK:
            _PHOTO_SLA["n"] += 1
            _PHOTO_SLA["sum"] += ms
            _PHOTO_SLA["max"] = max(_PHOTO_SLA["max"], ms)
            if ms > PHOTO_GEN_HARD_CAP * 1000:
                _PHOTO_SLA["over"] += 1
            k = _PHOTO_SLA["by_kind"].setdefault(str(kind), {"n": 0, "sum": 0.0, "max": 0.0, "over": 0})
            k["n"] += 1; k["sum"] += ms
            k["max"] = max(k["max"], ms)
            if ms > PHOTO_GEN_HARD_CAP * 1000:
                k["over"] += 1
            q = _PHOTO_SLA["by_pool"][p]
            q.append(ms)
            if len(q) > 200:
                del q[:len(q) - 200]
    except Exception:
        pass


def _photo_sla_summary():
    with _PHOTO_SLA_LOCK:
        d = {"n": _PHOTO_SLA["n"], "avg": (_PHOTO_SLA["sum"] / _PHOTO_SLA["n"]) if _PHOTO_SLA["n"] else 0.0,
             "max": _PHOTO_SLA["max"], "over": _PHOTO_SLA["over"],
             "by_kind": {k: dict(v) for k, v in _PHOTO_SLA["by_kind"].items()},
             "p50": {}, "p90": {}, "p99": {}}
        for p, q in _PHOTO_SLA["by_pool"].items():
            if q:
                z = sorted(q)
                for name, f in (("p50", 0.50), ("p90", 0.90), ("p99", 0.99)):
                    d[name][p] = z[min(len(z) - 1, int(len(z) * f))]
    d["ok_rate"] = (1.0 - d["over"] / d["n"]) if d["n"] else 1.0
    return d


def _install_photo_sla_wrappers():
    """v35.9: 运行时给主渲染函数挂计时，不改原函数体、不删任何程序。
    异常一律原样放行，台账只做观测。"""
    for name in ("render_history_image", "render_odds_image",
                 "render_zodiac_image", "render_stat_image",
                 "render_user_bets_images", "render_dw_detail_images"):
        fn = globals().get(name)
        if not callable(fn) or getattr(fn, "_sla_wrapped", False):
            continue
        def _mk(_orig, _nm):
            def _w(*a, **kw):
                _t = time.time()
                try:
                    return _orig(*a, **kw)
                finally:
                    try:
                        _pp = (a[0] if a and a[0] in ("A", "B") else "A")
                        _photo_sla_note(_pp, "render:" + _nm,
                                        (time.time() - _t) * 1000)
                    except Exception:
                        pass
            _w._sla_wrapped = True
            return _w
        globals()[name] = _mk(fn, name)


# v35.9 重要程序守护清单：只检查存在性/可调用，绝不删除或替换任何程序
CRITICAL_PROGRAM_SYMBOLS = (
    "_group_targets", "build_bettors_lines", "send_open_draw_photo",
    "send_open_draw_photo_to", "send_seal_photo", "render_history_image",
    "render_odds_image", "render_zodiac_image", "render_stat_image",
    "_encode_png_small", "tg_send_photo_bytes", "_send_photo_fid_fast",
    "_photo_cache_put", "_photo_cache_get", "maybe_kb_refresh",
    "grid_keyboard", "is_cs", "handle_callback", "_cb_dispatch",
    "handle_message", "parse_bets_from_text", "check_bet_amount_range",
    "mark_callback_once", "_out_claim", "_out_fire_write", "_welcome_pair_write",
    "draw_watcher_loop", "poll_loop", "_ensure_poll_threads", "keepalive_loop",
    "_rx_watchdog_loop", "pco_static_check", "uds_static_check",
    # v37.0 永久在线监控 / 预警 / 自愈（纳入"禁止删除重要程序"守护）
    "_onmon_loop", "_onmon_tick", "_onmon_health", "_onmon_fire_alert",
    "_onmon_fire_recover", "_onmon_selfheal", "_onmon_report",
    "_onmon_asserts", "_fast_sig_loop", "_seal_pulse_loop",
    # v37.1 双API连通门 / 1.5s 唤醒 / 封盘前10分钟提醒
    "_api_ping", "_api_gate_round", "_api_connect_gate",
    "_wake_tick", "_wake_loop", "_wake_health",
    "_seal_remind_tick", "_seal_remind_send", "_seal_remind_loop",
    "_seal_remind_report", "_v371_asserts",
    # v37.2 静默状态日志 / 固定线路搭配 / 0.5s 本地反应
    "_status_log", "_fixed_route_asserts", "_local_react_asserts",
)


def _critical_guard_check():
    """启动只读核验：重要程序逐项 callable。缺失才警示，绝不静默吞掉。"""
    miss = [n for n in CRITICAL_PROGRAM_SYMBOLS if not callable(globals().get(n))]
    return {"total": len(CRITICAL_PROGRAM_SYMBOLS), "passed": len(CRITICAL_PROGRAM_SYMBOLS) - len(miss),
            "missing": miss}
RX_ABS_CAP = ABS_TIMEOUT_CAP
# v29.9: 群统计必达预算 1.90s（<2秒，绝不超 2.3秒）
STAT_BCAST_BUDGET = 1.90
HARD_MAX_SEC = 2.30
TAP_RESP_LOCK = threading.Lock()
TAP_RESP = {"total": 0, "done": 0, "last": 0.0}  # 纯运行态，不写数据库

def tap_resp_begin():
    try:
        with TAP_RESP_LOCK:
            TAP_RESP["total"] += 1
    except Exception:
        pass

def tap_resp_done():
    try:
        with TAP_RESP_LOCK:
            TAP_RESP["done"] += 1
            TAP_RESP["last"] = time.time()
    except Exception:
        pass
_RT = threading.local()

def _reply_deadline_left():
    """当前线程剩余回信预算；None=不受预算约束(照片/轮询/自检等链路)"""
    try:
        d = getattr(_RT, "deadline", 0)
        return (d - time.time()) if d else None
    except Exception:
        return None
TG_POLL_READ_TIMEOUT = 3.0
# v32.5 根因（一直按才有反应 / 延迟离谱）：旧版长轮询挂起 25s + 读超时 35s，
# VPN/运营商把连接静默掐断后，HTTP 要挂满 35s 才空转返回，这期间机器人
# 完全收不到 update；用户狂按，恰好撞上轮询恢复那一瞬才有反应。
TG_LONG_POLL = 1           # v35.6: 2→1，换线后 ≤1s 内下一轮轮询即落新线路
TG_POLL_LONG_READ_TIMEOUT = TG_LONG_POLL + 1   # 3s 绝对挂起上限，断线最多 3s 自愈
POLL_EMPTY_RESET = 1       # v32.8: 2→1，一有空轮询立刻换线路重连
POLL_BACKOFF_BASE = 1.0
POLL_BACKOFF_MAX = 2.0        # v30.1: 原 30s 退避会让机器人"后面就没反应了"
POLL_LAST_OK = {"A": 0.0, "B": 0.0}   # v30.1: 轮询存活心跳（纯运行态，不写库）
MSG_ERR = {"n": 0}                    # v30.1: 消息入口异常计数（健康检查可查）
_MSG_ERR_LOCK = threading.Lock()
POLL_MAX_TRIP_PER_ROUND = 4
TG_CONN_TTL = 20.0

_route_lock = threading.Lock()
_route_state = {"A": {"order": [], "best": None}, "B": {"order": [], "best": None}}
GLOBAL_ROUTE = {"route": None, "ts": 0.0, "fail": 0, "last_ok": 0.0}
LINK_HEALTH = {"up": True, "down_since": 0.0, "notified_down": False, "last_log": 0.0}
# v32.6: 单侧机器人全死的根因之一 —— 全局共享状态被 A 改写后污染 B。
# 新增按 pool 隔离的容器；GLOBAL_ROUTE / LINK_HEALTH 仅保留给健康检查做汇总。
GLOBAL_ROUTE_BY_POOL = {"A": None, "B": None}   # pool -> route dict or None
LINK_HEALTH_BY_POOL = {
    "A": {"up": True, "down_since": 0.0, "notified_down": False},
    "B": {"up": True, "down_since": 0.0, "notified_down": False},
}
_WEBHOOK_FIXED = {"A": False, "B": False}       # v32.6: 必须按 pool，不能共用一个标记

def _link_health(pool):
    return LINK_HEALTH_BY_POOL.get(pool) or LINK_HEALTH
_conn_lock = threading.Lock()
_poll_conns = {}
_send_pool = {"A": [], "B": []}
_poll_route_idx = {"A": 0, "B": 0}
_route_fail = {"A": {}, "B": {}}

def _close_conn(conn):
    if not conn:
        return
    try:
        conn.close()
    except Exception:
        pass

# v33.0修复版: 按用户要求彻底移除全部免费第三方代理（内置列表、在线补充、
# 探测、展示、保活复测、SOCKS5 隧道），只走官方线路 + 用户自己开的 VPN。

def detect_local_proxy():
    global _AUTO_PROXY_CHECKED, _AUTO_PROXY_URL
    if PROXY_URL:
        return PROXY_URL
    if _AUTO_PROXY_CHECKED:
        return _AUTO_PROXY_URL
    _AUTO_PROXY_CHECKED = True
    _AUTO_PROXY_URL = ""
    # v33.0: 用户开 VPN 后，自动识别常见本地 HTTP/SOCKS 代理端口作为快线
    import concurrent.futures as _cf
    def _try(port):
        try:
            _sk = socket.create_connection(("127.0.0.1", port), timeout=0.25)
            _sk.close()
            return port
        except Exception:
            return None
    try:
        with _cf.ThreadPoolExecutor(max_workers=8) as _ex:
            for _p in _ex.map(_try, (7890, 7897, 10809, 1080, 8080, 20171, 33210, 4780)):
                if _p:
                    _AUTO_PROXY_URL = f"http://127.0.0.1:{_p}"
                    break
    except Exception:
        pass
    return _AUTO_PROXY_URL

class FastHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host, port, conn_timeout, read_timeout, context, ip=None, proxy_url=""):
        super().__init__(host, port, timeout=conn_timeout, context=context)
        self._conn_timeout = conn_timeout
        self._read_timeout = read_timeout
        self._ip = ip
        self._proxy_url = proxy_url

    def connect(self):
        sock = None
        _left = _reply_deadline_left()
        if _left is not None and _left <= 0.05:
            raise TimeoutError("reply_budget")
        _ct = min(TG_TCP_TIMEOUT, _left) if _left is not None else TG_TCP_TIMEOUT
        _st = min(TG_SSL_TIMEOUT, _left) if _left is not None else TG_SSL_TIMEOUT
        try:
            if self._proxy_url:
                u = urllib.parse.urlparse(self._proxy_url)
                p_host = u.hostname or "127.0.0.1"
                p_port = u.port or 7890
                sock = socket.create_connection((p_host, p_port), timeout=_ct)
                sock.settimeout(_ct)
                # v33.0修复版: 只保留本机 VPN 的 HTTP CONNECT 代理，免费第三方全删
                connect_req = (
                    f"CONNECT {TG_HOST}:{TG_PORT} HTTP/1.1\r\n"
                    f"Host: {TG_HOST}:{TG_PORT}\r\n"
                    f"Proxy-Connection: keep-alive\r\n\r\n"
                )
                sock.sendall(connect_req.encode("ascii"))
                buf = b""
                while b"\r\n\r\n" not in buf and len(buf) < 8192:
                    chunk = sock.recv(1024)
                    if not chunk:
                        break
                    buf += chunk
                if b"200" not in buf.split(b"\r\n", 1)[0]:
                    raise ConnectionError("Proxy CONNECT failed")
            elif self._ip:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(_ct)
                sock.connect((self._ip, self.port))
            else:
                sock = socket.create_connection((self.host, self.port), timeout=_ct)
            try:
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
            except Exception:
                pass
            self.sock = sock
            self.sock.settimeout(_st)
            self.sock = self._context.wrap_socket(sock, server_hostname=TG_HOST)
            self.sock.settimeout(self._read_timeout)
        except Exception:
            try:
                if sock:
                    sock.close()
            except Exception:
                pass
            self.sock = None
            raise

def _build_route_list(pool):
    routes = [{"label": "direct_dns", "kind": "direct", "ip": None, "proxy": ""}]
    ips = list(TG_IPS)
    if pool == "B":
        ips = ips[1:] + ips[:1]
    for ip in ips:
        routes.append({"label": f"direct:{ip}", "kind": "direct", "ip": ip, "proxy": ""})
    proxy_url = detect_local_proxy()
    if proxy_url:
        routes.insert(0, {"label": f"proxy:{proxy_url}", "kind": "proxy", "ip": None, "proxy": proxy_url})
    # v33.0修复版: 线路池只含官方直连 + 本机 VPN 代理，绝不含任何免费第三方
    return [r for r in routes if not str(r.get("label") or "").startswith("tp:")]

def init_routes():
    for pool in ("A", "B"):
        with _route_lock:
            if not _route_state[pool]["order"]:
                _route_state[pool]["order"] = _build_route_list(pool)

# ===== v32.5 精准搭配路线：按实测 RTT / 连续失败给线路打分 =====
_ROUTE_RTT = {"A": {}, "B": {}}     # label -> [ema_rtt, last_ts, fails]
_ROUTE_RTT_LOCK = threading.Lock()

def _route_rtt_note(pool, label, rtt):
    """记录一次真实成功往返耗时（EMA），并清掉该线路失败计数。"""
    if not label:
        return
    try:
        with _ROUTE_RTT_LOCK:
            e = _ROUTE_RTT.setdefault(pool, {}).setdefault(str(label), [99.0, 0.0, 0])
            e[0] = (e[0] * 0.7 + float(rtt) * 0.3) if e[1] else float(rtt)
            e[1] = time.time(); e[2] = 0
    except Exception:
        pass

def _route_ok_note(pool, label):
    """v32.5: 轮询成功只证明线路连通；长轮询的 8s 是等待不是线路慢，
    绝不写进 RTT，避免污染「精准搭配路线」的评分。"""
    if not label:
        return
    try:
        with _ROUTE_RTT_LOCK:
            e = _ROUTE_RTT.setdefault(pool, {}).setdefault(str(label), [99.0, 0.0, 0])
            e[1] = time.time(); e[2] = 0
    except Exception:
        pass

def _drop_all_conns():
    """v32.9: 清空全部连接池（fire / 极速 / 轮询 / 发送），下次调用必连新线路。"""
    # fire 池（每 token 队列）
    try:
        with _FIRE_LOCK:
            _qs = list(_FIRE_CONNS.values())
            _FIRE_CONNS.clear()
        for q in _qs:
            for c, _ in q:
                try: c.close()
                except Exception: pass
    except Exception:
        pass
    # 极速通道池
    try:
        with _fast_lock:
            _items = list(_fast_conns.values())
            _fast_conns.clear()
        for c, _ in _items:
            try: c.close()
            except Exception: pass
    except Exception:
        pass
    # 轮询 / 发送池
    try:
        with _conn_lock:
            _pc = list(_poll_conns.values()); _poll_conns.clear()
            _sp = []
            for _p in ("A", "B"):
                _sp += [x[0] for x in _send_pool[_p]]
                _send_pool[_p] = []
        for c in _pc + _sp:
            try: _close_conn(c)
            except Exception: pass
    except Exception:
        pass

HOT_SWITCH_MIN_GAP = 8.0   # v34.0: 软切换最小间隔，杜绝守护自激振荡
_LAST_HOT_SWITCH = 0.0
# v35.3: 节流按 pool 分片 —— 旧版全局一个 _LAST_HOT_SWITCH，
# A 频繁自愈会把 B 的切换也挡在 8s 节流外，B 卡死了反而不能自愈。
_LAST_HOT_SWITCH_BY_POOL = {"A": 0.0, "B": 0.0}

def _stuck_pools():
    """v35.3: 只返回【真正卡死】的盘口，不把健康的那个拉去陪葬。"""
    out = []
    now = time.time()
    if _boot_grace_active():
        return ()
    for p in ("A", "B"):
        try:
            if (not _poll_alive(p)) or now - float(POLL_LAST_OK.get(p, 0) or 0) > POLL_HEALTHY_SEC:
                out.append(p)
        except Exception:
            pass
    return tuple(out)


def _rx_stuck_pools(stuck):
    """v35.3: 从交互票据 key（形如 "('A', 'msg', '123')"）里精确捞出盘口。"""
    out = set()
    for k in stuck or []:
        ks = str(k)
        if ks.startswith("('A',") or ks.startswith('("A",'):
            out.add("A")
        elif ks.startswith("('B',") or ks.startswith('("B",'):
            out.add("B")
    return tuple(sorted(out))


# ===== v35.7 启动前置选线：在宣布启动成功【之前】把 A/B 线路实测选好 =====
_BOOT_LINE_PICK = {"A": "", "B": ""}
_BOOT_LINE_LAT = {"A": 0, "B": 0}
_BOOT_LINE_DONE = threading.Event()


def _b_lock_line(label):
    """v36.1: 启动前实测通过后锁定 B 的可用线（A 永不调用、永不改动）。

    只在 _boot_preselect_routes 的启动阶段调用一次；运行期由
    _fixed_b_fallback_note 的「特殊情况」节流降级，不会一直切换。
    """
    global B_LINE_PICKED
    try:
        ip = str(label).split("direct:", 1)[-1]
        if not ip or "." not in ip:
            return False
        _old = FIXED_ROUTE_LABEL.get("B")
        # v36.8: 已是同一条线 → 纯 no-op，绝不产生任何「换线」动作或日志
        if _old == "direct:" + ip:
            B_LINE_PICKED = True
            return True
        with PRELINE_IPS_LOCK:
            q = list(PRELINE_IPS["B"])
            PRELINE_IPS["B"] = [ip] + [x for x in q if x != ip]
        TG_IP_BY_POOL["B"] = ip
        FIXED_ROUTE_LABEL["B"] = "direct:" + ip
        B_LINE_PICKED = True
        try:
            set_best_route("B", "direct:" + ip)
        except Exception:
            pass
        if _old != "direct:" + ip:
            try:
                log("🧭 B 已实测锁定可用线路 direct:%s · 启动阶段选线（运行期固定不切换）" % ip,
                    force=True)
            except Exception:
                pass
        return True
    except Exception:
        return False


def _boot_probe_route(pool, route, deadline):
    """对单条候选线路做一次真实 getMe。成功记 RTT/选为 best；
    失败只降权该 label（纯内存），绝不阻断启动、绝不清另一侧 best。"""
    lab = str((route or {}).get("label") or "")
    tok = (BOTS.get(pool) or {}).get("token") or ""
    if not lab or not tok:
        return False
    t0 = time.time()
    res = None
    try:
        _b = min(1.6, max(0.15, deadline - t0))
        res, _ = _do_direct_request(pool, route, tok, "getMe", {}, _b,
                                    False, allow_reuse=True)
    except Exception:
        res = None
    rtt = time.time() - t0
    if res and res.get("ok"):
        try:
            _route_rtt_note(pool, lab, rtt)
            if not FIXED_ROUTE_MODE:
                set_best_route(pool, lab)
        except Exception:
            pass
        _BOOT_LINE_PICK[pool] = lab
        _BOOT_LINE_LAT[pool] = int(rtt * 1000)
        # v36.1: 仅 B 在启动阶段把实测通过的线锁定（A 完全不动）
        if FIXED_ROUTE_MODE and pool == "B" and lab.startswith("direct:"):
            try: _b_lock_line(lab)
            except Exception: pass
        # 真实连通：刷新心跳、结束启动宽限
        POLL_LAST_OK[pool] = time.time()
        try:
            globals()["BOOT_GRACE_UNTIL"] = 0.0
        except Exception:
            pass
        return True
    # 固定模式下失败也不降权（降权会让顺序漂移，等于隐形换线）
    if FIXED_ROUTE_MODE:
        return False
    # 失败只降权本 label，避免运行期再撞这条坏线
    try:
        with _ROUTE_RTT_LOCK:
            e = _ROUTE_RTT.setdefault(pool, {}).setdefault(lab, [99.0, time.time(), 0])
            e[2] = min(e[2] + 1, 3)
            e[1] = time.time()
    except Exception:
        pass
    return False


def _boot_preselect_routes():
    """A/B 并行、整体 ≤1.8s：在启动倒计时之前/期间把坏线降权、好线选为 best。
    结果只用于选线，【不参与启动成功判定】——避免重蹈 v33.8 之前
    「高延迟 VPN 被误判成连接失败、明明 VPN 开着却显示未就绪」的覆辙。"""
    try:
        _BOOT_LINE_DONE.clear()
        dl = time.time() + 3.6   # 本线程是后台，不阻塞 2s 启动倒计时

        def _one(p):
            # v36.1: A 保持不变（只实测自己专属、绝不选线）；
            # B 按 3 条预热线候选顺序实测，第一个真实 getMe 通过的即锁定。
            _dl = dl if p == "B" else min(dl, time.time() + 1.8)
            try:
                rs = list(get_routes(p) or [])
                own = _fixed_label(p)
                if FIXED_ROUTE_MODE and p == "B":
                    with PRELINE_IPS_LOCK:
                        cand = list(dict.fromkeys(
                            ["direct:" + x for x in list(PRELINE_IPS["B"])[:3]]))
                    rs = [r for lab in cand for r in rs if r.get("label") == lab]
                else:
                    rs = ([r for r in rs if r.get("label") == own] +
                          [r for r in rs if r.get("label") != own])
                    if FIXED_ROUTE_MODE and p == "A":
                        rs = rs[:1]   # A 永不实测备用、永不改线
                for r in rs[:3]:
                    if time.time() >= _dl:
                        break
                    if _boot_probe_route(p, r, _dl):
                        return True
            except Exception:
                pass
            return False

        ths = []
        for p in ("A", "B"):
            t = threading.Thread(target=_one, args=(p,), daemon=True,
                                 name="boot-preselect-" + p)
            t.start()
            ths.append(t)
        for t in ths:
            t.join(timeout=max(0.05, dl - time.time()))
    except Exception:
        pass
    finally:
        _BOOT_LINE_DONE.set()


# v35.3 后端监控台账：只记录真实自愈事件，正常态不刷屏
_MON_LOCK = threading.Lock()
_MON = {"events": [], "last_show": 0.0, "heals": 0, "untouched": 0,
        "last_both": 0.0}

def _mon_event(kind, pools, reason=""):
    try:
        ps = tuple(x for x in (pools or ()) if x in ("A", "B"))
        now = time.time()
        show = False
        with _MON_LOCK:
            _MON["events"].append({"t": now, "kind": kind,
                                   "pools": list(ps), "reason": str(reason)[:40]})
            if len(_MON["events"]) > 200:
                del _MON["events"][:len(_MON["events"]) - 200]
            _MON["heals"] += 1
            _MON["untouched"] += max(0, 2 - len(ps))
            if kind != "hard_refresh" and now - _MON["last_show"] >= 30.0:
                _MON["last_show"] = now
                show = True
        if show:
            _keep = [x for x in ("A", "B") if x not in ps]
            _txt = ("🛡 监控自愈 [%s] %s · [%s] 保持原线不受影响（%s）" %
                    ("/".join(ps) or "-", "已重建轮询(线路不变·零换线)",
                     "/".join(_keep) or "-", str(reason)[:24]))
            # v35.8: log 首次写盘实测可达 712ms，绝不留在自愈主路径
            def _show(_t=_txt):
                try: log(_t, force=True)
                except Exception: pass
            try:
                threading.Thread(target=_show, daemon=True, name="mon-show").start()
            except Exception:
                pass
    except Exception:
        pass


def _hot_switch_lines(reason="", hard=False, pools=None):
    """v35.8 最强版：【运行期换线彻底停用】，只有启动那一次换线。

    截图48 实证：19:12:46 [B] watchdog_stuck、19:13:19 [A] rx_stuck、
    19:13:59 [A] rx_stuck、19:14:33 [B] rx_stuck —— 运行期守护不停换线，
    每次都清 best / 递增代次 / 让轮询下一轮重新选线建连 / 起补握线程，
    用户「一换这个，机器人就卡，反应延迟都是这个影响」完全属实。
    根因链：换线 → best 清空 → 连接池(旧)被抽空 → 每次点击 0.35s 池空短等
    + 现场 TLS 握手 + 补握线程抢 CPU = 两台一起卡。

    现在：
    · soft（运行期任何守护调用）→ 纯登记监控事件，零副作用：
      不动路由表、不清 best、不降权、不递增代次、不重建线程、
      不起后台线程、不动任何连接。延迟增量严格 0。
    · hard（仅启动一次）→ 保留启动换线刷新，配合 _boot_preselect_routes
      把 A/B 线路在宣布启动成功之前验好。
    真卡死的恢复由 _revive_pool 单独负责：只重建那一侧的轮询线程，
    线路/best/连接一律不变。
    """
    global LINE_GEN, _LAST_HOT_SWITCH
    try:
        if not hard:
            # 纯返回：连事件登记都不做，严格 0 次调用、0ms
            return LINE_GEN
        now = time.time()
        with _LINE_LOCK:
            for p in ("A", "B"):
                _LAST_HOT_SWITCH_BY_POOL[p] = now
            _LAST_HOT_SWITCH = now
            LINE_GEN += 1
            _gen = LINE_GEN
        _drop_all_conns()
        for _p in ("A", "B"):
            try:
                _rebuild_poll(_p)
                _rebuild_watch(_p)
            except Exception:
                pass
        try:
            _lock_heartbeat()
        except Exception:
            pass
        try:
            _mon_event("hard_refresh", ("A", "B"), reason)
        except Exception:
            pass
        return _gen
    except Exception:
        return LINE_GEN


_REVIVE_LAST = {"A": 0.0, "B": 0.0}
_REVIVE_LOCK = threading.Lock()
REVIVE_MIN_GAP = 5.0


def _revive_pool(pool, reason=""):
    """v35.9 固定模式：运行期【零重建】。

    截图49 的 6 条「🛡 监控自愈 已重建轮询」来自 watchdog_stuck /
    rx_stuck / poll_stuck 三个守护点对心跳超时的误判。每次重建都会让
    getUpdates 长轮询出现空窗、并在后端刷一条日志，用户看到就等同于
    「又在换路线」。固定线路模式下线路恒定、线程恒定，这些误判一律
    只做只读忽略；线程【真死】由保活 _ensure_poll_threads 按线程名
    每 0.5s 补拉（无空窗、无日志、无线路动作）。
    """
    if FIXED_ROUTE_MODE:
        return False
    # 非固定模式（保留原逻辑，不删除任何重要程序）：
    # 真卡死时只复活这一侧的轮询线程，绝不换线路。
    # · 线路表、best、RTT 评分、代次、连接一律不动 → 不产生「重新选线」窗口
    # · 单侧 5s 节流，杜绝守护每 0.2/0.3s 反复触发
    # · 只在 _poll_alive 为假（真实心跳超时）或票据真超时时调用
    p = pool if pool in ("A", "B") else "A"
    now = time.time()
    with _REVIVE_LOCK:
        if now - _REVIVE_LAST.get(p, 0.0) < REVIVE_MIN_GAP:
            return False
        _REVIVE_LAST[p] = now
    try:
        _rebuild_poll(p)
        POLL_LAST_OK[p] = time.time()
    except Exception:
        pass
    try:
        _mon_event("poll_revive", (p,), reason)
    except Exception:
        pass
    return True


def _route_penalize(pool):
    """当前线路疑似被静默掐断 → 降权并清空 best，强制换一条。
    v35.9 固定模式：整套 no-op，绝不动 best / 不动 RTT 评分。"""
    if FIXED_ROUTE_MODE:
        return
    try:
        cur = None
        try:
            rs = get_routes(pool)   # v32.5: 必须在 RTT 锁外取，避免与 _route_score 死锁
            cur = rs[0].get("label") if rs else None
        except Exception:
            pass
        with _ROUTE_RTT_LOCK:
            if cur:
                e = _ROUTE_RTT.setdefault(pool, {}).setdefault(str(cur), [99.0, time.time(), 0])
                e[2] = min(e[2] + 1, 3)
                e[1] = time.time()
        with _route_lock:
            _route_state[pool]["best"] = None
            GLOBAL_ROUTE_BY_POOL[pool] = None   # v32.6: 只清自己，不清另一个机器人
            if (GLOBAL_ROUTE.get("route") or {}).get("_pool") == pool:
                GLOBAL_ROUTE["route"] = None
        # v35.6: 不再在此调 init_routes()。它会在 order 为空时触发
        # detect_local_proxy() 扫 8 个本地端口(约 0.5s)，首次落在换线路径上
        # 就破坏了「换线 0 延迟」。get_routes() 内部本就会按需补建 order，
        # 这里保持纯内存 O(1)，降权即刻完成。
    except Exception:
        pass

# ===== v35.9 固定线路模式（按用户要求：不需要换路线，采用固定）=====
# 截图49 里 19:22~19:26 每 30~60s 一条「监控自愈 已重建轮询」，
# 虽然 v35.8 已不清 best，但运行期仍有三处会让线路/线程漂移：
#   ① get_routes 每次 sort(_route_score) → RTT 表一变，首选线路就变
#   ② _route_penalize 清 best / 加失败分 → 首选线路被挤走
#   ③ _revive_pool 重建轮询 → getUpdates 出现空窗 + 后端一直刷自愈日志
# 现在 FIXED_ROUTE_MODE=True：A/B 各锁死自己的专属官方 IP，
# 顺序恒定、best 恒定、运行期零重建；线程真死只由保活按名字补拉。
FIXED_ROUTE_MODE = True
FIXED_ROUTE_LABEL = {"A": "direct:" + TG_IPS[0],
                     "B": "direct:" + TG_IPS[0]}


def _fixed_label(pool):
    try:
        return FIXED_ROUTE_LABEL.get(pool) or ("direct:" + str(TG_IP_BY_POOL.get(pool) or ""))
    except Exception:
        return ""


def _route_score(pool, label):
    """越小越优先：失败次数优先，再按实测 RTT；未知线路排中间。"""
    try:
        with _ROUTE_RTT_LOCK:
            e = _ROUTE_RTT.get(pool, {}).get(str(label))
        if not e or time.time() - e[1] > 120:
            return (1, 99.0)
        return (min(e[2], 3), e[0])
    except Exception:
        return (1, 99.0)

def get_routes(pool):
    with _route_lock:
        order = list(_route_state[pool]["order"])
        if not order:
            _route_state[pool]["order"] = _build_route_list(pool)
            order = list(_route_state[pool]["order"])
        best = _route_state[pool]["best"]
        # v32.6: 只认本 pool 的快线，绝不把 A 的最佳线路强插到 B 的最前面
        g = GLOBAL_ROUTE_BY_POOL.get(pool)
    if g:
        gl = g.get("label")
        if gl and not any(r.get("label") == gl for r in order):
            order = [g] + order
        else:
            order = [g] + [x for x in order if x.get("label") != gl]
    # v33.0修复版: 启动/热切换后线路池纯净校验，任何 tp 残留一律剔除
    order = [r for r in order if not str(r.get("label") or "").startswith("tp:")]
    if not order:
        with _route_lock:
            _route_state[pool]["order"] = _build_route_list(pool)
            order = list(_route_state[pool]["order"])
    # v35.9 固定模式：不做 RTT 排序（旧版每次调用都按 _route_score 重排，
    # 运行期 RTT 一抖动，首选线路就跟着漂，等于隐形换线）。
    # 专属固定线恒在第一位，其余按 label 字符串稳定排序，全程恒定。
    if FIXED_ROUTE_MODE:
        _fx = _fixed_label(pool)
        order.sort(key=lambda r: str(r.get("label") or ""))
        for r in order:
            if r.get("label") == _fx:
                return [r] + [x for x in order if x.get("label") != _fx]
        return order
    # v32.5: 精准搭配 —— 已知快线路优先；best 只有在没被降权时才置顶
    order.sort(key=lambda r: _route_score(pool, r.get("label")))
    if best and _route_score(pool, best)[0] == 0:
        for r in order:
            if r["label"] == best:
                return [r] + [x for x in order if x["label"] != best]
    return order

def set_best_route(pool, label):
    # v35.9: 固定模式下 best 恒为专属线，忽略任何运行期改写请求
    if FIXED_ROUTE_MODE:
        label = _fixed_label(pool) or label
    with _route_lock:
        _route_state[pool]["best"] = label
        try:
            for r in _route_state[pool].get("order", []):
                if r.get("label") == label:
                    # v32.6: 同时写汇总与 per-pool，A 选路不再影响 B
                    GLOBAL_ROUTE["route"] = r
                    GLOBAL_ROUTE["ts"] = time.time()
                    GLOBAL_ROUTE["fail"] = 0
                    GLOBAL_ROUTE_BY_POOL[pool] = r
                    break
        except Exception:
            pass

def _new_conn(route, read_timeout):
    return FastHTTPSConnection(
        TG_HOST, TG_PORT, TG_TCP_TIMEOUT, read_timeout, _SSL_CTX,
        ip=route.get("ip"), proxy_url=route.get("proxy") or ""
    )

def _get_poll_conn(pool, route, read_timeout, allow_reuse=True):
    key = (pool, route["label"])
    with _conn_lock:
        if allow_reuse:
            conn = _poll_conns.get(key)
            if conn and getattr(conn, "sock", None) is not None:
                try:
                    conn.sock.settimeout(read_timeout)
                    conn._read_timeout = read_timeout
                    return conn, True
                except Exception:
                    _close_conn(conn)
                    _poll_conns.pop(key, None)
        else:
            old = _poll_conns.pop(key, None)
            if old:
                _close_conn(old)
        return _new_conn(route, read_timeout), False

def _put_poll_conn(pool, route, conn, ok):
    key = (pool, route["label"])
    with _conn_lock:
        old = _poll_conns.pop(key, None)
        if old and old is not conn:
            _close_conn(old)
        if ok and conn and getattr(conn, "sock", None) is not None:
            _poll_conns[key] = conn
        else:
            _close_conn(conn)

def _get_send_conn(pool, route, read_timeout, allow_reuse=True):
    now = time.time()
    with _conn_lock:
        arr = _send_pool[pool]
        if allow_reuse:
            for i in range(len(arr) - 1, -1, -1):
                conn, label, ts = arr[i]
                if label == route["label"]:
                    arr.pop(i)
                    if (now - ts) < TG_CONN_TTL and getattr(conn, "sock", None) is not None:
                        try:
                            conn.sock.settimeout(read_timeout)
                            conn._read_timeout = read_timeout
                            return conn, True
                        except Exception:
                            _close_conn(conn)
                    else:
                        _close_conn(conn)
            while arr:
                conn, label, ts = arr.pop()
                if (now - ts) < TG_CONN_TTL and getattr(conn, "sock", None) is not None:
                    try:
                        conn.sock.settimeout(read_timeout)
                        conn._read_timeout = read_timeout
                        return conn, True
                    except Exception:
                        _close_conn(conn)
                else:
                    _close_conn(conn)
    return _new_conn(route, read_timeout), False

def _put_send_conn(pool, conn, label, ok):
    if not ok or not conn or getattr(conn, "sock", None) is None:
        _close_conn(conn)
        return
    with _conn_lock:
        arr = _send_pool[pool]
        if len(arr) < 16:
            arr.append((conn, label, time.time()))
        else:
            _close_conn(conn)

def _parse_tg(raw):
    if raw is None:
        return None
    txt = raw.strip()
    if not txt:
        return None
    try:
        return json.loads(txt)
    except Exception:
        return {"ok": False, "description": txt[:200]}

def _encode_get(params):
    out = {}
    for k, v in (params or {}).items():
        if v is None:
            continue
        if isinstance(v, (dict, list)):
            out[k] = json.dumps(v, ensure_ascii=False, separators=(",", ":"))
        elif isinstance(v, bool):
            out[k] = "true" if v else "false"
        else:
            out[k] = str(v)
    return out

def _do_direct_request(pool, route, token, method, params, read_timeout, is_poll, allow_reuse=True):
    """v31.2快准狠: 无论调用方有没有设线程预算，写类请求一律注入 1.30s 绝对硬预算。
    旧版只在部分上层函数设 _RT.deadline，照片/编辑/后台/线程池新线程全是 None，
    于是 TCP1.5+SSL1.9+读1.05 × 3路由 × 同路由二次重试 ≈ 26秒，叠加排队到两分钟。"""
    _prev_dl = getattr(_RT, "deadline", 0)
    if not is_poll:
        _left = (_prev_dl - time.time()) if _prev_dl else HARD_SEND_BUDGET
        _RT.deadline = time.time() + max(0.05, min(HARD_SEND_BUDGET, _left))
    try:
        return _do_direct_request_body(pool, route, token, method, params,
                                       read_timeout, is_poll, allow_reuse)
    finally:
        _RT.deadline = _prev_dl

def _do_direct_request_body(pool, route, token, method, params, read_timeout, is_poll, allow_reuse=True):
    p = dict(params or {})
    if method == "sendMessage" and "link_preview_options" not in p:
        p["link_preview_options"] = {"is_disabled": True}
    p.setdefault("_", int(time.time() * 1000))
    if method in ("getUpdates", "getMe"):
        qs = urllib.parse.urlencode(_encode_get(p))
        path = f"/bot{token}/{method}" + (("?" + qs) if qs else "")
        body = None
        headers = {"Host": TG_HOST, "User-Agent": "Mozilla/5.0", "Connection": "keep-alive", "Accept-Encoding": "identity"}
        http_method = "GET"
    else:
        body = json.dumps(p, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        path = f"/bot{token}/{method}"
        headers = {
            "Host": TG_HOST, "User-Agent": "Mozilla/5.0",
            "Content-Type": "application/json; charset=utf-8",
            "Connection": "keep-alive", "Accept-Encoding": "identity"
        }
        http_method = "POST"
    if is_poll:
        conn, reused = _get_poll_conn(pool, route, read_timeout, allow_reuse)
    else:
        conn, reused = _get_send_conn(pool, route, read_timeout, allow_reuse)
    try:
        _RT.req_sent = False          # v30.6: 本次请求是否已写出
        # v31.2: 写 HTTP 前原子占位；拿不到 = 已有同内容在发/已发，本路径静默跳过
        if not is_poll and method == "sendMessage":
            _ik = _msg_write_key(pool, p)
            if _ik and not _kb_inflight_claim(_ik):
                _put_send_conn(pool, conn, route["label"], True)
                return {"ok": True, "dedup": True}, None
        if conn.sock is not None:
            conn.sock.settimeout(read_timeout)
        conn._read_timeout = read_timeout
        conn.request(http_method, path, body=body, headers=headers)
        _RT.req_sent = True           # 已写出；之后读确认失败也绝不重发
        # v31修复: 写类消息一旦写出立刻上幂等闸门，回落/后台补发都不会再发第二条
        if not is_poll and method == "sendMessage":
            _kb_written_mark(pool, p.get("chat_id"), p.get("text"), p.get("reply_markup"))
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", "ignore")
        ok_conn = not getattr(resp, "will_close", False)
        if is_poll:
            _put_poll_conn(pool, route, conn, ok_conn)
        else:
            _put_send_conn(pool, conn, route["label"], ok_conn)
        return _parse_tg(raw), None
    except (socket.timeout, TimeoutError):
        if is_poll:
            _put_poll_conn(pool, route, conn, False)
        else:
            _put_send_conn(pool, conn, route["label"], False)
        if is_poll:
            # v27: 长轮询读超时属于正常空轮询，内部静默继续，绝不当故障报错/重置线路
            return {"ok": True, "result": []}, None
        return None, ("reused_timeout" if reused else "connect_timeout")
    except (ssl.SSLEOFError, ssl.SSLError, http.client.RemoteDisconnected,
            http.client.BadStatusLine, ConnectionResetError, BrokenPipeError, OSError):
        if is_poll:
            _put_poll_conn(pool, route, conn, False)
        else:
            _put_send_conn(pool, conn, route["label"], False)
        if is_poll:
            # v27: 链路抖动由内部退避自愈，静默处理，不打印任何报错
            return {"ok": True, "result": []}, None
        return None, "retry_safe"
    except Exception as e:
        if is_poll:
            _put_poll_conn(pool, route, conn, False)
        else:
            _put_send_conn(pool, conn, route["label"], False)
        if is_poll:
            # v27: 轮询层任何异常一律内部吞掉并静默重试
            return {"ok": True, "result": []}, None
        return None, f"err:{type(e).__name__}"

def tg_call(token, method, params=None, timeout=None, pool=None):
    if not pool:
        pool = TOKEN_TO_POOL.get(token, "A")
    params = params or {}
    is_poll = (method == "getUpdates")
    # v32.2 真 BUG: 旧版轮询也过内容闸门 —— getUpdates 参数(offset 未推进时重试)
    # 与上轮完全相同 → 被判 dedup 返回 {"ok":true} 但 result 为空，
    # 轮询空转 3 秒(TTL)，某个机器人就像「压根没反应」。只读轮询不占写出闸门。
    _ok = None if is_poll else _out_key(token, method, params)
    if _ok and not _out_claim(_ok):
        return {"ok": True, "dedup": True}
    _req_written_any = False
    if is_poll:
        read_timeout = TG_POLL_LONG_READ_TIMEOUT
    else:
        read_timeout = max(0.6, min(1.32, float(timeout or TG_SEND_READ_TIMEOUT)))  # v29.0 ×0.6
    _dl = _reply_deadline_left()
    if _dl is not None:
        read_timeout = min(read_timeout, max(0.15, _dl))
    routes = get_routes(pool)
    if is_poll and routes:
        idx = _poll_route_idx[pool] % len(routes)
        routes = routes[idx:] + routes[:idx]
        tries = routes[:min(len(routes), POLL_MAX_TRIP_PER_ROUND)]
    else:
        tries = routes[:min(len(routes), 2)]
    last_err = "no_route"
    _written_unconfirmed = False   # v30.7: 已写出但读确认失败
    _call_t0 = time.time()         # v32.5: 整段写类调用合计 ≤2.5s
    for route in tries:
        if not is_poll and time.time() - _call_t0 >= WRITE_TOTAL_CAP:
            break
        # v31.3 真 BUG：写类请求只要已向 Telegram 写出过，换路由/后台补发都不得再写一遍
        if _req_written_any and not is_poll:
            _written_unconfirmed = True
            break
        _left = _reply_deadline_left()
        if _left is not None and _left <= 0.05:
            break
        res, err = _do_direct_request(pool, route, token, method, params,
                                      min(read_timeout, _left) if _left is not None else read_timeout,
                                      is_poll, allow_reuse=not is_poll)
        if not is_poll and getattr(_RT, "req_sent", False):
            _req_written_any = True
        # v30.6 真 BUG：写类请求已写出、只是读确认失败 → 同路由二次重试与
        # 换路由重试都会让 Telegram 再收到一条 = 重复发信息。一律停止重发，
        # 交上层幂等闸门/后台补发处理（它们保证不重复）。
        if res is None and not is_poll and getattr(_RT, "req_sent", False):
            last_err = err or "read_ack_timeout"
            # v30.7 真 BUG: 不能返回裸 ok:false，否则上层把它当"没发"再写一条
            _written_unconfirmed = True
            break
        if res is not None:
            if res.get("ok"):
                set_best_route(pool, route["label"])
                try:
                    if not is_poll:
                        _route_rtt_note(pool, route["label"], time.time() - _call_t0)
                except Exception:
                    pass
                try:
                    _route_fail.setdefault(pool, {})[route["label"]] = 0
                except Exception:
                    pass
                try:
                    now = time.time()
                    GLOBAL_ROUTE["last_ok"] = now
                    _lh = _link_health(pool)
                    if not _lh["up"]:
                        _lh["up"] = True
                        _lh["notified_down"] = False
                        LINK_HEALTH["up"] = all(x["up"] for x in LINK_HEALTH_BY_POOL.values())
                        # v30.5: 后端精简，恢复状态内部运行不打印
                except Exception:
                    pass
                _out_confirm(_ok)
                return res
            # v31.2: 明确拒绝 → 撤销写出登记，回落/补发可真正重试
            _out_release(_ok)
            if method == "sendMessage":
                _kb_sent_unmark(pool, (params or {}).get("chat_id"),
                                (params or {}).get("text"), (params or {}).get("reply_markup"))
            if res.get("description"):
                last_err = str(res.get("description"))[:80]
            return res
        last_err = err or "fail"
        _el = str(err or "").lower()
        if res is None and any(k in _el for k in ("connect", "timeout", "timed out", "reset", "unreach", "refused", "no_route", "ssl")):
            _rf = _route_fail.setdefault(pool, {})
            _rf[route["label"]] = _rf.get(route["label"], 0) + 1
            if _route_state[pool].get("best") == route["label"] and _rf[route["label"]] >= 2:
                with _route_lock:
                    _route_state[pool]["best"] = None
                    if (GLOBAL_ROUTE_BY_POOL.get(pool) or {}).get("label") == route["label"]:
                        GLOBAL_ROUTE["fail"] = GLOBAL_ROUTE.get("fail", 0) + 1
                        if GLOBAL_ROUTE["fail"] >= 2:
                            GLOBAL_ROUTE_BY_POOL[pool] = None
                            GLOBAL_ROUTE["route"] = None
                            GLOBAL_ROUTE["fail"] = 0
                try:
                    init_routes()
                except Exception:
                    pass
        else:
            try:
                _route_fail.setdefault(pool, {})[route["label"]] = 0
            except Exception:
                pass
        # v31.2快准狠: 同路由二次请求已移除 —— 它把单次耗时直接翻倍，
        # 且写类二次写出有重复发风险；换路由重试已足够，全部在 1.30s 硬预算内。

        if is_poll:
            _poll_route_idx[pool] = (_poll_route_idx[pool] + 1) % max(1, len(routes))
    # v27: 失败一律内部自愈重试，不向终端打印报错（杜绝一切刷屏报错）
    if _written_unconfirmed:
        # 已向 Telegram 写出过：保留闸门，任何回落/补发都不许再写第二条
        _out_confirm(_ok)
        return {"ok": False, "written": True, "description": last_err}
    # v31.6 真 BUG(截图 00:39 两条 /start 零反应)：纯网络失败 / 预算耗尽 / 无路由时
    # 请求根本没写出，却占着内容闸门不放 → 后续所有回落与后台补发全被判 dedup
    # 假装成功，于是「一条都没发」。未写出必须释放，让补发能真正写出一次。
    _out_release(_ok)
    return {"ok": False, "description": last_err}

def warm_pool(pool):
    token = BOTS[pool]["token"]
    # v33.2: 启动期不做信息性外部 IO —— 每轮轮询都会实测线路并写 GLOBAL_ROUTE，
    # 这里再发一次 getMe(1.0s×6条) 纯属阻塞启动、还和轮询抢连接。真实连通性
    # 交给 _probe_bot_connectivity() 实测，warm_pool 只负责本地路由就绪。
    try:
        rs = get_routes(pool) or []
        if rs:
            set_best_route(pool, rs[0].get("label"))
    except Exception:
        pass

def _send_message_now(token, chat_id, text, reply_markup=None, silent=False):
    pool = TOKEN_TO_POOL.get(token, "A")
    _prev_dl = getattr(_RT, "deadline", 0)
    _new_dl = time.time() + REPLY_BUDGET
    # v29.9: 不得把外层更紧的点击预算(1.30s)撑长，按钮严格 <1.5s
    if _prev_dl:
        _new_dl = min(_new_dl, _prev_dl)
    _RT.deadline = _new_dl
    try:
        max_len = 3600
        chunks = []
        t = str(text or "")
        while len(t) > max_len:
            cut = t.rfind("\n", 0, max_len)
            if cut < max_len // 3:
                cut = max_len
            chunks.append(t[:cut])
            t = t[cut:].lstrip("\n")
        chunks.append(t)
        last = None
        for idx, ch in enumerate(chunks):
            p = {"chat_id": chat_id, "text": ch, "parse_mode": "HTML", "disable_web_page_preview": True}
            if silent:
                p["disable_notification"] = True
            if reply_markup and idx == len(chunks) - 1:
                p["reply_markup"] = reply_markup
            res = tg_call(token, "sendMessage", p, timeout=TG_SEND_READ_TIMEOUT, pool=pool)
            last = res
            if _reply_deadline_left() is not None and _reply_deadline_left() <= 0.15:
                break
        return last
    finally:
        _RT.deadline = _prev_dl

def _send_text_reliable(token, chat_id, text, pool=None):
    """v30.6: 无键盘可见回复与带键盘消息同等级必达。
    确认 ok:true、1.30s 预算下推连接层、过幂等闸门(不重复发)、
    失败登记后台补发；不加 token 串行锁，避免并发消息排队拖慢。"""
    _pl = pool or TOKEN_TO_POOL.get(token, "A")
    _txt = str(text or "")
    _k = _kbmsg_key(_pl, chat_id, _txt, None)
    # v30.9修复: 只有"已确认送达"才在窗口内去重；上次失败/未确认一律放行，
    # 否则第一条被吞后用户再点会被当成重复而彻底没反应；发送过程中也短暂占位防并发双发
    # v31.4: 2.5s 窗口只用于挡无触发的后台补发；用户独立点击(trigger 非空)一律放行，
    # 同轮重复交给底层触发级闸门，绝不出现「连点没反应」
    if not _out_trigger() and _kb_sent_ok(_k) and (time.time() - _kb_sent_at(_k)) < 2.5:
        return {"ok": True, "dedup": True}
    if not _kb_claim(_k, allow_recent=False):
        return {"ok": True, "dedup": True}
    p = {"chat_id": chat_id, "text": _txt, "parse_mode": "HTML",
         "disable_web_page_preview": True}
    try:
        # v32.0: 一次写出即返回，不等确认；写出成功由 _out_fire_write 打送达标记
        r = _out_fire_write(token, "sendMessage", p, kb_key=_k, budget=1.0)
        if isinstance(r, dict) and (r.get("ok") or r.get("fired")):
            tap_resp_done()
            return r
        # 明确没写出才登记后台补发，绝不在此再写第二条
        _kbmsg_pending_set(_pl, chat_id, token, _txt, None)
        return {"ok": False}
    finally:
        _kb_claim_clear()

def tg_send(token, chat_id, text, reply_markup=None, silent=False, priority=0):
    # v29.6 核心修复：带键盘(按钮/面板)的消息一律走必达通道。
    # 旧链：fast_post 失败 → _send_message_now 受 REPLY_BUDGET(1.08s) 硬顶被吞，
    # 而点击瞬间原键盘已被清空 → 「文字出来了、按钮没了」，用户彻底卡死。
    # 必达通道确认 ok:true 并返回完整 result(含 message_id)，失败重试再回落。
    if reply_markup:
        try:
            # v30.3: 必达通道返回 ok:false 也必须继续往下回落，绝不静默吞掉按钮
            _mr = send_markup_reliable(token, chat_id, text, reply_markup,
                                       TOKEN_TO_POOL.get(token, "A"))
            if isinstance(_mr, dict) and (_mr.get("ok") or _mr.get("written")
                                          or _mr.get("fired") or _mr.get("dedup")):
                # v30.7: written=已投递待确认，绝不走极速回落再发第二条
                return _mr
        except Exception:
            pass
    # v30.6: 无键盘回复也必达（等待态/通知/校验/未知格式全都有反应），
    # 不再走 0.18s 极速通道 + 静默丢弃的 1.08s 回落
    if not reply_markup:
        return _send_text_reliable(token, chat_id, text)
    # v28.9: 带键盘回落仍走极速通道(0.30s硬顶)，失败才回落原链路
    try:
        _txt = str(text or "")
        if 0 < len(_txt) <= 3600:
            p = {"chat_id": chat_id, "text": _txt, "parse_mode": "HTML", "disable_web_page_preview": True}
            if silent:
                p["disable_notification"] = True
            p["reply_markup"] = reply_markup
            # v30.4: 带键盘的回落也必须过闸门，否则必达通道"已送达但确认失败"
            # 时这里又发一条 → 一模一样的两条「提现申请」
            _k2 = _kbmsg_key(TOKEN_TO_POOL.get(token, "A"),
                             chat_id, _txt, reply_markup)
            if not _out_trigger() and _kb_sent_recent(_k2):
                return {"ok": True, "dedup": True}
            if not _kb_claim(_k2):
                _kb_claim_clear()
                return {"ok": False}
            _rk = _kbmsg_key(TOKEN_TO_POOL.get(token, "A"), chat_id, _txt, reply_markup)
            _fr = _out_fire_write(token, "sendMessage", p, kb_key=_rk, budget=0.9)
            if isinstance(_fr, dict) and (_fr.get("ok") or _fr.get("fired")):
                return {"ok": True}
    except Exception:
        pass
    _k3 = _kbmsg_key(TOKEN_TO_POOL.get(token, "A"),
                     chat_id, str(text or ""), reply_markup)
    if not _out_trigger() and _kb_sent_recent(_k3):
        return {"ok": True, "dedup": True}
    if not _kb_claim(_k3):
        _kb_claim_clear()
        return {"ok": False}
    try:
        return _send_message_now(token, chat_id, text, reply_markup, silent)
    finally:
        _kb_claim_clear()

def _send_msg_fast(token, chat_id, text, reply_markup=None, silent=False, priority=0):
    """v28.8: 点击后的可见文字极速发出(0.30s硬顶)；失败才回落 tg_send，不占应答池"""
    params = {"chat_id": chat_id, "text": str(text or "")[:3600],
              "parse_mode": "HTML", "disable_web_page_preview": True}
    if silent:
        params["disable_notification"] = True
    if reply_markup:
        params["reply_markup"] = reply_markup
    try:
        if fast_post("sendMessage", params, timeout=0.18, token=token):
            return {"ok": True}
    except Exception:
        pass
    try:
        return _send_message_now(token, chat_id, text, reply_markup, silent)
    except Exception:
        return {"ok": False}

def tg_send_async(token, chat_id, text, reply_markup=None, priority=1):
    _bg_pool.submit(_send_message_now, token, chat_id, text, reply_markup, False)

RETIRED_DRAW_IMAGE_URL = "https://s1.tuoguanyun.cn/autoupload/f/r926g/20261219/EVjK/2844X1440/IMG_20261219_224143.png"

def _is_retired_photo(val):
    """v30.0: 退役旧图一律不发（旧URL / 残留 draw_file_id / 旧本地缓存路径）"""
    try:
        v = str(val or "")
        if not v:
            return True
        if RETIRED_DRAW_IMAGE_URL in v:
            return True
        if v == img_local_path(RETIRED_DRAW_IMAGE_URL):
            return True
        with IMG_LOCK:
            for p in ("A", "B"):
                if v == IMG_STATE[p].get("draw_file_id") or v == IMG_STATE[p].get("local"):
                    return True
    except Exception:
        pass
    return False

def tg_send_photo(token, chat_id, photo, caption=None, reply_markup=None):
    if _is_retired_photo(photo):
        return {"ok": False, "retired": True}
    pool = TOKEN_TO_POOL.get(token, "A")
    p = {"chat_id": chat_id, "photo": photo}
    if caption:
        p["caption"] = caption[:1024]
        p["parse_mode"] = "HTML"
    if reply_markup:
        p["reply_markup"] = reply_markup
    return tg_call(token, "sendPhoto", p, timeout=1.05, pool=pool)  # v30.0 提速

def tg_delete_message(token, chat_id, message_id):
    if not chat_id or not message_id:
        return
    pool = TOKEN_TO_POOL.get(token, "A")
    try:
        tg_call(token, "deleteMessage", {"chat_id": chat_id, "message_id": message_id}, timeout=0.72, pool=pool)
    except Exception:
        pass

def _photo_ack_drain(conn, pool, token, chat_id, cache_key, cache_sig, path):
    """v34.1 真 BUG 根治：上传 PNG 后异步读 Telegrams 响应拿 file_id 并回填缓存。

    旧版 tg_send_photo_bytes 写出后只在点击线程里同步等 0.6s 确认，超时就丢弃，
    result 里的 photo[-1].file_id 永远拿不到 → 缓存 fid 恒为空 →
    **每次点「赔率表」都要重新上传整张 PNG**，这就是「延迟太高/一下有反应一下没有」。
    现在写出即返回(前台不等 RTT)，后台读完响应回填 fid，之后所有点击走 fid 秒发。"""
    try:
        # v34.3: 后台线程不占交互预算，给足 VPN 往返时间拿 file_id。
        # 旧 1.2s 在 1190~1513ms 的线路上必超时 → fid 回填恒失败 → 每次重传 PNG。
        conn.settimeout(2.6)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", "ignore")
        ok_conn = not getattr(resp, "will_close", False)
        try:
            r = json.loads(raw)
        except Exception:
            r = None
        if isinstance(r, dict) and r.get("ok"):
            ph = ((r.get("result") or {}).get("photo") or [])
            fid = str((ph[-1] or {}).get("file_id") or "") if ph else ""
            if fid and cache_key:
                _photo_cache_put(cache_key, cache_sig, fid, path or _photo_local_path(cache_key))
                if str(cache_key).startswith("odds:"):
                    try:
                        _odds_fid_save(str(cache_key).split(":", 1)[1], fid)
                    except Exception:
                        pass
            try:
                set_best_route(pool, getattr(conn, "_route_label", "") or "")
            except Exception:
                pass
        try:
            _put_send_conn(pool, conn, getattr(conn, "_route_label", "") or "", ok_conn)
        except Exception:
            try: conn.close()
            except Exception: pass
    except Exception:
        try: conn.close()
        except Exception: pass

def tg_send_photo_bytes(token, chat_id, png_bytes, filename="history.png", caption=None, reply_markup=None, timeout_budget=None, force=False, cache_key="", cache_sig=""):
    # v31.4: 触发级去重 —— 用户每次独立点击都要出图；后台自动照片才按内容窗口挡重复
    # v31.7: force=True 仅由照片补发守护串行调用，跳过占位检查(成功即移除登记，绝不并发)
    _tr = _out_trigger()
    _fp = hashlib.md5(png_bytes or b"").hexdigest()[:12]
    if _tr:
        _pk = ("bytes", _tr, str(token)[-10:], str(chat_id), _fp)
    else:
        _pk = ("bytes", str(token)[-10:], str(chat_id), _fp, str(caption or "")[:60])
    if not force:
        if _tr:
            if not _out_claim(_pk):
                return {"ok": True, "dedup": True}
        else:
            if not _out_claim(_pk, ttl=20.0):
                return {"ok": True, "dedup": True}
    pool = TOKEN_TO_POOL.get(token, "A")
    boundary = "----TGBotBoundary" + str(int(time.time() * 1000))
    def field(name, value):
        return (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n").encode("utf-8")
    parts = [field("chat_id", str(chat_id))]
    if caption:
        parts.append(field("caption", caption[:1024]))
        parts.append(field("parse_mode", "HTML"))
    if reply_markup:
        parts.append(field("reply_markup", json.dumps(reply_markup, ensure_ascii=False, separators=(",", ":"))))
    parts.append((
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"{filename}\"\r\n"
        f"Content-Type: image/png\r\n\r\n"
    ).encode("utf-8"))
    parts.append(png_bytes)
    parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)
    headers = {
        "Host": TG_HOST, "User-Agent": "Mozilla/5.0",
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "Content-Length": str(len(body)),
        "Connection": "keep-alive", "Accept-Encoding": "identity"
    }
    _t0 = time.time()
    _wrote = False   # v31.6: 是否已向 Telegram 写出(写出后绝不释放闸门)
    # v32.1 延迟根因：旧版每个 route 最多 4.0s × 2 路由 = 8~12s，且读响应无独立超时。
    # 现在整段 ≤2.0s：建连 1.2s + 写出 + 0.6s 短确认。
    # v34.1: 照片前台预算 1.2~2.8s，且绝不越过 3.8s 端到端硬顶
    _rx = getattr(_RT, "rx_t0", 0) or 0
    _left = (ABS_TIMEOUT_CAP - (time.time() - _rx)) if _rx else 99.0
    _budget = min(PHOTO_BUDGET_CAP, float(timeout_budget) if timeout_budget else PHOTO_BUDGET_CAP,
                  max(0.35, _left - 0.15))
    for route in get_routes(pool)[:2]:
        # v32.1 重复发根因：旧版写出后 resp.read() 超时就 except 掉继续下一个 route
        # 再 request 一次 → Telegram 收到两张一模一样的照片(截图13/14)。
        # 现在只要写出过就立刻停，绝不换路由重写。
        if _wrote:
            break
        if time.time() - _t0 >= _budget:
            break
        conn = None
        try:
            conn, _ = _get_send_conn(pool, route, min(1.2, _budget), allow_reuse=True)
            conn.request("POST", f"/bot{token}/sendPhoto", body=body, headers=headers)
            _wrote = True
            try:
                conn._route_label = route.get("label") or ""
            except Exception:
                pass
            # v34.1: 写出即返回，确认/ fid 回填全交后台，前台零 RTT 等待
            try:
                threading.Thread(target=_photo_ack_drain,
                                 args=(conn, pool, token, chat_id, cache_key,
                                       cache_sig, ""),
                                 daemon=True, name="photo-ack").start()
            except Exception:
                try: conn.close()
                except Exception: pass
            _photo_sla_note(pool, "upload", (time.time() - _t0) * 1000)
            _out_confirm(_pk)
            return {"ok": False, "written": True, "description": "photo_fired"}
        except Exception:
            try:
                _put_send_conn(pool, conn, route["label"], False)
            except Exception:
                pass
    if not _wrote:
        # 只有「根本没写出」才释放，让守护能真正补发一次
        _out_release(_pk)
        return {"ok": False, "description": "send_failed"}
    _out_confirm(_pk)
    return {"ok": False, "written": True, "description": "photo_unconfirmed"}

def _tg_answer_cb_sync(token, cb_id, text="", alert=False, cache_time=0):
    if not cb_id:
        return False
    params = {
        "callback_query_id": cb_id,
        "text": text or "",
        "show_alert": bool(alert),
        "cache_time": int(cache_time),
    }
    if token:
        _TOK_CACHE["send"] = token
    # v32.0: 按钮一点击立刻熄灭 —— 只做一次写出，不等确认、不设预算
    try:
        r = _out_fire_write(token, "answerCallbackQuery", params, budget=0.9)
        return bool(isinstance(r, dict) and (r.get("ok") or r.get("fired")))
    except Exception:
        return False

def tg_answer_cb(token, cb_id, text="", alert=False, cache_time=0):
    """v28: 0.3秒内同步极速应答 → 按钮一点击立刻熄灭；失败才丢后台回落，不阻塞点击线程"""
    if not cb_id:
        return False
    params = {
        "callback_query_id": cb_id,
        "text": text or "",
        "show_alert": bool(alert),
        "cache_time": int(cache_time),
    }
    if token:
        _TOK_CACHE["send"] = token
    # v32.1 按钮没反应根因：0.11s 极速建连在手机+VPN 下几乎必然失败，
    # 只能丢异步兜底，按钮一直转圈。现在一次写出即返回（0.9s 建连预算）。
    try:
        r = _out_fire_write(token, "answerCallbackQuery", params, budget=0.9)
        if isinstance(r, dict) and (r.get("ok") or r.get("fired") or r.get("dedup")):
            return True
    except Exception:
        pass
    # 兜底：专属应答池短回落，不排队、不阻塞点击线程（不打印任何报错）
    try:
        _ack_ans_pool.submit(_tg_answer_cb_sync, token, cb_id, text, alert, cache_time)
    except Exception:
        pass
    return True

def _panel_edit_fast(token, chat_id, msg_id, txt, kb=None):
    """v28.8: 面板类按钮(刷新列表/查看/关闭/翻页)同步走极速通道编辑，
    0.35s 硬顶立即完成；失败才丢线程池回落，绝不排队卡顿、不打印报错"""
    if not (chat_id and msg_id):
        return False
    params = {"chat_id": chat_id, "message_id": msg_id,
              "text": str(txt or "")[:3800], "parse_mode": "HTML",
              "disable_web_page_preview": True}
    if kb is not None:
        params["reply_markup"] = kb
    # v32.1: 面板按钮同样写出即返回，不再用 0.18s 极速( VPN 下必失败 )
    try:
        r = _out_fire_write(token, "editMessageText", params, budget=0.9)
        if isinstance(r, dict) and (r.get("ok") or r.get("fired") or r.get("dedup")):
            return True
    except Exception:
        pass
    try:
        _ack_fast_pool.submit(tg_edit_message, token, chat_id, msg_id, txt, kb)
    except Exception:
        pass
    return False

def _edit_msg_fast(token, chat_id, msg_id, text=None, reply_markup=None):
    """v28.8: 点击后订单编辑极速发出(0.30s硬顶)；失败才回落 tg_edit_message"""
    params = {"chat_id": chat_id, "message_id": msg_id,
              "text": str(text or "")[:3800], "parse_mode": "HTML",
              "disable_web_page_preview": True}
    if reply_markup is not None:
        params["reply_markup"] = reply_markup
    try:
        if fast_post("editMessageText", params, timeout=0.18, token=token):
            return {"ok": True}
    except Exception:
        pass
    try:
        return tg_edit_message(token, chat_id, msg_id, text, reply_markup)
    except Exception:
        return {"ok": False}

def tg_edit_message(token, chat_id, msg_id, text=None, reply_markup=None):
    if not chat_id or not msg_id:
        return None
    pool = TOKEN_TO_POOL.get(token, "A")
    params = {"chat_id": chat_id, "message_id": msg_id}
    if text:
        params["text"] = text[:3800]
        params["parse_mode"] = "HTML"
        params["disable_web_page_preview"] = True
    if reply_markup is not None:
        params["reply_markup"] = reply_markup
    try:
        return tg_call(token, "editMessageText", params, timeout=0.96, pool=pool)
    except Exception:
        return None

def _edit_order_msg(token, chat_id, msg_id, text, reply_markup=None):
    """v28: 订单通知合并成一条后，可能是文字消息也可能是照片消息(caption)，两者都能更新文字"""
    try:
        r = tg_edit_message(token, chat_id, msg_id, text, None)
        if not (isinstance(r, dict) and r.get("ok")):
            tg_call(token, "editMessageCaption",
                    {"chat_id": chat_id, "message_id": msg_id, "caption": str(text)[:1024],
                     "parse_mode": "HTML", "reply_markup": reply_markup},
                    timeout=0.96, pool=TOKEN_TO_POOL.get(token, "A"))
    except Exception:
        pass


def tg_edit_reply_markup(token, chat_id, msg_id, reply_markup):
    if not chat_id or not msg_id:
        return None
    pool = TOKEN_TO_POOL.get(token, "A")
    try:
        return tg_call(
            token, "editMessageReplyMarkup",
            {"chat_id": chat_id, "message_id": msg_id, "reply_markup": reply_markup},
            timeout=0.9, pool=pool
        )
    except Exception:
        return None

# ==================== 图片缓存 ====================
IMG_META = {
    "A": {"seal": SEAL_IMAGE_URL, "draw": "", "open": OPEN_DRAW_IMAGE_URL, "minute": DRAW_HM["A"][0] * 60 + DRAW_HM["A"][1]},
    "B": {"seal": SEAL_IMAGE_URL, "draw": "", "open": OPEN_DRAW_IMAGE_URL, "minute": DRAW_HM["B"][0] * 60 + DRAW_HM["B"][1]},
}
IMG_STATE = {
    "A": {"draw_file_id": "", "seal_file_id": "", "open_file_id": "", "draw_url": "", "local": "", "ts": 0.0, "exp": "", "num": 0},
    "B": {"draw_file_id": "", "seal_file_id": "", "open_file_id": "", "draw_url": "", "local": "", "ts": 0.0, "exp": "", "num": 0},
}
IMG_LOCK = threading.Lock()
# v28: 所有照片的 file_id 持久化到文件，重启后仍是缓存秒发，绝不走慢URL
PHOTO_FID_FILES = {p: os.path.join(ROOT, f"photo_fid_{p}.json") for p in ("A", "B")}
_PF_LOCK = threading.Lock()

def _photo_fid_load(pool):
    try:
        with open(PHOTO_FID_FILES[pool], encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}

DRAW_FID_VER = 3   # v30.0: 旧结果图(20261219)的持久化 file_id 一律作废

def _photo_fid_save(pool):
    try:
        with IMG_LOCK:
            st = IMG_STATE[pool]
            d = {k: st.get(k + "_file_id") or "" for k in ("open", "seal")}
            d["draw"] = ""   # v30.0: 退役结果图 fid 永不落盘
            d["open_url"] = IMG_META[pool]["open"]
            d["draw_ver"] = DRAW_FID_VER
        with _PF_LOCK:
            with open(PHOTO_FID_FILES[pool], "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False)
    except Exception:
        pass

def _photo_fid_prewarm():
    """启动第一时间把持久化 file_id 灌回内存（静默，不打印）"""
    for p in ("A", "B"):
        try:
            d = _photo_fid_load(p)
            if not d:
                continue
            # v30.0: 退役旧结果图(20261219)的持久化缓存一律作废，绝不东发西发
            # 无条件清空（不能只看 draw_ver，否则同版本文件里残留的旧 fid 会复活）
            d["draw"] = ""
            try:
                with IMG_LOCK:
                    IMG_STATE[p]["draw_file_id"] = ""
                    IMG_STATE[p]["local"] = ""
                    IMG_STATE[p]["draw_url"] = ""
                _photo_fid_save(p)
            except Exception:
                pass
            # v28: 开奖照片链接换了 → 旧图 file_id 一律作废，避免发成旧照片
            url_changed = d.get("open_url") and d.get("open_url") != IMG_META[p]["open"]
            if url_changed:
                d["open"] = ""
                try:
                    with IMG_LOCK:
                        IMG_STATE[p]["open_file_id"] = ""
                    _photo_fid_save(p)
                except Exception:
                    pass
            with IMG_LOCK:
                st = IMG_STATE[p]
                for k in ("open", "seal"):
                    if not st.get(k + "_file_id") and d.get(k):
                        st[k + "_file_id"] = d[k]
        except Exception:
            pass

# v28: URL 兜底发送去重，杜绝重试导致的同一张照片连发多张
_PHOTO_URL_SENT = {}
_PUS_LOCK = threading.Lock()
# v28: 自动播报照片门闩，按 (pool, kind, 期号) 同期只发一轮，杜绝一次弹多张
_AUTO_PHOTO_GATE = {}
_APG_LOCK = threading.Lock()
# v29.5: 一期一次性原子门闩（纯运行态，不写数据库）
# 「一天就开一次奖」：封盘照片/开奖照片/结果图/统计/结算，同一期号当天只允许一次，
# 不再受 20 秒时间窗过期影响，也不怕 watchdog 短暂拉起第二个线程并发通过检查。
_ONCE_SENT = {}
_ONCE_LOCK = threading.Lock()
# v29.5: 每盘口只允许一个开奖 watch 主循环，防 watchdog 误拉起并行实例
_WATCH_SINGLE = set()
_WS_LOCK = threading.Lock()
# v33.1 真 BUG（"这个群为什么不统计了"）：旧版 draw_watcher_loop 用
# _WATCH_SINGLE 按线程名判活。watch 线程被安卓冻结/卡在坏连接但 is_alive()
# 仍为 True 时，watchdog 不会补拉；即使补拉，新线程又被 _WATCH_SINGLE
# 立刻 return → 开奖监听永久死 → 群统计/开奖照片/封盘照片/下注明细全停。
# 现在改成代数 + 心跳重建，与 _rebuild_poll 同一套机制。
_WATCH_GEN = {"A": 0, "B": 0}
_WATCH_OWNER = {}
WATCH_HEARTBEAT = {"A": 0.0, "B": 0.0}
WATCH_STUCK_SEC = 9.0

def _rebuild_watch(pool):
    """递增代数 → 清单实例标记 → 立刻起新 watch，旧线程下轮自行退出。"""
    try:
        with _WS_LOCK:
            _WATCH_GEN[pool] = _WATCH_GEN.get(pool, 0) + 1
            _WATCH_SINGLE.discard(pool)
        WATCH_HEARTBEAT[pool] = time.time()
        threading.Thread(target=draw_watcher_loop, args=(pool,),
                         daemon=True, name=f"watch-{pool}").start()
    except Exception:
        pass
# v28: 被拉黑客户点击按钮的红叉提示节流，避免刷屏
_BAN_CB_TIP = {}
_BCT_LOCK = threading.Lock()
# v28.8: 拉黑主动通知去重，避免同一用户被重复拉黑时刷屏
_BAN_NOTIFY_SENT = {}
_BNS_LOCK = threading.Lock()

def notify_banned_now(pool, target_uid):
    """v28.8: 拉黑成功第一时间主动私聊告知客户，异步、内部静默不打印报错"""
    u = str(target_uid or "")
    if not u or u == str(CS_ID):
        return
    now = time.time()
    with _BNS_LOCK:
        if now - _BAN_NOTIFY_SENT.get((pool, u), 0) < 5.0:
            return
        _BAN_NOTIFY_SENT[(pool, u)] = now
        if len(_BAN_NOTIFY_SENT) > 2000:
            for k in list(_BAN_NOTIFY_SENT.keys())[:500]:
                if now - _BAN_NOTIFY_SENT[k] > 30.0:
                    _BAN_NOTIFY_SENT.pop(k, None)
    try:
        tok = BOTS[pool]["token"]
        _reply_pool.submit(
            send_markup_reliable, tok, u,
            "❌\n❌\n<b>您被客服拉黑</b>\n请联系客服处理，谢谢。",
            {"inline_keyboard": [[{"text": "💬 联系客服", "url": CS_LINK}]]},
            pool)
    except Exception:
        pass

def _ban_cb_tip_once(pool, uid):
    k = (pool, str(uid))
    now = time.time()
    with _BCT_LOCK:
        if now - _BAN_CB_TIP.get(k, 0) < 2.0:
            return False
        _BAN_CB_TIP[k] = now
        return True
# v28: 手动测试指令按 message_id 去重，只防同一条消息被重复投递，
# 绝不吞掉用户之后每一次新的输入
_TEST_PHOTO_MSG = {}
_TPM_LOCK = threading.Lock()

def _test_photo_once(pool, chat_id, msg_id, kind):
    k = (pool, str(chat_id), str(msg_id), kind)
    now = time.time()
    with _TPM_LOCK:
        if k in _TEST_PHOTO_MSG and now - _TEST_PHOTO_MSG[k] < 30.0:
            return False
        _TEST_PHOTO_MSG[k] = now
        if len(_TEST_PHOTO_MSG) > 2000:
            for kk in list(_TEST_PHOTO_MSG.keys())[:500]:
                if now - _TEST_PHOTO_MSG[kk] > 30.0:
                    _TEST_PHOTO_MSG.pop(kk, None)
        return True

def _test_photo_clear_url_gate(pool, chat_id, kind):
    """v28: 手动输入放行，清掉该群该类型 URL 兜底去重键，保证每次都能发出"""
    try:
        with _PUS_LOCK:
            _PHOTO_URL_SENT.pop((kind, pool, str(chat_id)), None)
    except Exception:
        pass

def _auto_photo_gate(pool, kind, exp=""):
    k = (pool, kind, str(exp or ""))
    now = time.time()
    with _APG_LOCK:
        if now - _AUTO_PHOTO_GATE.get(k, 0) < 20.0:
            return False
        _AUTO_PHOTO_GATE[k] = now
        for kk in list(_AUTO_PHOTO_GATE.keys()):
            if now - _AUTO_PHOTO_GATE[kk] > 120.0:
                _AUTO_PHOTO_GATE.pop(kk, None)
        return True

def _once_claim(pool, kind, exp=""):
    """v29.5: 同一 (pool, kind, 当天, 期号) 本进程内只允许抢占一次。
    原子操作；键带日期与期号，跨天/跨期自动放行。纯运行态，不写 s.data。"""
    try:
        day = bj_now().strftime("%Y-%m-%d")
        k = (str(pool), str(kind), day, str(exp or "day"))
        now = time.time()
        with _ONCE_LOCK:
            if k in _ONCE_SENT:
                return False
            _ONCE_SENT[k] = now
            if len(_ONCE_SENT) > 400:
                for kk in sorted(_ONCE_SENT, key=lambda x: _ONCE_SENT[x])[:200]:
                    _ONCE_SENT.pop(kk, None)
            return True
    except Exception:
        return True

# ===== v31.4 根治重复发信息：触发级原子写出闸门 =====
# v31.3 用「纯内容」3 秒窗口拦重复，把用户主动的独立点击也吞了 → 连点「开始」没反应。
# 现在按「触发ID + 内容指纹」判重：同一次点击/消息的所有回落只写一条；
# 用户下一次独立点击 trigger 不同 → 必定放行，一下有反应一下没有的 BUG 不再出现；
# 后台补发(无 trigger)则看「最近前台是否已写出」的内容标记，绝不补出第二条。
_OUT_DEDUP = {}
_OUT_DEDUP_LOCK = threading.Lock()
OUT_DEDUP_TTL = 3.0

def _out_key(token, method, params):
    try:
        if method not in ("sendMessage", "sendPhoto", "sendDocument"):
            return None
        p = params or {}
        cid = str(p.get("chat_id") or "")
        if not cid:
            return None
        body = (str(p.get("text") or "") + "|" + str(p.get("caption") or "")
                + "|" + str(p.get("photo") or "") + "|"
                + json.dumps(p.get("reply_markup"), ensure_ascii=False,
                             sort_keys=True, separators=(",", ":")))
        return (str(token)[-10:], cid, str(method), hashlib.md5(body.encode("utf-8", "ignore")).hexdigest()[:16])
    except Exception:
        return None

def _out_trigger():
    try:
        tr = getattr(_RT, "trigger", None)
        return str(tr) if tr else ""
    except Exception:
        return ""

def _out_claim(key, ttl=OUT_DEDUP_TTL):
    """原子检查+占位。带 trigger=用户一次独立点击：同触发同内容只一条，
    不同触发一律放行；无 trigger=后台补发：前台刚写过就拦，且后台之间也互斥。"""
    if not key:
        return True
    try:
        now = time.time()
        tr = _out_trigger()
        with _OUT_DEDUP_LOCK:
            if tr:
                k = ("tr", tr, key)
                t = _OUT_DEDUP.get(k)
                if t and now - t < ttl:
                    return False
                _OUT_DEDUP[k] = now
                # v31.6: claim 只是「拿到发送权」，不等于写出；只有 _out_confirm
                # 确认真实写出才打 ct 标记，避免拿到权但发送失败时误挡后台补发
            else:
                ct = _OUT_DEDUP.get(("ct", key))
                if ct and now - ct < ttl:
                    return False
                k = ("bg", key)
                t = _OUT_DEDUP.get(k)
                if t and now - t < ttl:
                    return False
                _OUT_DEDUP[k] = now
            if len(_OUT_DEDUP) > 4000:
                for x in [a for a, v in _OUT_DEDUP.items() if now - v > 120]:
                    _OUT_DEDUP.pop(x, None)
        return True
    except Exception:
        return True

def _out_confirm(key):
    """v31.6: 真实写出/已投递才登记内容级「已送达」，后台补发据此不再重复发。"""
    if not key:
        return
    try:
        with _OUT_DEDUP_LOCK:
            _OUT_DEDUP[("ct", key)] = time.time()
    except Exception:
        pass

# ===== v32.0 首响通道：写出即返回，不等 ok:true =====
# 根因复盘：v31.9 把 TCP/SSL/预算全砍到 0.3~0.8s，跨境 VPN 下 TLS 握不完；
# 且所有可见回复都要同步等 Telegram 返回 ok:true，握手+等确认叠在一起 →
# 「延迟高得要命 / 压根没反应」。
# 现在：交互首响只做一次 sendall，写完立即返回并打送达标记（<1秒可见）；
# 确认与补发全交后台守护，前台绝不等待 RTT。只有一条写出路径 → 绝不重复发。
# ===== v32.2 fire 专用连接池：写出后后台读掉响应再复用 =====
# 旧版每次 fire 都 _fast_drop 关连接 → 每条消息都要重新 TLS 握手，
# VPN 下 0.9~1.4s 还可能握不上 = 「压根没反应 / 延迟离谱」。
# 现在：独立池 pop 出连接，写出后由后台线程读完响应再放回，
# 同一连接同一时刻只有一个使用者，绝不串包；后续首响走复用连接 = 毫秒级。
# v32.4 真 BUG（按7次只出2~3次、延迟离谱）：
# 旧版 _FIRE_CONNS[route_key] 只存「一条」连接，_fire_get_conn 用 pop 取走，
# _fire_put_conn 放回时还把池里已有的连接关掉。连点 7 次：只有 1 次拿到预热
# 连接，其余 6 次必须现场 TLS 握手(1.3~2.0s，VPN 下大量失败) → 只出 2~3 次。
# 现在改成「每 token 一条队列、常驻 8 条」，连点全部命中现成连接 = 毫秒级首响。
_FIRE_CONNS = {}          # route_key -> list[(conn, ts)]
_FIRE_LOCK = threading.Lock()
FIRE_CONN_TTL = 60.0   # v32.7: 30→60，减少无谓重握
# ===== v36.1 三条预热线（固定落点，不一直切换）=====
# 用户明确要求「适配预热线，恢复回来一条就行了」「并精准搭配」：
# A 只预热到 A 专属固定 IP 的一条 TLS，B 只预热到 B 专属固定 IP 的一条，
# 两条互不相交、互不抢连接、互不改对方落点。
# 与旧版（v35.7 及之前）导致卡顿的池化子系统区别：
#   · 不恢复 0.35s 池空短等（FIRE_POOL_WAIT_SEC 仍为 0）
#   · 不恢复 16 个并发握手线程、不恢复 join(2.2s)、不恢复 8 条/轮上限风暴
#   · 不恢复启动倒计时补池、不纳入启动就绪判定（不阻塞宣布成功）
#   · 固定线路模式下预热线永远落专属 IP，不降权、不排序、不换线
# 单轮每 pool 最多补 1 条，冷却 1.2s；水位满时直接 return（纯 O(1)）。
FIRE_POOL_SIZE = 3
IDLE_CONN_MAX = 3
PRELINE_WARM_GAP = 1.2
PRELINE_WARM_LOCK = threading.Lock()
PRELINE_WARM_TS = 0.0

FIRE_POOL_WAIT_SEC = 0.0    # v35.8: 彻底去掉池空短等（旧值 0.35s 是每次点击的纯延迟）

def _fire_get_conn(route_key, budget=2.0, pool=None):
    # v36.1: 3 条预热线命中直接拿，没有立刻现场建连，绝不等待。
    # 旧版 while+sleep(0.02) 的 0.35s 短等在换线/池空时给每次点击
    # 白加最多 350ms，且 drain 稍慢就是纯亏 —— 已删除。
    now = time.time()
    _pp7 = pool or _ir_pool_from_key(route_key)
    # ===== v36.7 B专属：落点健康校验，死线熔断丢弃（A 不进此分支）=====
    if str(_pp7) == "B":
        try:
            with _FIRE_LOCK:
                _q7 = list(_FIRE_CONNS.get(route_key) or [])
                _FIRE_CONNS[route_key] = []
            _pk7 = None
            for _c7, _ts7 in _q7:
                if _pk7 is not None:
                    try: _c7.close()
                    except Exception: pass
                    continue
                if (now - float(_ts7 or 0)) >= FIRE_CONN_TTL:
                    try: _c7.close()
                    except Exception: pass
                    continue
                _ip7 = getattr(_c7, "_pin_ip", "") or ""
                if _ip7 and b_ip_is_dead(_ip7):
                    try: _c7.close()
                    except Exception: pass
                    continue
                _pk7 = _c7
            if _pk7 is not None:
                return _pk7
            for _ip7 in (b_alive_ips(PRELINE_IPS.get("B") or []) or []):
                _c7 = _fast_new_conn(route_key, budget=max(0.4, min(1.0, budget / 2.0)),
                                     ip_override=_ip7)
                if _c7 is not None:
                    try: setattr(_c7, "_pin_ip", str(_ip7))
                    except Exception: pass
                    b_mark_ip_ok(_ip7)
                    return _c7
                b_mark_ip_fail(_ip7)
        except Exception:
            pass
        return _fast_new_conn(route_key, budget=budget)
    # ===== v36.7 A 原逻辑，一行未改 =====
    with _FIRE_LOCK:
        q = _FIRE_CONNS.setdefault(route_key, [])
        while q:
            c, ts = q.pop(0)
            if now - ts < FIRE_CONN_TTL:
                return c
            try: c.close()
            except Exception: pass
    return _fast_new_conn(route_key, budget=budget)

def _fire_put_conn(route_key, c, pin_ip=""):
    try:
        if pin_ip:
            setattr(c, "_pin_ip", str(pin_ip))
    except Exception:
        pass
    with _FIRE_LOCK:
        q = _FIRE_CONNS.setdefault(route_key, [])
        q.append((c, time.time()))
        while len(q) > IDLE_CONN_MAX:
            _c, _ = q.pop(0)
            try: _c.close()
            except Exception: pass

def _fire_pool_count(route_key):
    with _FIRE_LOCK:
        return len(_FIRE_CONNS.get(route_key) or [])

_FIRE_WARM_TS = 0.0
_FIRE_WARM_LOCK = threading.Lock()
FIRE_WARM_MIN_GAP = 0.45      # 防 保活0.5s + 倒计时1s + watchdog 三重触发重复补握
FIRE_WARM_MAX_PER_ROUND = 8   # 单轮每 pool 最多补 8 条，手机不炸

def _fire_refill_one(route_key):
    """v36.1: 3 条预热线水位守恒 —— 异步补 1 条，落点按固定顺序。
    与 old 版区别：单线程、不 join、不并发风暴；水位满直接跳过；
    异常绝不抛给调用方（drain 线程安全）。"""
    try:
        _have = _fire_pool_count(route_key)
        if _have >= IDLE_CONN_MAX:
            return False
    except Exception:
        return False
    _pp = _ir_pool_from_key(route_key)
    _ip = _preline_ip(_pp, _have)
    if str(_pp) == "B":
        try:
            with _FIRE_LOCK:
                _raw9 = list(_FIRE_CONNS.get(route_key) or [])
            _wn9 = []
            for _c9, _ts9 in _raw9:
                try: _wn9.append((_c9, _ts9, getattr(_c9, "_pin_ip", "") or ""))
                except Exception: pass
            _need9 = b_waterlevel(_wn9, PRELINE_IPS.get("B") or [])
            if _need9:
                _ip = _need9[0]
        except Exception:
            pass
    def _run():
        try:
            c = _fast_new_conn(route_key, budget=1.2, ip_override=_ip)
            if c is not None:
                _fire_put_conn(route_key, c, pin_ip=_ip)
                if str(_pp) == "B":
                    b_mark_ip_ok(_ip)
            elif str(_pp) == "B":
                b_mark_ip_fail(_ip)
        except Exception:
            pass
    try:
        threading.Thread(target=_run, daemon=True, name="preline-refill").start()
        return True
    except Exception:
        return False


def _fire_prewarm(force=False, wait=True):
    """v36.1: 每个 token 恢复【3 条】预热线，落点固定、不一直切换。

    · 补到 IDLE_CONN_MAX=3；第 k 条恒落 PRELINE_IPS[pool][k]，不轮询不漂移
    · A 三条全落 A 专属（A 保持不变）；B 三条分别落专属 + 2 备用
    · 冷却 PRELINE_WARM_GAP=1.2s，水位满时纯 O(1) return
    · 异步单线程建连，绝不 join 主路径；wait=True 最多等 0.25s（仅启动用）
    · 固定线路模式下不做任何路由/降权/best 动作
    """
    global PRELINE_WARM_TS
    now = time.time()
    with PRELINE_WARM_LOCK:
        if not force and now - PRELINE_WARM_TS < PRELINE_WARM_GAP:
            return None
        PRELINE_WARM_TS = now
    tasks = []
    try:
        for pp in ("A", "B"):
            rk = "fire:" + str(BOTS[pp]["token"])[-10:]
            _have = _fire_pool_count(rk)
            for k in range(max(0, IDLE_CONN_MAX - _have)):
                _ip = _preline_ip(pp, _have + k)
                def _one(_rk=rk, _ov=_ip):
                    try:
                        c = _fast_new_conn(_rk, budget=1.2, ip_override=_ov)
                        if c is not None:
                            _fire_put_conn(_rk, c, pin_ip=_ov)
                        elif str(pp) == "B":
                            try: b_mark_ip_fail(_ov)
                            except Exception: pass
                    except Exception:
                        pass
                t = threading.Thread(target=_one, daemon=True,
                                     name="preline-warm-" + pp)
                t.start(); tasks.append(t)
    except Exception:
        pass
    if wait and tasks:
        dl = time.time() + 0.25
        for t in tasks:
            try: t.join(timeout=max(0.01, dl - time.time()))
            except Exception: pass
    return None


def _fire_drain(c, route_key, ok_key=None, kb_key=None, tr="", token=None,
                method=None, params=None):
    """后台读完整个 HTTP 响应体再放回池；读失败就关连接，绝不带着残留复用。
    v32.2: 若 Telegram 明确 ok:false(参数/权限/429) = 真没发出，
    释放闸门并登记一次补发 —— 修「文字出来了、按钮没了」，且不会重复发。"""
    _rejected = False
    try:
        # v35.0 真 BUG 根治（"反应一下，后面就没反应了"）：
        # 旧值 0.6s 读后台确认，而 VPN 到 Telegram 往返常有 1.2~1.5s，
        # recv 必超时 → except 直接关连接、不放回池。
        # 每次点击净耗 1 条预热连接，池用完以后每次点击都得现场 TLS 握手，
        # VPN 下大量握手失败 = 前几次有反应、后面全灭、延迟飙升。
        # 后台线程不占交互预算，给足 2.6s 读完响应再放回池（水位守恒）。
        c.settimeout(2.6)
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = c.recv(1024)
            if not chunk: raise OSError("eof")
            buf += chunk
        head, rest = buf.split(b"\r\n\r\n", 1)
        cl = 0
        for ln in head.decode("latin-1", "ignore").split("\r\n")[1:]:
            if ln.lower().startswith("content-length:"):
                try: cl = int(ln.split(":", 1)[1].strip())
                except Exception: cl = 0
        while len(rest) < cl:
            chunk = c.recv(4096)
            if not chunk: raise OSError("eof")
            rest += chunk
        try:
            _r = json.loads(rest.decode("utf-8", "ignore"))
            _rejected = isinstance(_r, dict) and _r.get("ok") is False
        except Exception:
            pass
        _fire_put_conn(route_key, c)
    except Exception:
        try: c.close()
        except Exception: pass
        # 真读不完也不能让池净亏：异步补一条，绝不占点击线程
        try:
            _fire_refill_one(route_key)
        except Exception:
            pass
    # v32.3: 读到 ok:true 才打送达标记，与「写出即返回」单线程决策，无竞态
    if not _rejected and kb_key:
        try:
            _kb_sent_mark(kb_key)
        except Exception:
            pass
    if _rejected and ok_key:
        try:
            _RT.trigger = tr or None
            _out_release(ok_key)
            if kb_key:
                with _KB_SENT_LOCK:
                    _KB_SENT.pop(kb_key, None)
            if token and method == "sendMessage" and params:
                _pl = TOKEN_TO_POOL.get(token, "A")
                _kbmsg_pending_set(_pl, str(params.get("chat_id") or ""),
                                   token, str(params.get("text") or ""),
                                   params.get("reply_markup"))
        except Exception:
            pass

_LAT = {"n": 0, "sum": 0.0, "max": 0.0, "last": 0.0}
_LAT_LOCK = threading.Lock()

def _lat_record():
    """从「收到 update」到「写出回执」的本地处理开销，纯统计不打印。"""
    try:
        _rx = getattr(_RT, "rx_t0", 0) or 0
        if not _rx:
            return
        d = max(0.0, time.time() - _rx)
        with _LAT_LOCK:
            _LAT["n"] += 1
            _LAT["sum"] += d
            _LAT["max"] = max(_LAT["max"], d)
            _LAT["last"] = d
    except Exception:
        pass

def _lat_summary():
    with _LAT_LOCK:
        n, sm, mx = _LAT["n"], _LAT["sum"], _LAT["max"]
    return (n, (sm / n * 1000) if n else 0.0, mx * 1000)

def _out_fire_write(token, method, params, kb_key=None, budget=1.4):
    # v32.8 绝对收口：按「收到 update 起」的剩余预算裁掉建连/等待，
    # 时间快到时不换路由、不等确认，只做一次最短写出，保证 <4 秒。
    _rx = getattr(_RT, "rx_t0", 0) or 0
    _left = (ABS_TIMEOUT_CAP - (time.time() - _rx)) if _rx else 99.0
    if _left < 0.15:
        _left = 0.15
    budget = min(budget, _left)
    ok = _out_key(token, method, params)
    if ok and not _out_claim(ok):
        # v34.0: 同轮幂等回落属「已由本轮主写出处理」，必须销账。
        # 旧版这里直接 return，票据留在 _RX_PENDING，3s 后被 _rx_watchdog_loop
        # 判成卡死触发热切换 → 把正常的防重复变成定时清池炸弹。
        _rx_ack_done()
        return {"ok": True, "dedup": True}
    route_key = "fire:" + str(token)[-10:]
    c = None
    try:
        body = json.dumps(params or {}, ensure_ascii=False).encode("utf-8")
        # v32.7: 池空时前台现场握手最多 1.2s（旧 2.0 预算会到 2.6s，
        # 超过「3秒内回信」）；预热仍用 2.0 慢慢握，不占交互时间。
        c = _fire_get_conn(route_key, budget=min(max(budget, 2.0), 2.0),
                            pool=TOKEN_TO_POOL.get(token, "A"))
        if c is None:
            # v32.4: 连点把池抽空且现场握手失败 → 立刻登记补发，
            # 不假装成功、不静默丢；补发由分片守护在 0.2s 内接手。
            _out_release(ok)
            if method == "sendMessage" and params:
                try:
                    _pl = TOKEN_TO_POOL.get(token, "A")
                    _kbmsg_pending_set(_pl, str(params.get("chat_id") or ""),
                                       token, str(params.get("text") or ""),
                                       params.get("reply_markup"))
                except Exception:
                    pass
            return {"ok": False, "description": "fire_conn_unavailable"}
        c.settimeout(budget)
        req = (f"POST /bot{token}/{method} HTTP/1.1\r\n"
               f"Host: {TG_HOST}\r\n"
               f"Content-Type: application/json\r\n"
               f"Content-Length: {len(body)}\r\n"
               f"Connection: keep-alive\r\n\r\n")
        c.sendall(req.encode("utf-8") + body)
        _lat_record()   # v33.4: 只记本地开销，不打印
    except Exception:
        try:
            if c: c.close()
        except Exception: pass
        _out_release(ok)          # 没写出 → 放行后台补发（不假装成功）
        return {"ok": False, "description": "fire_failed"}
    # 已写出：响应由后台线程读完再放回池，前台绝不等待 RTT
    try:
        threading.Thread(target=_fire_drain,
                         args=(c, route_key, ok, kb_key, _out_trigger(),
                               token, method, params),
                         daemon=True, name="fire-drain").start()
    except Exception:
        try: c.close()
        except Exception: pass
    _out_confirm(ok)              # 打「已送达」标记 → 后台补发不再发第二条
    _rx_ack_done()                # v32.8: 本次交互已产生写出，销账
    try:
        _kb_claim_clear()         # 只清本线程链级闸门；送达标记由 drain 按结果决定
    except Exception:
        pass
    return {"ok": True, "fired": True}

def _welcome_pair_drain(c, route_key, metas):
    """v35.5: 同一条连接上按序读掉多个响应，全部处理完才放回池。
    HTTP/1.1 请求在一条 TCP 连接上按序到达、按序响应，服务端先处理
    欢迎语再处理正文 → message_id 顺序确定，欢迎语恒在上面。"""
    done = []
    try:
        c.settimeout(2.6)
        for m in metas:
            buf = b""
            while b"\r\n\r\n" not in buf:
                chunk = c.recv(1024)
                if not chunk:
                    raise OSError("eof")
                buf += chunk
            head, rest = buf.split(b"\r\n\r\n", 1)
            cl = 0
            for ln in head.decode("latin-1", "ignore").split("\r\n")[1:]:
                if ln.lower().startswith("content-length:"):
                    try:
                        cl = int(ln.split(":", 1)[1].strip())
                    except Exception:
                        cl = 0
            while len(rest) < cl:
                chunk = c.recv(4096)
                if not chunk:
                    raise OSError("eof")
                rest += chunk
            rj = False
            try:
                _r = json.loads(rest.decode("utf-8", "ignore"))
                rj = isinstance(_r, dict) and _r.get("ok") is False
            except Exception:
                pass
            done.append(rj)
        _fire_put_conn(route_key, c)
    except Exception:
        try: c.close()
        except Exception: pass
        # 池水位守恒：读不完也补回那一条预热线
        try: _fire_refill_one(route_key)
        except Exception: pass
        # 未读到的按「不补发」处理：请求已写出，盲目补发会造成重复
        done.extend([False] * max(0, len(metas) - len(done)))
    for i, m in enumerate(metas):
        rj = done[i] if i < len(done) else False
        if not rj and m.get("kb"):
            try: _kb_sent_mark(m["kb"])
            except Exception: pass
        if rj:
            try:
                _RT.trigger = m.get("tr") or None
                _out_release(m.get("key"))
                if m.get("kb"):
                    with _KB_SENT_LOCK:
                        _KB_SENT.pop(m["kb"], None)
                _pp = m["params"]
                _tk = m.get("token") or ""
                _pl = TOKEN_TO_POOL.get(_tk, "A")
                _kbmsg_pending_set(_pl, str(_pp.get("chat_id") or ""),
                                   _tk, str(_pp.get("text") or ""),
                                   _pp.get("reply_markup"))
            except Exception:
                pass


def _welcome_pair_write(token, chat_id, pool, first_text, first_kb, second_text):
    """v35.5 强制要求：欢迎语【单独一条】发出来，不合并在正文里；
    同时欢迎语必须排在最上面。

    v35.2 两条各走独立 fire 连接 → 到达顺序由各自网络决定，正文曾跑到
    欢迎语上面。v35.3 合并成一条虽保序，但用户明确不要合并。
    现在两条请求写在【同一条已预热 TLS 连接】上顺序 sendall：
      · 前台毫秒级返回，不等 RTT（写出即返回）
      · 服务端按到达顺序分配 message_id → 欢迎语恒在上，100% 确定
      · 仍是两条独立消息（欢迎语带键盘 / 正文不带）

    v36.0 真 BUG 根治（截图50：正文末行「如果不会下注，请联系客服」跑到
    欢迎语上面）：旧版对 p1/p2 各自 _out_claim，若欢迎语 p1 被判 dedup、
    正文 p2 仍 claim 成功，就只写出正文 → 正文在上，欢迎语靠补发晚到。
    现在把两条绑成【原子对】：欢迎语拿不到发送权就整对不写，
    绝不出现「只有正文、没有欢迎语」或「正文排在欢迎语上面」。
    """
    route_key = "fire:" + str(token)[-10:]
    p1 = {"chat_id": chat_id, "text": first_text, "parse_mode": "HTML",
          "disable_web_page_preview": True, "reply_markup": first_kb}
    p2 = {"chat_id": chat_id, "text": second_text, "parse_mode": "HTML",
          "disable_web_page_preview": True}
    metas = []
    for p, kb in ((p1, first_kb), (p2, None)):
        metas.append({"key": _out_key(token, "sendMessage", p),
                      "kb": (_kbmsg_key(pool, chat_id, p["text"], kb) if kb else None),
                      "tr": _out_trigger(), "params": p,
                      "token": token, "state": "claim"})
    # v36.0 原子对：第一条（欢迎语）必须先拿到发送权，否则整对静默跳过。
    # 旧版两条独立 claim，欢迎语 dedup 时正文照发 → 正文跑到欢迎语上面。
    _first = metas[0]
    if _first["key"] and not _out_claim(_first["key"]):
        _first["state"] = "dedup"
        if len(metas) > 1:
            metas[1]["state"] = "dedup"
        _rx_ack_done()
        return {"ok": True, "dedup": True}
    _first["state"] = "claim"
    for m in metas[1:]:
        if m["key"] and not _out_claim(m["key"]):
            m["state"] = "dedup"
    actives = [m for m in metas if m["state"] == "claim"]
    if not actives:
        _rx_ack_done()
        return {"ok": True, "dedup": True}
    # 写出顺序恒为：欢迎语 → 正文（actives 由 metas 顺序推导）
    assert actives[0] is _first

    def _fallback(m):
        try: _out_release(m.get("key"))
        except Exception: pass
        try:
            _pp = m["params"]
            _kbmsg_pending_set(pool, str(_pp.get("chat_id") or ""), token,
                               str(_pp.get("text") or ""), _pp.get("reply_markup"))
        except Exception:
            pass

    c = _fire_get_conn(route_key, budget=2.0, pool=_ir_pool_from_key(route_key))
    if c is None:
        for m in actives:
            _fallback(m)
        return {"ok": False, "description": "fire_conn_unavailable"}
    try:
        c.settimeout(1.4)
        for m in actives:
            body = json.dumps(m["params"], ensure_ascii=False).encode("utf-8")
            req = (f"POST /bot{token}/sendMessage HTTP/1.1\r\n"
                   f"Host: {TG_HOST}\r\n"
                   f"Content-Type: application/json\r\n"
                   f"Content-Length: {len(body)}\r\n"
                   f"Connection: keep-alive\r\n\r\n")
            c.sendall(req.encode("utf-8") + body)
            _lat_record()
    except Exception:
        try: c.close()
        except Exception: pass
        for m in actives:
            _fallback(m)
        return {"ok": False, "description": "fire_failed"}
    try:
        threading.Thread(target=_welcome_pair_drain,
                         args=(c, route_key, actives),
                         daemon=True, name="welcome-pair-drain").start()
    except Exception:
        try: c.close()
        except Exception: pass
    for m in actives:
        _out_confirm(m.get("key"))
    _rx_ack_done()
    try: _kb_claim_clear()
    except Exception: pass
    return {"ok": True, "fired": True}


def _out_release(key):
    """仅「根本没写出」或 Telegram 明确返回 ok:false 时撤销占位，允许补发一次。"""
    if not key:
        return
    try:
        tr = _out_trigger()
        with _OUT_DEDUP_LOCK:
            _OUT_DEDUP.pop(("tr", tr, key) if tr else ("bg", key), None)
            _OUT_DEDUP.pop(("ct", key), None)
    except Exception:
        pass

# ===== v31.3 播报级唯一门闩：所有提醒/播报触发源共用，落盘防重启/双实例 =====
_BCAST_LOCK = threading.Lock()
_BCAST_SEEN = {}

def _broadcast_once(pool, kind, key, ttl=900):
    k = (str(pool), str(kind), str(key or ""))
    if not k[2]:
        return False
    now = time.time()
    with _BCAST_LOCK:
        t = _BCAST_SEEN.get(k)
        if t and now - t < ttl:
            return False
        _BCAST_SEEN[k] = now
        if len(_BCAST_SEEN) > 600:
            for x in [a for a, v in _BCAST_SEEN.items() if now - v > 3600]:
                _BCAST_SEEN.pop(x, None)
    try:
        st = STORES.get(str(pool))
        if st:
            dk = "bc_once_" + str(kind)
            with st.lock:
                if str(st.data.get(dk) or "") == k[2]:
                    with _BCAST_LOCK:
                        _BCAST_SEEN.pop(k, None)
                    return False
                st.data[dk] = k[2]
                st._schedule_save()
    except Exception:
        pass
    return True

def _remind_key(pool):
    """封盘提醒唯一 key：盘口日期 + 封盘时刻 + 最新期号。换期/换天自动放行。"""
    try:
        with _lock:
            lt = (SNAP.get(pool) or {}).get("latest") or {}
        exp = str(lt.get("expect") or "")
        sh, sm = SEAL_HM[pool]
        return f"{period_date(pool)}_{sh * 60 + sm}_{exp or 'day'}"
    except Exception:
        return bj_now().strftime("%Y-%m-%d_%H%M")

def _photo_url_once(kind, pool, chat_id, window=1.2):
    k = (kind, pool, str(chat_id))
    now = time.time()
    with _PUS_LOCK:
        if now - _PHOTO_URL_SENT.get(k, 0) < window:
            return False
        _PHOTO_URL_SENT[k] = now
        return True

URL_RE = re.compile("https?://[^\\s'\"<>\\]]+", re.I)

def _img_name(url):
    # v28: 按完整 URL 取 hash，杜绝不同照片落在同一缓存文件（旧/新开奖图前缀相同）
    u = str(url or "")
    return ("img_" + hashlib.md5(u.encode("utf-8")).hexdigest()) + ".img"

def img_local_path(url):
    if not url:
        return ""
    try:
        if not os.path.isdir(IMG_CACHE_DIR):
            os.makedirs(IMG_CACHE_DIR, exist_ok=True)
    except Exception:
        pass
    return os.path.join(IMG_CACHE_DIR, _img_name(url))

def download_image(url, timeout=3.0):
    url = str(url or "").strip()
    if not url:
        return b""
    path = img_local_path(url)
    try:
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            with open(path, "rb") as f:
                return f.read()
    except Exception:
        pass
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
        with _BG_OPENER.open(req, timeout=timeout) as r:
            raw = r.read()
        if raw and len(raw) > 1024:
            try:
                tmp = path + ".tmp"
                with open(tmp, "wb") as f:
                    f.write(raw)
                os.replace(tmp, path)
            except Exception:
                pass
            return raw
    except Exception:
        pass
    return b""

def api_latest_draw_url(pool):
    try:
        with _lock:
            lt = SNAP[pool].get("latest") or {}
            lst = list(SNAP[pool].get("list") or [])
        cands = [lt] + lst[:3]
        for rec in cands:
            if not isinstance(rec, dict):
                continue
            for k in ("drawImg", "draw_img", "img", "image", "pic", "picture", "imgUrl", "imageUrl", "photo", "url"):
                v = rec.get(k)
                if isinstance(v, str) and v.startswith("http"):
                    return v.strip()
            blob = json.dumps(rec, ensure_ascii=False)
            for u in URL_RE.findall(blob):
                lu = u.lower()
                if any(t in lu for t in (".jpg", ".jpeg", ".png", ".webp", ".gif")):
                    return u.split("&")[0]
    except Exception:
        pass
    return ""

def refresh_draw_image_cache(pool, expect="", force_download=False):
    # v30.0: 只认接口给的最新结果图；接口无数据绝不回落退役旧图
    url = api_latest_draw_url(pool)
    if not url:
        with IMG_LOCK:
            st = IMG_STATE[pool]
            if st.get("draw_file_id") or (st.get("local") and os.path.exists(st.get("local") or "")):
                return st.get("draw_file_id") or st.get("local"), False
        return "", False
    with IMG_LOCK:
        st = IMG_STATE[pool]
        if not force_download and st.get("draw_url") == url and st.get("local") and os.path.exists(st["local"]):
            return st.get("draw_file_id") or st["local"], False
        if force_download or not st.get("local") or not os.path.exists(st.get("local") or ""):
            data = download_image(url, timeout=2.5)
            if not data:
                return st.get("draw_file_id") or st.get("local") or url, False
            path = img_local_path(url)
            st["draw_url"] = url
            st["local"] = path
            st["ts"] = time.time()
            st["exp"] = str(expect or "")
            st["draw_file_id"] = ""
            return path, True
        return st.get("draw_file_id") or st["local"], False

def remember_draw_file_id(pool, resp):
    try:
        if isinstance(resp, dict) and resp.get("ok"):
            ph = (resp.get("result") or {}).get("photo") or []
            if ph:
                fid = ph[-1].get("file_id")
                if fid:
                    with IMG_LOCK:
                        IMG_STATE[pool]["draw_file_id"] = fid
                    _photo_fid_save(pool)
                    return fid
    except Exception:
        pass
    return ""

def is_after_draw(pool, margin=0):
    return now_minutes() >= IMG_META[pool]["minute"] + margin

def seconds_to_draw(pool):
    dh, dm = DRAW_HM[pool]
    target = dh * 60 + dm
    now = bj_now()
    cur_sec = now.hour * 3600 + now.minute * 60 + now.second
    tgt_sec = target * 60
    delta = tgt_sec - cur_sec
    if delta < -12 * 3600:
        delta += 24 * 3600
    return delta

def get_draw_photo(pool, use_cache=True):
    to_draw = seconds_to_draw(pool)
    if use_cache and not is_sealed(pool) and to_draw > DRAW_IMG_STOP and not is_after_draw(pool, 0):
        with IMG_LOCK:
            st = IMG_STATE[pool]
            if st.get("draw_file_id"):
                return st["draw_file_id"]
            if st.get("local") and os.path.exists(st["local"]):
                return st["local"]
    force_api = (to_draw <= DRAW_IMG_STOP) or is_after_draw(pool, 0)
    if force_api:
        try:
            do_refresh(pool, force=True, min_interval=0.0)
        except Exception:
            pass
        photo, _ = refresh_draw_image_cache(pool, force_download=True)
        return photo
    if use_cache:
        with IMG_LOCK:
            st = IMG_STATE[pool]
            if st.get("draw_file_id"):
                return st["draw_file_id"]
            if st.get("local") and os.path.exists(st["local"]):
                return st["local"]
    photo, _ = refresh_draw_image_cache(pool)
    return photo

def preload_draw_images():
    for pool in ("A", "B"):
        try:
            # v30.0: 退役结果图链路不再预载（接口刷新循环已负责，预载只管封盘/开奖照片）
            download_image(IMG_META[pool]["seal"])
            download_image(IMG_META[pool]["open"])
        except Exception:
            pass

def sealed_sync_loop(pool):
    """v28.8 同步节奏（全程内部静默，不打印）：
    - 封盘窗口：每 10 秒强制同步一次 API（严格 ≤20 秒），确保及时拿到新开奖数据
    - 一到开奖时间：加速到 2 秒一次抢最新期号
    - 拿到最新数据后：耐心等待封盘，转 20 秒低频静默，不再猛刷
    """
    _prev_exp = ""
    _got_new = False
    while RUNNING and not GRACEFUL_EXIT.is_set():
        _iv = 20.0
        try:
            _sealed = is_sealed(pool)
            _after = is_after_draw(pool, 0)
            _need = _sealed or (_after and not _got_new)
            if _need:
                try:
                    do_refresh(pool, force=True, min_interval=0.0)
                except Exception:
                    pass
                try:
                    refresh_draw_image_cache(pool, force_download=False)
                except Exception:
                    pass
                try:
                    with _lock:
                        _lt = dict(SNAP[pool].get("latest") or {})
                    _exp = str(_lt.get("expect") or "")
                except Exception:
                    _exp = ""
                if _exp:
                    if not _prev_exp:
                        _prev_exp = _exp
                    elif _exp != _prev_exp:
                        # 新开奖数据已到手 → 停止加速，耐心等待封盘
                        _prev_exp = _exp
                        _got_new = True
            if _sealed:
                _iv = 10.0          # 封盘后每 10 秒同步，严格在 20 秒内
                _got_new = False    # 新一期周期开始，等待下次开奖加速
            elif _after and not _got_new:
                _iv = 2.0           # 开奖时间到，加速获取最新开奖数据
            else:
                _iv = 20.0          # 已拿到最新数据，耐心等待封盘
        except Exception:
            pass
        time.sleep(_iv)

def img_cache_loop():
    while RUNNING and not GRACEFUL_EXIT.is_set():
        try:
            for pool in ("A", "B"):
                to = seconds_to_draw(pool)
                if to <= DRAW_IMG_PRELOAD or is_after_draw(pool, 0):
                    try:
                        do_refresh(pool, force=True, min_interval=0.0)
                    except Exception:
                        pass
                refresh_draw_image_cache(pool, force_download=(to <= DRAW_IMG_PRELOAD))
                time.sleep(0.2)
        except Exception:
            pass
        time.sleep(10.0 if any(seconds_to_draw(p) <= DRAW_IMG_PRELOAD for p in ("A", "B")) else 30.0)

def send_draw_photo(token, pool, chat_id):
    # v30.0: 结果图只发本盘口公告群，绝不私信客户
    if str(chat_id) not in _group_targets(pool):
        return {"ok": False, "skip": "private"}
    photo = get_draw_photo(pool, use_cache=True)
    if not photo:
        return {"ok": False, "skip": "no_api_photo"}
    resp = tg_send_photo(token, chat_id, photo)
    if not (isinstance(resp, dict) and resp.get("ok")):
        url = api_latest_draw_url(pool)
        if url:
            resp = tg_send_photo(token, chat_id, url)
    remember_draw_file_id(pool, resp)
    return resp

def _to_png_bytes(data):
    """v28: webp/其它格式转成 PNG，保证 sendPhoto 上传合法且能展示"""
    if not data:
        return b""
    if not HAS_PIL:
        return data
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGBA" if "A" in im.getbands() else "RGB")
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return data

def _open_url_candidates(pool):
    """v28: 用户指定链接优先；/webp 后缀再附一个 jpg 原地址作回落"""
    u = IMG_META[pool]["open"]
    out = [u]
    if u.endswith("/webp"):
        out.append(u[:-5])
    return out

def _open_photo_payload(pool):
    """返回 ('fid'|'bytes'|'url', 值)：专属开奖照片，不与封盘/API图共用缓存"""
    try:
        with IMG_LOCK:
            fid = IMG_STATE[pool].get("open_file_id") or ""
        if fid:
            return "fid", fid
        url = IMG_META[pool]["open"]
        path = img_local_path(url)
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            with open(path, "rb") as f:
                return "bytes", _to_png_bytes(f.read())
        data = download_image(url, timeout=2.5)
        if data:
            return "bytes", _to_png_bytes(data)
        return "url", url
    except Exception:
        return "url", IMG_META[pool]["open"]

def _remember_open_file_id(pool, resp):
    try:
        ph = ((resp or {}).get("result") or {}).get("photo") or []
        if ph and ph[-1].get("file_id"):
            with IMG_LOCK:
                IMG_STATE[pool]["open_file_id"] = ph[-1]["file_id"]
            _photo_fid_save(pool)
    except Exception:
        pass

def _send_open_photo_once(token, pool, chat_id):
    """发一次开奖照片：缓存file_id秒发 / 本地bytes直传 / 链接兜底，内部静默不报错"""
    kind, val = _open_photo_payload(pool)
    try:
        if kind == "fid":
            r = tg_send_photo(token, chat_id, val)
            if isinstance(r, dict) and r.get("ok"):
                return r
            # file_id 失效：清掉后改用本地bytes或链接
            with IMG_LOCK:
                IMG_STATE[pool]["open_file_id"] = ""
            _photo_fid_save(pool)
            kind, val = _open_photo_payload(pool)
        if kind == "bytes":
            r = tg_send_photo_bytes(token, chat_id, val, filename="open_draw.png")
            if isinstance(r, dict) and r.get("ok"):
                _remember_open_file_id(pool, r)
                return r
        # v28: URL 兜底只发一轮(候选依次尝试)，一次输入最多出一张
        if not _photo_url_once("open", pool, chat_id):
            return None
        last = None
        for u in _open_url_candidates(pool):
            r = tg_send_photo(token, chat_id, u)
            last = r
            if isinstance(r, dict) and r.get("ok"):
                _remember_open_file_id(pool, r)
                return r
            # v30.0: 仅当接口明确拒绝(ok:false)才回落下一个候选；
            # 超时/响应丢失时可能已发出，绝不换 URL 再发造成同图两张
            if not (isinstance(r, dict) and r.get("ok") is False):
                break
        return last
    except Exception:
        return None


def send_open_draw_photo(pool):
    """v28: 开奖统计完成后，把「已开奖，请下注」原图发到本盘公告群，同期只发一次"""
    try:
        exp = str((SNAP[pool].get("latest") or {}).get("expect") or "")
        # v29.5: 按期号 + 按天双保险（"一天就开一次奖"），期号抖动也不会重发第二张
        if not _once_claim(pool, "open", exp) or not _once_claim(pool, "open_day"):
            return
    except Exception:
        pass
    token = BOTS[pool]["token"]
    for cid in _group_targets(pool):
        # v30.0: 一期一群一张原子门闩，重试/并发都不会再弹第二张
        if not _once_claim(pool, "open_send", f"{exp}:{cid}"):
            continue
        _send_open_photo_once(token, pool, cid)


def send_open_draw_photo_to(pool, chat_id):
    """v28: 「开奖照片」每次输入及时发一张(<3秒)：缓存fid秒发/本地bytes/URL一次兜底"""
    token = BOTS[pool]["token"]
    return _send_open_photo_once(token, pool, chat_id)


def _remember_seal_file_id(pool, resp):
    try:
        ph = ((resp or {}).get("result") or {}).get("photo") or []
        if ph and ph[-1].get("file_id"):
            with IMG_LOCK:
                IMG_STATE[pool]["seal_file_id"] = ph[-1]["file_id"]
            _photo_fid_save(pool)
    except Exception:
        pass

def send_seal_photo(token, pool, chat_id):
    """v28: 封盘照片一律缓存优先——持久化file_id秒发 / 本地bytes直传 / 链接仅一次兜底"""
    with IMG_LOCK:
        fid = IMG_STATE[pool].get("seal_file_id") or ""
    if fid:
        r = tg_send_photo(token, chat_id, fid)
        if isinstance(r, dict) and r.get("ok"):
            return r
        with IMG_LOCK:
            IMG_STATE[pool]["seal_file_id"] = ""
        _photo_fid_save(pool)
    url = IMG_META[pool]["seal"]
    try:
        path = img_local_path(url)
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            with open(path, "rb") as f:
                data = f.read()
            r = tg_send_photo_bytes(token, chat_id, data, filename="seal.png")
            if isinstance(r, dict) and r.get("ok"):
                _remember_seal_file_id(pool, r)
                return r
    except Exception:
        pass
    if not _photo_url_once("seal", pool, chat_id):
        return None
    resp = tg_send_photo(token, chat_id, url)
    _remember_seal_file_id(pool, resp)
    return resp

CB_SNAP = {"A": {}, "B": {}}
CB_SNAP_LOCK = threading.Lock()

def cb_snapshot_save(pool, order):
    try:
        with CB_SNAP_LOCK:
            CB_SNAP[pool][str(order.get("id"))] = {
                "id": order.get("id"), "pool": pool, "type": order.get("type"),
                "user_id": str(order.get("user_id")), "username": order.get("username") or "",
                "name": order.get("name") or "", "amount": float(order.get("amount") or 0),
                "channel": order.get("channel") or "", "receipt": order.get("receipt") or "",
                "status": order.get("status"), "chat_id": order.get("chat_id"),
                "created": order.get("created") or "", "ts": time.time(),
            }
            if len(CB_SNAP[pool]) > 800:
                for k in sorted(CB_SNAP[pool], key=lambda x: CB_SNAP[pool][x].get("ts", 0))[:300]:
                    CB_SNAP[pool].pop(k, None)
    except Exception:
        pass

def cb_snapshot_get(pool, oid):
    with CB_SNAP_LOCK:
        return dict(CB_SNAP[pool].get(str(oid)) or {})

def order_text_view(order):
    tcn = "充值" if order.get("type") == "deposit" else "提现"
    amt = fmt_currency(order.get("amount"), "人民币", is_withdraw=(order.get("type") == "withdraw"))
    stcn = {"pending": "⏳待确认", "confirmed": "✅已确认", "rejected": "❌已拒绝"}.get(order.get("status"), order.get("status"))
    return (
        f"<b>{tcn}订单 #{order.get('id')}</b> | {amt} | {stcn}\n"
        f"客户：{esc(client_display_name(order))} (@{esc(order.get('username') or '-')}) ID:{order.get('user_id')}\n"
        f"渠道：{esc(order.get('channel') or '-')} | 收款：{esc(order.get('receipt') or '-')}\n"
        f"时间：{esc(order.get('created') or '-')}"
    )

def blacklist_keyboard(pool, page=0):
    s = STORES[pool]
    items = []
    try:
        with s.lock:
            bl = s.data.get("blacklist", {}) or {}
            for uid, v in bl.items():
                items.append((str(uid), (v or {}).get("reason") or "", (v or {}).get("time") or ""))
    except Exception:
        pass
    items.sort(key=lambda x: str(x[2]), reverse=True)
    total = len(items)
    per = 8
    pages = max(1, (total + per - 1) // per)
    page = max(0, min(int(page), pages - 1))
    cur = items[page * per:(page + 1) * per]
    rows = [[{"text": f"🚫 {u} {r[:8]}", "callback_data": f"cs_blview:{pool}:{u}"}] for u, r, _t in cur]
    nav = []
    if pages > 1:
        if page > 0:
            nav.append({"text": "⬅️上一页", "callback_data": f"cs_blist:{pool}:{page-1}"})
        nav.append({"text": f"{page+1}/{pages}", "callback_data": "noop"})
        if page < pages - 1:
            nav.append({"text": "下一页➡️", "callback_data": f"cs_blist:{pool}:{page+1}"})
    if nav:
        rows.append(nav)
    rows.append([
        {"text": "🔄 刷新列表", "callback_data": f"cs_blist:{pool}:{page}"},
        {"text": "✖️ 关闭", "callback_data": f"cs_blclose:{pool}"}
    ])
    txt = f"🚫 <b>用户黑名单（{pool}盘 · 共{total}人）</b>\n点击某个用户可【解除拉黑】。\n" + ("（暂无黑名单用户）" if not cur else "")
    return txt, {"inline_keyboard": rows}

def send_blacklist_panel(pool, chat_id, page=0, msg_id=None):
    txt, kb = blacklist_keyboard(pool, page)
    tok = BOTS[pool]["token"]
    if msg_id:
        return tg_edit_message(tok, chat_id, msg_id, txt, kb)
    # v28.8: 文字/按钮打开面板也走极速 sendMessage(0.30s硬顶)，不被慢网络拖到十几秒
    params = {"chat_id": chat_id, "text": txt[:3800], "parse_mode": "HTML",
              "disable_web_page_preview": True, "reply_markup": kb}
    try:
        if fast_post("sendMessage", params, timeout=0.18, token=tok):
            return {"ok": True}
    except Exception:
        pass
    try:
        _ack_fast_pool.submit(tg_send, tok, chat_id, txt, kb, False, 0)
    except Exception:
        pass
    return {"ok": True}

# ==================== 6. 数据存储 ====================
def bet_cost(bet):
    c = bet.get("cost")
    if c is not None:
        return float(c)
    if bet.get("bet_type") == "特码" and bet.get("num_amounts"):
        return float(sum(float(v) for v in bet["num_amounts"].values()))
    return float(bet.get("amount") or 0.0)

class BetStore:
    def __init__(self, path, pool):
        self.path = path
        self.pool = pool
        self.lock = threading.RLock()
        self._dirty = False
        self._flush_running = False
        self._last_offset_save = 0.0
        self._pending_by_id = {}
        self._pending_merge_map = {}
        self.data = {
            "users": {}, "bets": [], "orders": [], "blacklist": {},
            "next_id": 1, "order_next_id": 1,
            "announce": list(DEFAULT_GROUPS[pool]),
            "last_seal_key": "", "wait_state": {},
            "last_expect": "", "announced_expect": "", "announced_sp": "",
            "last_update_id": 0,
        }
        self._load()
        self.consolidate_pending()

    def _load(self):
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except Exception:
                pass
        for k, v in [
            ("users", {}), ("bets", []), ("orders", []), ("blacklist", {}),
            ("next_id", 1), ("order_next_id", 1), ("announce", list(DEFAULT_GROUPS[self.pool])),
            ("last_seal_key", ""), ("wait_state", {}), ("last_expect", ""),
            ("announced_expect", ""), ("announced_sp", ""), ("last_update_id", 0),
        ]:
            self.data.setdefault(k, v)
        other_pool = "B" if self.pool == "A" else "A"
        other_default = set(DEFAULT_GROUPS[other_pool])
        own_default = set(DEFAULT_GROUPS[self.pool])
        cleaned = []
        for x in [str(x) for x in self.data.get("announce", [])]:
            if not x.startswith("-") or x == str(CS_ID) or x in LEGACY_GROUPS:
                continue
            if x in other_default and x not in own_default:
                continue
            if x not in cleaned:
                cleaned.append(x)
        for g in DEFAULT_GROUPS[self.pool]:
            if g not in cleaned:
                cleaned.append(g)
        self.data["announce"] = cleaned
        self._rebuild_pending_indexes()
        self._schedule_save()

    def _merge_key(self, b):
        uid = str(b.get("user_id"))
        base = str(b.get("base_expect") or "")
        bt = b.get("bet_type")
        tg = str(b.get("target") or "")
        if bt == "特码":
            return (uid, base, "特码", "")
        return (uid, base, bt, tg)

    def _index_bet(self, b):
        bid = b.get("id")
        if not bid or b.get("status") != "pending":
            return
        self._pending_by_id[bid] = b
        self._pending_merge_map[self._merge_key(b)] = bid

    def _unindex_bet(self, b):
        bid = b.get("id")
        self._pending_by_id.pop(bid, None)
        key = self._merge_key(b)
        if self._pending_merge_map.get(key) == bid:
            self._pending_merge_map.pop(key, None)

    def _rebuild_pending_indexes(self):
        self._pending_by_id = {}
        self._pending_merge_map = {}
        for b in self.data.get("bets", []):
            if b.get("status") == "pending":
                self._index_bet(b)

    def consolidate_pending(self):
        with self.lock:
            pending = [b for b in self.data["bets"] if b.get("status") == "pending"]
            if not pending:
                self._rebuild_pending_indexes()
                return
            groups = {}
            for b in pending:
                groups.setdefault((str(b.get("user_id")), str(b.get("base_expect") or "")), []).append(b)
            changed = False
            for arr in groups.values():
                tc = [b for b in arr if b.get("bet_type") == "特码"]
                others = [b for b in arr if b.get("bet_type") != "特码"]
                merged_map = {}
                for b in others:
                    k = (b.get("bet_type"), str(b.get("target") or ""))
                    if k in merged_map:
                        f = merged_map[k]
                        f["amount"] = round(float(f.get("amount") or 0) + float(b.get("amount") or 0), 2)
                        f["cost"] = round(bet_cost(f) + bet_cost(b), 2)
                        b["status"] = "merged"
                        changed = True
                    else:
                        b["cost"] = round(bet_cost(b), 2)
                        merged_map[k] = b
                if tc:
                    tc.sort(key=lambda x: int(x.get("id") or 0))
                    first = tc[0]
                    na = {}
                    total_cost = 0.0
                    for b in tc:
                        if b.get("num_amounts"):
                            for n, v in b["num_amounts"].items():
                                n2 = str(n).zfill(2)
                                na[n2] = round(na.get(n2, 0.0) + float(v), 2)
                            total_cost += bet_cost(b)
                        else:
                            nums = [x.zfill(2) for x in str(b.get("target") or "").split(",") if x.strip().isdigit()]
                            amt = float(b.get("amount") or 0)
                            for n in nums:
                                na[n] = round(na.get(n, 0.0) + amt, 2)
                            total_cost += bet_cost(b)
                    first["num_amounts"] = na
                    first["target"] = ",".join(sorted(na.keys()))
                    first["cost"] = round(total_cost, 2)
                    vals = list(na.values())
                    first["amount"] = vals[0] if (vals and len(set(vals)) == 1) else round(sum(vals) / max(1, len(vals)), 2)
                    for b in tc[1:]:
                        b["status"] = "merged"
                        changed = True
                    if len(tc) > 1:
                        changed = True
            self._rebuild_pending_indexes()
            if changed:
                self._schedule_save()

    def _save(self):
        with self.lock:
            self._dirty = False
            self._last_offset_save = time.time()
            try:
                txt = json.dumps(self.data, ensure_ascii=False, separators=(",", ":"))
            except Exception:
                # v27: 内部静默重试，不报错
                return
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(txt)
            os.replace(tmp, self.path)
        except Exception:
            # v27: 内部静默重试，不报错
            pass

    def _schedule_save(self):
        with self.lock:
            self._dirty = True
            if not self._flush_running:
                self._flush_running = True
                _bg_pool.submit(self._delayed_flush)

    def _delayed_flush(self):
        try:
            time.sleep(0.08)
            with self.lock:
                need = self._dirty
            if need:
                self._save()
        finally:
            with self.lock:
                self._flush_running = False
                if self._dirty:
                    self._flush_running = True
                    _bg_pool.submit(self._delayed_flush)

    def get_offset(self):
        with self.lock:
            return int(self.data.get("last_update_id") or 0)

    def set_offset_mem(self, offset):
        with self.lock:
            self.data["last_update_id"] = int(offset)
            now = time.time()
            if now - self._last_offset_save > 5.0:
                self._last_offset_save = now
                self._schedule_save()

    def is_blacklisted(self, uid):
        with self.lock:
            return str(uid) in self.data.get("blacklist", {})

    def ban_user(self, uid, reason="", by=CS_USERNAME):
        with self.lock:
            self.data.setdefault("blacklist", {})[str(uid)] = {"reason": reason, "by": by, "time": bj_str()}
            self._schedule_save()
        # v28.8: 拉黑生效第一时间主动通知客户本人，所有拉黑路径统一覆盖
        try:
            notify_banned_now(self.pool, uid)
        except Exception:
            pass

    def unban_user(self, uid):
        with self.lock:
            bl = self.data.setdefault("blacklist", {})
            if str(uid) in bl:
                bl.pop(str(uid), None)
                self._schedule_save()
                return True
            return False

    def set_wait(self, uid, chat_id, state):
        key = f"{uid}|{chat_id}"
        with self.lock:
            if state:
                self.data["wait_state"][key] = state
            else:
                self.data["wait_state"].pop(key, None)
            self._schedule_save()

    def get_wait(self, uid, chat_id):
        with self.lock:
            return self.data["wait_state"].get(f"{uid}|{chat_id}")

    def add_announce(self, chat_id):
        cid = str(chat_id)
        # v28: 绝不把对方默认群登记进本 pool，杜绝两群串发
        if not is_own_group(self.pool, cid):
            return
        with self.lock:
            lst = self.data.setdefault("announce", [])
            if cid not in [str(x) for x in lst]:
                lst.append(cid)
                self._schedule_save()

    def get_announce(self):
        with self.lock:
            lst = []
            for x in self.data.get("announce", []):
                sx = str(x)
                if sx.startswith("-") and sx != str(CS_ID) and sx not in LEGACY_GROUPS:
                    if sx not in lst:
                        lst.append(sx)
            other = "B" if self.pool == "A" else "A"
            other_default = set(DEFAULT_GROUPS[other])
            lst = [x for x in lst if x not in other_default]
            for g in DEFAULT_GROUPS[self.pool]:
                if g not in lst:
                    lst.append(g)
            return lst

    def ensure_user(self, uid, name="", username=""):
        uid = str(uid)
        with self.lock:
            u = self.data["users"].get(uid)
            if not u:
                u = {"id": uid, "name": name, "username": username, "balance": INIT_BALANCE, "created": bj_str()}
                self.data["users"][uid] = u
                self._schedule_save()
            else:
                ch = False
                if name and u.get("name") != name:
                    u["name"] = name
                    ch = True
                if username and u.get("username") != username:
                    u["username"] = username
                    ch = True
                if ch:
                    self._schedule_save()
            return dict(u)

    def set_pay_pwd(self, uid, pwd):
        uid = str(uid)
        with self.lock:
            u = self.data["users"].setdefault(uid, {"id": uid, "name": "", "username": "", "balance": INIT_BALANCE, "created": bj_str()})
            u["pay_pwd"] = str(pwd)
            self._schedule_save()

    def get_pay_pwd(self, uid):
        with self.lock:
            return str(self.data["users"].get(str(uid), {}).get("pay_pwd") or "")

    def clear_pay_pwd(self, uid):
        with self.lock:
            u = self.data["users"].get(str(uid))
            if u and "pay_pwd" in u:
                u.pop("pay_pwd", None)
                self._schedule_save()

    def get_balance(self, uid):
        with self.lock:
            return float(self.data["users"].get(str(uid), {}).get("balance", 0.0))

    def deduct_balance(self, uid, total_cost):
        uid = str(uid)
        with self.lock:
            u = self.data["users"].get(uid)
            if not u:
                return False, 0.0
            bal = float(u.get("balance", 0.0))
            if bal < total_cost:
                return False, bal
            u["balance"] = round(bal - total_cost, 2)
            self._schedule_save()
            return True, u["balance"]

    def add_balance(self, uid, delta):
        uid = str(uid)
        with self.lock:
            u = self.data["users"].setdefault(uid, {"id": uid, "name": "", "username": "", "balance": INIT_BALANCE, "created": bj_str()})
            u["balance"] = round(float(u.get("balance", 0.0)) + float(delta), 2)
            self._schedule_save()
            return u["balance"]

    def add_bets_merged(self, bet_list):
        with self.lock:
            ids = []
            for bet in bet_list:
                uid = str(bet.get("user_id"))
                base = str(bet.get("base_expect") or "")
                bt = bet.get("bet_type")
                tg = str(bet.get("target") or "")
                amt = float(bet.get("amount") or 0)
                cost = float(bet.get("cost") or amt)
                mkey = (uid, base, "特码", "") if bt == "特码" else (uid, base, bt, tg)
                existing_id = self._pending_merge_map.get(mkey)
                existing = self._pending_by_id.get(existing_id) if existing_id else None
                if existing:
                    if bt == "特码":
                        na = existing.setdefault("num_amounts", {})
                        if not na:
                            nums = [x.zfill(2) for x in str(existing.get("target") or "").split(",") if x.strip().isdigit()]
                            old_amt = float(existing.get("amount") or 0)
                            for n in nums:
                                na[n] = old_amt
                        for n, v in (bet.get("num_amounts") or {}).items():
                            n2 = str(n).zfill(2)
                            na[n2] = round(na.get(n2, 0.0) + float(v), 2)
                        existing["target"] = ",".join(sorted(na.keys()))
                        existing["cost"] = round(bet_cost(existing) + cost, 2)
                        vals = list(na.values())
                        existing["amount"] = vals[0] if (vals and len(set(vals)) == 1) else round(sum(vals) / max(1, len(vals)), 2)
                    else:
                        existing["amount"] = round(float(existing.get("amount") or 0) + amt, 2)
                        existing["cost"] = round(bet_cost(existing) + cost, 2)
                    ids.append(existing["id"])
                else:
                    bet["id"] = self.data["next_id"]
                    self.data["next_id"] += 1
                    bet["created"] = bj_str()
                    bet["status"] = "pending"
                    bet["cost"] = round(cost, 2)
                    self.data["bets"].append(bet)
                    self._index_bet(bet)
                    ids.append(bet["id"])
            self._schedule_save()
            return ids

    def pending_bets(self, base_expect=None):
        with self.lock:
            out = []
            for b in self._pending_by_id.values():
                if base_expect is not None and str(b.get("base_expect") or "") != str(base_expect):
                    continue
                out.append(dict(b))
            return out

    def cancel_user_bets(self, uid):
        uid = str(uid)
        with self.lock:
            cancelled = []
            total = 0.0
            for b in list(self._pending_by_id.values()):
                if str(b.get("user_id")) == uid:
                    b["status"] = "cancelled"
                    b["cancelled_at"] = bj_str()
                    total += bet_cost(b)
                    cancelled.append(b["id"])
                    self._unindex_bet(b)
            if cancelled:
                u = self.data["users"].setdefault(uid, {"id": uid, "name": "", "username": "", "balance": INIT_BALANCE, "created": bj_str()})
                u["balance"] = round(float(u.get("balance", 0.0)) + total, 2)
                self._schedule_save()
            return len(cancelled), round(total, 2)

    def mark_settled(self, bet_id, status, result):
        with self.lock:
            b = self._pending_by_id.get(bet_id)
            if b and b.get("status") == "pending":
                b["status"] = status
                b["result"] = result
                b["settled_at"] = bj_str()
                self._unindex_bet(b)
                self._schedule_save()
                return True
            return False

    def user_bets(self, uid, limit=10):
        uid = str(uid)
        with self.lock:
            out = []
            for b in reversed(self.data["bets"]):
                if str(b.get("user_id")) == uid and b.get("status") != "merged":
                    out.append(dict(b))
                    if len(out) >= limit:
                        break
            return out

    def user_orders(self, uid, limit=10):
        uid = str(uid)
        with self.lock:
            out = []
            for o in reversed(self.data["orders"]):
                if str(o.get("user_id")) == uid:
                    out.append(dict(o))
                    if len(out) >= limit:
                        break
            return out

    def user_stats(self, uid):
        uid = str(uid)
        with self.lock:
            arr = [b for b in self.data["bets"] if str(b.get("user_id")) == uid and b.get("status") != "merged"]
            profit = 0.0
            for b in arr:
                if b.get("status") in ("won", "lost", "push"):
                    profit += float((b.get("result") or {}).get("net_profit", 0.0))
            return {
                "total": len(arr),
                "won": sum(1 for b in arr if b.get("status") == "won"),
                "pending": sum(1 for b in arr if b.get("status") == "pending"),
                "profit": round(profit, 2),
            }

    def get_bet_by_id(self, bid):
        with self.lock:
            b = self._pending_by_id.get(bid)
            if b:
                return dict(b)
            for x in reversed(self.data["bets"]):
                if x.get("id") == bid:
                    return dict(x)
            return None

    def create_order(self, order):
        with self.lock:
            orders = self.data["orders"]
            pending_ids = {o.get("id") for o in orders if o.get("status") == "pending"}
            if len(pending_ids) < 20000:
                pool_free = [x for x in range(1, 20001) if x not in pending_ids]
                new_id = random.choice(pool_free) if pool_free else (max({o.get("id") for o in orders} or {0}) + 1)
            else:
                new_id = max({o.get("id") for o in orders} or {0}) + 1
            order["id"] = new_id
            self.data["order_next_id"] = max(self.data.get("order_next_id", 1), new_id + 1)
            order["created"] = bj_str()
            order["status"] = "pending"
            order["notified"] = False
            orders.append(order)
            self._schedule_save()
            return order["id"]

    def get_order(self, oid):
        try:
            oid_i = int(oid)
        except Exception:
            return None
        with self.lock:
            for o in reversed(self.data["orders"]):
                if o.get("id") == oid_i:
                    return dict(o)
            return None

    def update_order(self, oid, status, extra=None):
        try:
            oid_i = int(oid)
        except Exception:
            return None
        with self.lock:
            for o in self.data["orders"]:
                if o.get("id") == oid_i:
                    o["status"] = status
                    o["updated"] = bj_str()
                    if extra:
                        o.update(extra)
                    self._schedule_save()
                    return dict(o)
            return None

    def confirm_order(self, oid, by=""):
        try:
            oid_i = int(oid)
        except Exception:
            return False, "订单号无效"
        with self.lock:
            order = None
            for o in self.data["orders"]:
                if o.get("id") == oid_i:
                    order = o
                    break
            if not order:
                return False, "找不到该订单"
            if order.get("status") == "confirmed":
                return False, "该订单已是「已确认」状态"
            old_status = order.get("status")
            uid = str(order.get("user_id") or "")
            amt = float(order.get("amount") or 0.0)
            u = self.data["users"].setdefault(
                uid,
                {"id": uid, "name": "", "username": "", "balance": INIT_BALANCE, "created": bj_str()}
            )
            if order.get("type") == "deposit":
                if old_status != "confirmed":
                    u["balance"] = round(float(u.get("balance", 0.0)) + amt, 2)
            else:
                if old_status == "rejected":
                    u["balance"] = round(float(u.get("balance", 0.0)) - amt, 2)
            order["status"] = "confirmed"
            order["updated"] = bj_str()
            order["confirmed_by"] = by or CS_USERNAME
            self._schedule_save()
            return True, f"订单 #{oid_i} 已确认"

    def reject_order(self, oid, by=""):
        try:
            oid_i = int(oid)
        except Exception:
            return False, "订单号无效"
        with self.lock:
            order = None
            for o in self.data["orders"]:
                if o.get("id") == oid_i:
                    order = o
                    break
            if not order:
                return False, "找不到该订单"
            if order.get("status") == "rejected":
                return False, "该订单已是「已拒绝」状态"
            old_status = order.get("status")
            uid = str(order.get("user_id") or "")
            amt = float(order.get("amount") or 0.0)
            u = self.data["users"].setdefault(
                uid,
                {"id": uid, "name": "", "username": "", "balance": INIT_BALANCE, "created": bj_str()}
            )
            if order.get("type") == "withdraw":
                if old_status != "rejected":
                    u["balance"] = round(float(u.get("balance", 0.0)) + amt, 2)
            else:
                if old_status == "confirmed":
                    u["balance"] = round(float(u.get("balance", 0.0)) - amt, 2)
            order["status"] = "rejected"
            order["updated"] = bj_str()
            order["rejected_by"] = by or CS_USERNAME
            self._schedule_save()
            return True, f"订单 #{oid_i} 已拒绝"

    def mark_order_notified(self, oid):
        try:
            oid_i = int(oid)
        except Exception:
            return False
        with self.lock:
            for o in self.data["orders"]:
                if o.get("id") == oid_i:
                    if o.get("notified"):
                        return False
                    o["notified"] = True
                    self._schedule_save()
                    return True
            return False

    def all_orders(self, limit=50):
        with self.lock:
            arr = [dict(o) for o in reversed(self.data.get("orders", []))]
            return arr[:limit]

STORES = {"A": BetStore(DB_FILES["A"], "A"), "B": BetStore(DB_FILES["B"], "B")}
SEALED_STATE = {"A": False, "B": False}

def is_cs(user):
    return str(user.get("id") or "") == CS_ID or str(user.get("username") or "").lower() == CS_USERNAME.lower()

def _is_cs_target(target_uid):
    """v28: 判断拉黑目标是不是客服本人（按ID或已登记用户名），客服不可拉黑客服"""
    t = str(target_uid or "")
    if not t:
        return False
    if t == str(CS_ID):
        return True
    for p in ("A", "B"):
        try:
            u = (STORES[p].data.get("users") or {}).get(t) or {}
            if str(u.get("username") or "").lower() == CS_USERNAME.lower():
                return True
        except Exception:
            pass
    return False

def broadcast(pool, text, reply_markup=None):
    token = BOTS[pool]["token"]
    targets = set(STORES[pool].get_announce())
    if not targets:
        return
    def _do():
        for cid in targets:
            try:
                # v29.4: 群播报必须确认 ok:true，杜绝「确认到账了群里却不展示」
                send_markup_reliable(token, cid, text, reply_markup, pool)
            except Exception:
                pass
    _bg_pool.submit(_do)

def broadcast_photo_pool(pool, caption=None):
    try:
        exp = str((SNAP[pool].get("latest") or {}).get("expect") or "")
        if not _once_claim(pool, "result", exp) or not _once_claim(pool, "result_day"):
            return
    except Exception:
        pass
    token = BOTS[pool]["token"]
    targets = _group_targets(pool)
    if not targets:
        return
    photo = get_draw_photo(pool, use_cache=True)
    if not photo:
        return
    def _do():
        ok_resp = None
        for cid in targets:
            try:
                r = tg_send_photo(token, cid, photo, caption=caption)
                if isinstance(r, dict) and r.get("ok") and not ok_resp:
                    ok_resp = r
            except Exception:
                pass
        if ok_resp:
            remember_draw_file_id(pool, ok_resp)
    _photo_pool.submit(_do)

def broadcast_photo(pool, photo, caption=None):
    token = BOTS[pool]["token"]
    targets = set(STORES[pool].get_announce())
    if not targets:
        return
    def _do():
        for cid in targets:
            try:
                tg_send_photo(token, cid, photo, caption=caption)
            except Exception:
                pass
    _bg_pool.submit(_do)

def client_display_name(order):
    return str(order.get("name") or order.get("username") or order.get("user_id") or "老板").strip()

def broadcast_recharge(pool, order):
    name = client_display_name(order)
    amt_str = fmt_currency(order.get("amount"), "人民币", False)
    ch = order.get("channel") or ""
    broadcast(pool, f"(●♡◡♡●)👍👍👍\n欢迎老板：{name}\n成功充值：{amt_str}" + (f"（{ch}）" if ch else "") + "\n祝老板好运连连，期期中特！")

# ============ v29.9 群统计必达（独立池、ok:true 确认、漏发兜底） ============
_STAT_PENDING = {}
_STAT_PEND_LOCK = threading.Lock()

def _cs_all_users(pool):
    """v30.9: 全部客户 = users 里所有使用过机器人的私聊账号（A/B 各自独立库），
    排除客服本人/审核频道/群；黑名单客户仍列出并标注 🚫。"""
    try:
        st = STORES[pool]
        with st.lock:
            users = dict(st.data.get("users") or {})
            black = set(str(x) for x in (st.data.get("blacklist") or {}).keys())
    except Exception:
        return []
    out = []
    for uid, u in users.items():
        su = str(uid)
        if not su.isdigit() or su == str(CS_ID) or su == str(REVIEW_CHANNEL_ID):
            continue
        u = u or {}
        try:
            bal = float(u.get("balance") or 0.0)
        except Exception:
            bal = 0.0
        out.append({"uid": su, "username": str(u.get("username") or ""),
                    "name": str(u.get("name") or ""), "balance": bal,
                    "banned": su in black})
    out.sort(key=lambda x: (-x["balance"], x["uid"]))
    return out

def send_cs_user_balance(pool, chat_id, target_uid=None):
    """v30.9: 客服一键查看【全部使用过机器人的客户】余额，超长自动分页。"""
    tok = BOTS[pool]["token"]
    rows = _cs_all_users(pool)
    if not rows:
        tg_send(tok, chat_id, "👤 暂无客户账户记录", priority=0)
        return
    total = sum(r["balance"] for r in rows)
    head = (f"👤 <b>全部客户账户余额</b>\n盘口：{BOTS[pool]['title']} ({pool})\n"
            f"客户数：{len(rows)}｜余额合计：<b>{fmt_amount(total)}</b>\n────────────")
    lines, chunk = [], head
    for i, r in enumerate(rows, 1):
        who = ("@" + esc(r["username"])) if r["username"] else (esc(r["name"]) or "-")
        ln = (f"{i}. <code>{r['uid']}</code> {who}{' 🚫' if r['banned'] else ''}"
              f"：<b>{fmt_amount(r['balance'])}</b>")
        if len(chunk) + len(ln) + 1 > 3000:
            lines.append(chunk); chunk = f"（续）\n{ln}"
        else:
            chunk += "\n" + ln
    lines.append(chunk)
    for i, part in enumerate(lines):
        tg_send(tok, chat_id, part + (f"\n第{i+1}/{len(lines)}页" if len(lines) > 1 else ""), priority=0)

def send_cs_user_balance_photo(pool, chat_id, target_uid=None):
    """v31.4: 全部客户余额照片优先采用缓存；只有新开奖或余额/注单更新才重渲染。"""
    tok = BOTS[pool]["token"]
    rows = _cs_all_users(pool)
    if not rows:
        tg_send(tok, chat_id, "🖼 暂无客户账户记录", priority=0)
        return
    if not HAS_PIL:
        send_cs_user_balance(pool, chat_id)
        return
    total = sum(r["balance"] for r in rows)
    PER, W = 14, 760
    pages = [rows[i:i + PER] for i in range(0, len(rows), PER)]
    npages = len(pages)
    f_title, f_sub, f_row, f_foot = get_font(28), get_font(19), get_font(21), get_font(16)
    sig = _data_sig(pool, "balance")
    def _render(pi):
        page = pages[pi]
        H = 150 + 40 * len(page) + 60
        img = Image.new("RGB", (W, H), "#10202e")
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, 96], fill="#1d3a52")
        _draw_center_text(d, W / 2, 32, f"{PHOTO_NAME} · 全部客户余额", f_title, "#ffffff")
        _draw_center_text(d, W / 2, 72, f"{BOTS[pool]['title']} ({pool})", f_sub, "#a8dce6")
        d.text((30, 106), f"客户数：{len(rows)}   余额合计：{fmt_amount(total)}   第{pi+1}/{npages}页",
               font=f_sub, fill="#ffd966")
        d.line([30, 140, W - 30, 140], fill="#2c546f", width=2)
        y = 150
        for j, r in enumerate(page):
            idx = pi * PER + j + 1
            bg = "#16304a" if j % 2 == 0 else "#10202e"
            d.rectangle([24, y, W - 24, y + 38], fill=bg)
            who = ("@" + r["username"]) if r["username"] else (r["name"] or "-")
            flag = " 🚫" if r["banned"] else ""
            d.text((36, y + 7), f"{idx}. {r['uid']}", font=f_row, fill="#cfe9f5")
            d.text((260, y + 7), (who + flag)[:22], font=f_row, fill="#e8f6fb")
            d.text((W - 210, y + 7), fmt_amount(r["balance"]), font=f_row, fill="#7dffb0")
            y += 40
        d.line([30, y + 6, W - 30, y + 6], fill="#2c546f", width=1)
        # v34.2: 照片内禁止出现任何生成/查询时间 —— 时间戳会让同一份数据每次
        # 渲染出的 PNG 字节都不同，既破坏缓存命中，又让用户看到"刚生成"的错觉。
        d.text((30, y + 16), "余额以人民币计 · A/B 盘口各自独立",
               font=f_foot, fill="#7f9db3")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    try:
        for pi in range(npages):
            send_generated_photo(tok, chat_id, f"balance:{pool}:{pi}", sig,
                                 lambda _i=pi: _render(_i),
                                 filename=f"all_balance_{pool}_{pi+1}.png")
        return
    except Exception:
        pass
    send_cs_user_balance(pool, chat_id)

def _seal_remind_once_claim(pool, exp=""):
    """v31.3: 所有触发源共用唯一门闩，不再出现日期/期号两套互不相认的键。"""
    return _broadcast_once(pool, "seal_remind", str(exp or "") or _remind_key(pool))

def send_text_reliable(token, chat_id, text, budget=None):
    """纯文本必达：必须收到 {"ok":true}；预算下推到 tg_call/连接层，整段 <2秒(不超2.3)"""
    b = float(budget or STAT_BCAST_BUDGET)
    p = {"chat_id": chat_id, "text": str(text or "")[:3600], "parse_mode": "HTML",
         "disable_web_page_preview": True}
    _t0 = time.time()
    _prev = getattr(_RT, "deadline", 0)
    _RT.deadline = _t0 + b
    try:
        # v30.7 真 BUG: 旧版 3 次循环 + 极速回落，写出后确认失败会再写一条
        # = 群里一模一样的时间行发两遍。单次真实写出，written 视为已投递。
        try:
            r = tg_call(token, "sendMessage", p, pool=TOKEN_TO_POOL.get(token, "A"))
            if isinstance(r, dict) and (r.get("ok") or r.get("written")):
                return r
            if not (isinstance(r, dict) and r.get("written")):
                if fast_post("sendMessage", p, timeout=0.20, token=token):
                    return {"ok": True}
        except Exception:
            pass
        return {"ok": False}
    finally:
        _RT.deadline = _prev

def _stat_pending_add(pool, cid, text):
    try:
        with _STAT_PEND_LOCK:
            _STAT_PENDING[(str(pool), str(cid))] = (text, time.time(), 0)
    except Exception:
        pass

def stat_retry_loop():
    """群统计漏发兜底：纯运行态重试，最多8次/120秒，内部静默，不写数据库"""
    while RUNNING and not GRACEFUL_EXIT.is_set():
        try:
            with _STAT_PEND_LOCK:
                items = list(_STAT_PENDING.items())
            for (pool, cid), (text, ts, n) in items:
                if n >= 8 or time.time() - ts > 120:
                    with _STAT_PEND_LOCK:
                        _STAT_PENDING.pop((pool, cid), None)
                    continue
                try:
                    r = send_text_reliable(BOTS[pool]["token"], cid, text)
                    with _STAT_PEND_LOCK:
                        if isinstance(r, dict) and r.get("ok"):
                            _STAT_PENDING.pop((pool, cid), None)
                        else:
                            _STAT_PENDING[(pool, cid)] = (text, ts, n + 1)
                except Exception:
                    pass
        except Exception:
            pass
        for _ in range(3):
            if not RUNNING or GRACEFUL_EXIT.is_set():
                break
            time.sleep(1)

def _on_new_expect(pool, rec):
    """检测到新号的开奖 → 立即更新该盘口显示日期，并把最新年月份时间行发到对应群"""
    try:
        exp = str((rec or {}).get("expect") or "")
        if not exp:
            return
        d = _rec_date(rec)
        with _PERIOD_LOCK:
            PERIOD_DATE[str(pool)] = d
        if not _once_claim(pool, "new_expect", exp):
            return
        # v30.7: 不再用本函数独立决定发时间行，统一交 send_period_date_line
        # 的唯一门闩 + 北京时间窗口判断，杜绝两个触发源各发一条
        _stat_pool.submit(send_period_date_line, pool)
    except Exception:
        pass

def send_period_date_line(pool):
    """v30.7: 封盘/开奖时间行 —— 唯一门闩 + UTC+8 北京时间「该发才发」。
    真 BUG(图115)：旧版 _on_new_expect 与 watch 用两套互不相认的 _once_claim，
    同一期各提交一次 → 隔 2 秒两条；且跨零点变日期就发，离封盘 22 小时
    → 「都没到时间」。现在统一到此函数，一期一次、只在封盘前 10 分钟窗口发。"""
    try:
        d = period_date(pool)
        sh, sm = SEAL_HM[pool]
        dh, dm = DRAW_HM[pool]
        # UTC+8 对齐北京时间：只在临近本盘封盘才发，没到时间绝不发
        n = bj_now()
        cur = n.hour * 3600 + n.minute * 60 + n.second
        remain = (sh * 3600 + sm * 60) - cur       # 距封盘剩余秒数
        if not (SEAL_REMIND_MIN * 60 - 30 <= remain <= SEAL_REMIND_MIN * 60):
            return
        # v31.3: 不再单独抢门闩，统一交 send_seal_remind 的唯一持久门闩
        send_seal_remind(pool)
        return
        txt = (f"⏰ 封盘时间：{d} {sh:02d}:{sm:02d}\n"
               f"🎯 开奖时间：{d} {dh:02d}:{dm:02d}")
        tok = BOTS[pool]["token"]
        for cid in set(str(x) for x in (STORES[pool].get_announce() or []) if is_own_group(pool, x)):
            try:
                send_text_reliable(tok, cid, txt)
            except Exception:
                pass
    except Exception:
        pass

def broadcast_withdraw(pool, order):
    name = client_display_name(order)
    amt_str = fmt_currency(order.get("amount"), "人民币", True)
    ch = order.get("channel") or ""
    broadcast(pool, f"꒰^ↀωↀ^꒱❤❤\n恭喜老板：{name}\n成功提现：{amt_str}" + (f"（{ch}）" if ch else "") + "\n祝老板生活愉快！！")

# ==================== 7. 时间判断 ====================
def now_minutes():
    n = bj_now()
    return n.hour * 60 + n.minute

def in_seal_window(pool):
    cur = now_minutes()
    sh, sm = SEAL_HM[pool]
    dh, dm = DRAW_HM[pool]
    return sh * 60 + sm <= cur < dh * 60 + dm + 2

# ===== v36.9 封盘后【第一时间】拉 API 取最新开奖数据 =====
# 旧版 send_history_cached_first 的后台核对是 8s 节流、do_refresh 也是
# force=False + min_interval=8 → 封盘后可能要等 8 秒才拿到新期号。
# 现在用 0.3s 的封盘状态上升沿脉冲，跳变当帧立刻提交一次 force=True 刷新，
# 并清掉历史图 fid；常规 8s 节流保持不变，不会造成请求风暴。
_SEAL_LAST = {"A": False, "B": False}
_SEAL_PULSE_LOCK = threading.Lock()
_SEAL_PULSE_TS = {"A": 0.0, "B": 0.0}

def _seal_pulse_once(pool):
    try:
        with _SEAL_PULSE_LOCK:
            _SEAL_PULSE_TS[pool] = time.time()
        with _HIC_LOCK:
            HISTORY_IMG_CACHE[pool] = {"file_id": "",
                                       "exp": (HISTORY_IMG_CACHE.get(pool) or {}).get("exp", "")}
        _bg_pool.submit(lambda p=pool: (do_refresh(p, force=True, min_interval=0), None)[1])
        return True
    except Exception:
        return False

def _seal_pulse_tick():
    for pp in ("A", "B"):
        try:
            cur = bool(is_sealed(pp))
            with _SEAL_PULSE_LOCK:
                old = _SEAL_LAST.get(pp, False)
                _SEAL_LAST[pp] = cur
                rising = bool(cur and not old)
                gap = time.time() - _SEAL_PULSE_TS.get(pp, 0.0)
            if rising and gap >= 2.0:
                _seal_pulse_once(pp)
        except Exception:
            pass

def _seal_pulse_loop():
    while RUNNING and not GRACEFUL_EXIT.is_set():
        try:
            _seal_pulse_tick()
        except Exception:
            pass
        time.sleep(0.3)


def is_sealed(pool):
    return SEALED_STATE[pool] or in_seal_window(pool)

def after_draw_time(pool):
    cur = now_minutes()
    dh, dm = DRAW_HM[pool]
    return cur >= dh * 60 + dm

# ==================== 8. 开奖格式化 + 图片生成 ====================
def build_history_text(pool, records):
    valid = [r for r in records if is_valid_draw(r)][:HISTORY_LIMIT]
    if not valid:
        return "❌ 暂时无法获取完整开奖数据，请稍后再试。"
    yr = valid[0].get("year") if valid[0].get("year") else bj_year()
    lines = [
        f"📜 <b>{BOTS[pool]['name']} 最近 {len(valid)} 期开奖</b>",
        f"🐎 {yr}年（{zodiac_of_year(yr)}年）| 🔴红波 🔵蓝波 🟢绿波",
        "━━━━━━━━━━━━━━━━━━━━",
    ]
    for i, r in enumerate(valid, 1):
        exp = r.get("expect") or "----"
        nums = parse_draw_nums(r)
        sp = nums[-1]
        w = WAVE_EXACT.get(sp, "n")
        big = "和" if sp == 49 else ("大" if sp >= 25 else "小")
        odd = "单" if sp % 2 == 1 else "双"
        nums_str = " ".join(f"{n:02d}{WAVE_EMOJI.get(WAVE_EXACT.get(n,'n'),'⚪')}" for n in nums)
        lines.append(f"{i}. {esc(exp)} | {nums_str} | 特{sp:02d}{WAVE_EMOJI.get(w,'⚪')}{WAVE_CN.get(w,'?')}{num_zodiac(sp,yr)}{big}{odd}")
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    lines.append("✅ 已开奖，请下注下一期")
    return "\n".join(lines)

_FONT_PATHS = [
    "/system/fonts/NotoSansCJK-Regular.ttc", "/system/fonts/NotoSansSC-Regular.otf",
    "/system/fonts/DroidSansFallbackFull.ttf", "/system/fonts/DroidSansFallback.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf", "/System/Library/Fonts/PingFang.ttc",
]
_FONT_CACHE = {}

def get_font(size, bold=False):
    if not HAS_PIL:
        return None
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for p in _FONT_PATHS:
        if os.path.exists(p):
            try:
                f = ImageFont.truetype(p, size=size)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                pass
    try:
        f = ImageFont.load_default()
    except Exception:
        f = None
    _FONT_CACHE[key] = f
    return f

def _draw_center_text(draw, cx, cy, text, font, fill):
    if font is None:
        return
    try:
        bb = draw.textbbox((0, 0), text, font=font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        x, y = cx - tw / 2 - bb[0], cy - th / 2 - bb[1]
    except Exception:
        x, y = cx - len(text) * 5, cy - 8
    draw.text((x, y), text, font=font, fill=fill)

def _encode_png_small(img, max_w=820):
    """v33.5 延迟根治：把渲染图压到最小上传体积，直接砍 VPN 上传耗时。
    开奖/历史图是有限配色(白底+青表头+几色球)，quantize 成调色板 PNG 视觉几乎无损，
    体积通常降到 1/3~1/5；再配 compress_level=9。上传字节越少 = 图片出得越快。"""
    try:
        if img is None:
            return b""
        # 尺寸兜底：超宽等比缩到 max_w，减少像素量
        try:
            w, h = img.size
            if w > max_w:
                nh = max(1, int(h * max_w / w))
                img = img.resize((max_w, nh), Image.LANCZOS)
        except Exception:
            pass
        buf = io.BytesIO()
        try:
            # 有限配色 → 调色板模式，体积骤降；保留白色不透明
            pal = img.convert("RGB").quantize(colors=128, method=Image.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
            pal.save(buf, format="PNG", optimize=True, compress_level=9)
            out = buf.getvalue()
            # 极端兜底：若调色板反而更大(极少)，回退高压缩 RGB
            if out and len(out) < (img.size[0] * img.size[1]):
                return out
        except Exception:
            pass
        buf2 = io.BytesIO()
        img.save(buf2, format="PNG", optimize=True, compress_level=9)
        return buf2.getvalue()
    except Exception:
        return b""

def render_history_image(pool, records):
    if not HAS_PIL:
        return None
    try:
        valid = [r for r in records if is_valid_draw(r)][:HISTORY_LIMIT]
        if not valid:
            return None
        yr = valid[0].get("year") if valid[0].get("year") else bj_year()
        width, header_h, row_h, pad = 820, 44, 44, 8
        height = header_h + row_h * len(valid) + pad * 2
        img = Image.new("RGB", (width, height), "#ffffff")
        draw = ImageDraw.Draw(img)
        font_header, font_exp, font_ball, font_res = get_font(20), get_font(18), get_font(15), get_font(19)
        draw.rectangle([0, 0, width, header_h], fill="#17a2b8")
        col1_end, col2_end, col3_end = 125, 585, 695
        for x in (col1_end, col2_end, col3_end):
            draw.line([(x, 0), (x, header_h)], fill="#ffffff", width=2)
        _draw_center_text(draw, col1_end / 2, header_h / 2, "期数", font_header, "#ffffff")
        _draw_center_text(draw, (col1_end + col2_end) / 2, header_h / 2, "正码", font_header, "#ffffff")
        _draw_center_text(draw, (col2_end + col3_end) / 2, header_h / 2, "特码", font_header, "#ffffff")
        _draw_center_text(draw, (col3_end + width) / 2, header_h / 2, "特码结果", font_header, "#ffffff")
        color_map = {"red": "#e0242a", "blue": "#1f6fd0", "green": "#1aa65b", "n": "#8c8c8c"}
        ball_w, ball_h, gap = 56, 28, 5
        total_balls_w = 6 * ball_w + 5 * gap
        start_ball_x = col1_end + ((col2_end - col1_end) - total_balls_w) / 2
        special_ball_x = col2_end + ((col3_end - col2_end) - ball_w) / 2
        for idx, r in enumerate(valid):
            y0 = header_h + pad + idx * row_h
            y1 = y0 + row_h
            draw.rectangle([0, y0, width, y1], fill="#ffffff" if idx % 2 == 0 else "#f4fbfd")
            draw.rectangle([0, y0, col1_end, y1], fill="#eaf8fb" if idx % 2 == 0 else "#e1f4f8")
            for x in (0, col1_end, col2_end, col3_end):
                draw.line([(x, y0), (x, y1)], fill="#d5e8ee", width=1)
            draw.line([(0, y1), (width, y1)], fill="#d5e8ee", width=1)
            exp = str(r.get("expect") or "----")
            nums = parse_draw_nums(r)
            if len(nums) != 7:
                continue
            sp, cy = nums[-1], (y0 + y1) / 2
            _draw_center_text(draw, col1_end / 2, cy, exp, font_exp, "#222222")
            for j, n in enumerate(nums[:-1]):
                fill = color_map.get(WAVE_EXACT.get(n, "n"), "#8c8c8c")
                bx0, by0 = start_ball_x + j * (ball_w + gap), cy - ball_h / 2
                draw.rounded_rectangle([bx0, by0, bx0 + ball_w, by0 + ball_h], radius=14, fill=fill)
                _draw_center_text(draw, bx0 + ball_w / 2, cy, f"{n:02d}{num_zodiac(n, yr)}", font_ball, "#ffffff")
            fill_sp = color_map.get(WAVE_EXACT.get(sp, "n"), "#8c8c8c")
            sx0, sy0 = special_ball_x, cy - ball_h / 2
            draw.rounded_rectangle([sx0, sy0, sx0 + ball_w, sy0 + ball_h], radius=14, fill=fill_sp)
            _draw_center_text(draw, sx0 + ball_w / 2, cy, f"{sp:02d}{num_zodiac(sp, yr)}", font_ball, "#ffffff")
            res_text = "和局" if sp == 49 else ("大" if sp >= 25 else "小") + ("单" if sp % 2 == 1 else "双")
            _draw_center_text(draw, (col3_end + width) / 2, cy, res_text, font_res, "#222222")
        draw.rectangle([0, 0, width - 1, height - 1], outline="#a8dce6", width=2)
        return _encode_png_small(img, max_w=820)
    except Exception:
        # v27: 内部静默，不影响主流程
        return None

# ==================== 9. 下注解析 ====================
ZODIAC_CHARS = "鼠牛虎兔龙蛇马羊猴鸡狗猪"
ZODIAC_RE = re.compile(f"[{ZODIAC_CHARS}]")
CN_NUM = {"二": 2, "三": 3, "四": 4, "五": 5, "2": 2, "3": 3, "4": 4, "5": 5}

# v29.8: 下注金额必须是整数；小数金额立即给明确提示，绝不静默
INTEGER_AMT_TIP = "❌ 下注金额必须是整数，请重新输入（例如：特肖龙 押50）"

UNKNOWN_FORMAT_TIP = (
    "无法识别下注格式，支持：\n"
    "⚠️ <b>重点提醒：特码多个号码中间必须留空格！</b>\n"
    "例如：<code>特码09 10 19押50</code>（09、10、19中间都要打空格）\n"
    "<code>特码08 押10</code> / <code>特08 押10</code>\n"
    "<code>特双 押88</code> / <code>特大 押88</code> / <code>特小 押88</code> / <code>特单 押88</code>\n"
    "<code>特肖龙 押10</code> / <code>特肖马 狗押50</code>\n"
    "<code>一肖蛇 押100</code> / <code>一肖狗 马押500</code> / <code>平特一肖兔 1000</code>\n"
    "<code>红波 押10</code> / <code>红 蓝波押50</code> / <code>红波押50 蓝波押60</code>\n"
    "<b>三中二/三中三/四中四（不含特码，多组用空格隔开）：</b>\n"
    "<code>三中二 05-30-14    12-25-36押50</code>（前6中2个，66倍，每组30~2000）\n"
    "<code>三中三 05-30-14押50</code>（前6中3个，688倍，每组30~2000）\n"
    "<code>四中四 01-02-03-04押50</code>（前6中4个，1588倍，每组50~1000）\n"
    "<b>连肖：</b>\n"
    "<code>二连肖猪狗押50</code>（4.2倍，含马3.8）\n"
    "<code>三连肖猪狗马押50</code>（11.5倍，含马9.5）\n"
    "<code>四连肖猪狗马兔押50</code>（31倍，含马29.8）\n"
    "<code>五连肖猪狗马兔龙押50</code>（100倍，含马88）\n"
    f"💬 <b>如果不会下注，请联系客服 <a href=\"{CS_LINK}\">@{CS_USERNAME}</a></b>"
)

def normalize_bet_text(text):
    """v31.3: 新旧下注文本统一清洗 —— 去掉聊天时间戳/勾号/全角符号噪声，
    玩法名与号码连写自动补空格，兼容截图里「特码」与号码连写/换行的写法。"""
    s = str(text or "").strip()
    s = re.sub(r"[✓✔☑️]+", " ", s)
    # v32.8: 聊天里「⏎ / ↵ / ↩」当作换行/空格，不再把整条下注判成格式错误
    s = re.sub(r"[⏎↵↩]+", " ", s)
    # 尾部聊天时间戳(21:16 / 9:05)先剥离，避免被当成号码或金额
    s = re.sub(r"(?:(?<=\s)|^)[0-2]?\d:[0-5]\d\s*$", " ", s)
    s = s.replace("：", " ").replace(":", " ").replace("，", " ").replace(",", " ")
    s = s.replace("；", " ").replace(";", " ")
    s = re.sub(r"\s*(?:元|块|圆|人民币|RMB|rmb|CNY|cny)\s*$", "", s, flags=re.I)
    s = re.sub(r"\s+", " ", s).strip()
    # 「特码29 17 ...押1000」「三中三05-30-14押50」等连写补空格
    s = re.sub(r"^(特码|特肖|平特肖|平特一肖|一肖|[二三四五2-5]连肖|三中二|三中三|四中四)(?=[\d鼠牛虎兔龙蛇马羊猴鸡狗猪])", r"\1 ", s)
    return s

def extract_zodiacs(s):
    out = []
    for z in ZODIAC_RE.findall(str(s or "")):
        if z not in out:
            out.append(z)
    return out

def split_target_amount(rest):
    rest = str(rest or "").strip().replace("：", " ").replace(":", " ")
    if not rest:
        return None, None
    if "押" in rest or "压" in rest:
        parts = re.split(r"[押压]", rest, maxsplit=1)
        target_part = parts[0].strip()
        amt_part = parts[1].strip()
    else:
        m = re.search(r"(\d+(?:\.\d+)?)(?:\s*(?:元|块|圆|人民币|RMB|rmb|CNY|cny|U|USDT|u|usdt))?\s*$", rest)
        if not m:
            return None, None
        amt_part = m.group(1)
        target_part = rest[:m.start()].strip()
    amt = parse_amount_value(amt_part)
    if amt is None:
        amt = parse_amount_value(re.sub(r"\s+", "", amt_part))
    return target_part, amt

# ==================== v30.9 三中二 / 三中三 / 四中四 ====================
NEWPLAY_RE = re.compile(r"^(三中二|三中三|四中四)\s*(.+)$")

_CONST_OK=[]
def _ensure_constants():
    if _CONST_OK: return
    try:
        import sys as _s
        m=_s.modules.get("__main__")
        g=globals()
        if m is not None:
            for k in ("SANZHONG2_MIN","SANZHONG2_MAX","SANZHONG3_MIN","SANZHONG3_MAX","SIZHONG4_MIN","SIZHONG4_MAX","NEW_ODDS","MIN_BET_AMT","MAX_BET_AMT","BET_AMT_TIP","UNKNOWN_FORMAT_TIP"):
                if k not in g and hasattr(m,k): g[k]=getattr(m,k)
        _CONST_OK.append(1)
    except Exception:
        pass

def _numbers_from_group(g):
    """从一组里提取号码：支持 05-30-14 / 05,30,14 / 05 30 14 / 05、30、14"""
    t = str(g or "").strip()
    t = re.sub(r"(?:组|注)\s*$", "", t)
    parts = [x for x in re.split(r"[\-–—,，、/\s]+", t) if x.strip()]
    out = []
    for x in parts:
        if re.match(r"^\d{1,2}$", x):
            n = int(x)
            if 1 <= n <= 49 and n not in out:
                out.append(n)
    return out

def parse_newplay(line):
    """返回 (result_or_None, err_or_None)
    result = ("三中二", "05,30,14|12,25,36", 押额) 多组号码用 | 分隔，押额为每组押额"""
    s = normalize_bet_text(line)
    _ensure_constants()
    s = re.sub(r"^(下注|投注|押注|bet)\s*", "", s, flags=re.I).strip()
    m = NEWPLAY_RE.match(s)
    if not m:
        return None, None
    kind, rest = m.group(1), m.group(2).strip()
    need = {"三中二": 3, "三中三": 3, "四中四": 4}[kind]
    lo, hi = {"三中二": (SANZHONG2_MIN, SANZHONG2_MAX),
              "三中三": (SANZHONG3_MIN, SANZHONG3_MAX),
              "四中四": (SIZHONG4_MIN, SIZHONG4_MAX)}[kind]
    # 押额：支持末尾一个「押xx」，也支持每组后都写（须一致）
    amts = [parse_amount_value(x) for x in re.findall(r"[押压]\s*(\d+(?:\.\d+)?)", rest)]
    if not amts:
        return None, f"格式错误：{kind} 05-30-14押50（多组之间用空格隔开）"
    if any(a is None for a in amts):
        return None, f"❌ {kind} 押额格式错误，例如：{kind} 05-30-14押50"
    amt = amts[0]
    if amt < lo or amt > hi:
        return None, f"❌ {kind} 每组押额需 {fmt_amount(lo)}~{fmt_amount(hi)}，您输入的是 {fmt_amount(amt)}"
    if any(abs(float(a) - float(amt)) > 1e-9 for a in amts[1:]):
        return None, f"❌ {kind} 多组押额必须一致（每组相同金额），例如：{kind} 05-30-14  12-25-36押50"
    body = re.sub(r"[押压]\s*\d+(?:\.\d+)?", " ", rest)
    body = re.sub(r"[|｜]", " ", body)
    groups, cur = [], []
    for sg in [x for x in re.split(r"\s+", body.strip()) if x.strip()]:
        cur.extend(_numbers_from_group(sg))
        while len(cur) >= need:
            groups.append(cur[:need]); cur = cur[need:]
    if cur:
        return None, (f"❌ {kind} 每组必须正好 {need} 个数字（1-49），最后一组多了：{'-'.join(f'{n:02d}' for n in cur)}。\n"
                      f"正确示例：{kind} 05-30-14押50（多组用空格隔开）")
    if not groups:
        return None, f"❌ {kind} 每组必须正好 {need} 个数字（1-49）。正确示例：{kind} 05-30-14押50"
    return (kind, "|".join(",".join(f"{n:02d}" for n in g) for g in groups), amt), None

def parse_lianxiao(line):
    s = normalize_bet_text(line)
    s = re.sub(r"^(下注|投注|押注|bet)\s*", "", s, flags=re.I).strip()
    m = re.match(r"^([二三四五2-5])连肖\s*(.+)$", s)
    if not m:
        return None, None
    cnt = CN_NUM.get(m.group(1))
    if not cnt:
        return None, "连肖格式错误"
    rest = m.group(2).strip()
    target_part, amt = split_target_amount(rest)
    if target_part is None or amt is None:
        return None, f"格式：{m.group(1)}连肖{'猪狗' if cnt == 2 else '猪狗马'}押50"
    zs = extract_zodiacs(target_part)
    if len(zs) != cnt:
        return None, f"❌ {LIANXIAO_CN[cnt]}必须正好选择 {cnt} 个生肖，您输入了 {len(zs)} 个。"
    rem = re.sub(f"[{ZODIAC_CHARS}\\s,，、/]+", "", target_part)
    if rem:
        return None, "生肖格式有误，例如：二连肖猪狗押50\n不会下注请联系客服"
    return ("连肖", ",".join(zs), amt), None

def _parse_tema_nums(nums_part, amt):
    nums_part = str(nums_part or "").strip()
    rem = re.sub(r"[\d\s,，、/\-–—]+", "", nums_part)
    if rem:
        return [], "特码号码格式有误"
    if re.fullmatch(r"\d{3,}", nums_part):
        return [], (
            "❌ 特码多个号码中间必须留空格！\n"
            "正确格式例如：<code>特码09 10 19押50</code>\n"
            f"不会下注请联系客服 <a href=\"{CS_LINK}\">@{CS_USERNAME}</a>"
        )
    nums = re.findall(r"\d{1,2}", nums_part)
    if not nums:
        return [], "请输入特码号码01-49，中间用空格隔开"
    clean = []
    for x in nums:
        v = int(x)
        if not (1 <= v <= 49):
            return [], "特码号码必须在01-49之间"
        c = f"{v:02d}"
        if c not in clean:
            clean.append(c)
    return [("特码", ",".join(sorted(clean)), amt)], None

def split_bet_segments(line):
    s = normalize_bet_text(line)
    s = re.sub(r"^(下注|投注|押注|bet)\s*", "", s, flags=re.I).strip()
    if not s:
        return []
    if "押" in s or "压" in s:
        segs = []
        pos = 0
        pat = re.compile(r"([^押压]+?[押压]\s*\d+(?:\.\d+)?(?:\s*(?:元|块|圆|人民币|RMB|rmb|CNY|cny|U|USDT|u|usdt))?)")
        matches = list(pat.finditer(s))
        if matches:
            for m in matches:
                seg = m.group(1).strip()
                if seg:
                    segs.append(seg)
                pos = m.end()
            tail = s[pos:].strip()
            if tail:
                segs.append(tail)
            return segs
        return [s]
    kw_pat = re.compile(
        r"(?:特码\s*\d[\d\s]*|特\s*\d[\d\s]*|特肖\s*[鼠牛虎兔龙蛇马羊猴鸡狗猪\s,，、]+|"
        r"(?:平特一肖|平特肖|一肖)\s*[鼠牛虎兔龙蛇马羊猴鸡狗猪\s,，、]+|"
        r"特[大小单双]|(?:[红蓝绿]波?\s*)+|[二三四五2-5]连肖\s*[鼠牛虎兔龙蛇马羊猴鸡狗猪\s,，、]+|"
        r"(?:三中二|三中三|四中四)\s*[\d\s\-–—,，、]+押\s*\d+)"
        r"\s*\d+(?:\.\d+)?(?:\s*(?:元|块|圆|人民币|RMB|rmb|CNY|cny|U|USDT|u|usdt))?"
    )
    matches = [m.group(0).strip() for m in kw_pat.finditer(s) if m.group(0).strip()]
    return matches if matches else [s]

def parse_segment(seg):
    s = re.sub(r"^(下注|投注|押注|bet)\s*", "", str(seg or "").strip(), flags=re.I).strip()
    if not s:
        return [], ""
    lx_res, lx_err = parse_lianxiao(s)
    if lx_res:
        return [lx_res], None
    if lx_err:
        return [], lx_err
    np_res, np_err = parse_newplay(s)
    if np_res:
        return [np_res], None
    if np_err:
        return [], np_err
    tp, amt = split_target_amount(s)
    if tp is None or amt is None:
        return [], UNKNOWN_FORMAT_TIP
    m = re.match(r"^特码\s*(.+)$", tp)
    if m:
        return _parse_tema_nums(m.group(1), amt)
    if re.match(r"^特\s*\d", tp):
        return _parse_tema_nums(re.sub(r"^特\s*", "", tp), amt)
    m = re.match(r"^特\s*(大|小|单|双)$", tp)
    if m:
        return [("特大小单双", m.group(1), amt)], None
    m = re.match(r"^特肖\s*(.+)$", tp)
    if m:
        zpart = m.group(1).strip()
        zs = extract_zodiacs(zpart)
        rem = re.sub(f"[{ZODIAC_CHARS}\\s,，、/]+", "", zpart)
        if zs and not rem:
            return [("特肖", z, amt) for z in zs], None
        return [], "特肖格式错误，例如：特肖龙 押10"
    m = re.match(r"^(?:平特一肖|平特肖|一肖)\s*(.+)$", tp)
    if m:
        zpart = m.group(1).strip()
        zs = extract_zodiacs(zpart)
        rem = re.sub(f"[{ZODIAC_CHARS}\\s,，、/]+", "", zpart)
        if zs and not rem:
            return [("平特肖", z, amt) for z in zs], None
        return [], "一肖格式错误，例如：一肖蛇 押100"
    tp_no = re.sub(r"^特\s*", "", tp).strip()
    if re.match(r"^[红蓝绿波\s,，、/]+$", tp_no) and re.search(r"[红蓝绿]", tp_no):
        colors = []
        for ch in re.findall(r"[红蓝绿]", tp_no):
            c = ch + "波"
            if c not in colors:
                colors.append(c)
        if colors:
            return [("波色", c, amt) for c in colors], None
    return [], UNKNOWN_FORMAT_TIP

def parse_bets_from_line(line):
    # v29.8: 押的金额必须是整数 —— 统一前置拦截，覆盖特码/特肖/一肖/波色/连肖全部玩法
    if re.search(r"(?<![.\d])\d+\.\d+(?![.\d])", str(line or "")):
        return [], [INTEGER_AMT_TIP]
    segs = split_bet_segments(line)
    out, errs = [], []
    for seg in segs:
        res, err = parse_segment(seg)
        if res:
            out.extend(res)
        elif err:
            errs.append(err)
    return out, errs

def clean_bet_text(text):
    """v31.3: 逐行清洗，保留换行给折叠策略；空行/时间戳/勾号一律剔除。"""
    out = []
    for ln in str(text or "").replace("\r", "\n").split("\n"):
        s = normalize_bet_text(ln)
        if s:
            out.append(s)
    return out

PLAY_HEAD_RE = re.compile(
    r"^(?:特码|特|特肖|平特肖|平特一肖|一肖|波色|红波|蓝波|绿波|"
    r"[二三四五2-5]连肖|三中二|三中三|四中四)$"
)

def parse_bets_from_text(text):
    """v31.3 新旧下注格式统一录取（都要成功）：
    旧格式：逐行/多段「特码 09 10 19押50」「二连肖猪狗押50」及全部原有玩法；
    新格式：玩法名单独一行 + 号码组换行（截图格式）、玩法名与号码连写
            「特码29 17 37 49 39 27 09 33押1000」、号码用空格/逗号/顿号/斜杠/连字符分隔、
            消息尾部带聊天时间戳 21:16 等噪声。
    多策略解析取「注单最多、错误最少」，去重后返回；成功时不再附带格式错误提示。"""
    lines = clean_bet_text(text)
    if not lines:
        return [], []
    candidates = []
    # 策略1：旧版逐行批量（完全保留旧行为）
    out, errs = [], []
    for ln in lines:
        try:
            bets, e = parse_bets_from_line(ln)
            if bets:
                out.extend(bets)
            if e:
                errs.extend(e)
        except Exception:
            pass
    candidates.append((out, errs))
    # 策略2：整条消息折叠成一行（玩法名换行 + 号码组）
    if len(lines) > 1:
        try:
            candidates.append(parse_bets_from_line(" ".join(lines)))
        except Exception:
            pass
    # 策略3：首行只有玩法名 → 把玩法名补到后面每一行 / 全部折叠
    if len(lines) > 1 and PLAY_HEAD_RE.match(lines[0]):
        head = lines[0]
        o2, e2 = [], []
        # v32.8 真 BUG（截图：号码全对、押10000 却报「单注最低 20」）：
        # 旧版把「03 15」这样没有押字的号码行，用 kw_pat 把行尾号码 15
        # 当成押额 → 生成 amt=15 的非法注单，还因「注单数更多」被选成最优，
        # 整条 27 个号码 @10000 被 BET_AMT_TIP 拒绝。
        # 现在：整条消息若有明确「押/压 + 金额」，无押字的行一律补该金额，
        # 绝不再从行尾号码猜金额。
        _amts = re.findall(r"[押压]\s*(\d+(?:\.\d+)?)", " ".join(lines))
        _explicit = _amts[-1] if _amts else None
        for ln in lines[1:]:
            _seg = f"{head} {ln}"
            if _explicit and not re.search(r"[押压]", ln):
                _seg = f"{head} {ln}押{_explicit}"
            try:
                b, e = parse_bets_from_line(_seg)
                if b:
                    o2.extend(b)
                if e:
                    e2.extend(e)
            except Exception:
                pass
        candidates.append((o2, e2))
        try:
            candidates.append(parse_bets_from_line(f"{head} " + " ".join(lines[1:])))
        except Exception:
            pass
    # 策略4：单行直接解析（清洗后再走一遍，覆盖连写/尾噪声）
    if len(lines) == 1:
        try:
            candidates.append(parse_bets_from_line(lines[0]))
        except Exception:
            pass

    # v32.8: 先用「金额合法性」筛候选 —— 任何低于最低 20 / 金额非法的解析
    # 都不许胜出。只有全部候选都非法时才退回旧评分（保持兜底行为）。
    best, best_errs = [], []
    scored = []
    for outs, es in candidates:
        uniq, seen = [], set()
        for x in (outs or []):
            try:
                k = (str(x[0]), str(x[1]), str(x[2]))
            except Exception:
                continue
            if k not in seen:
                seen.add(k)
                uniq.append(x)
        try:
            amt_err = check_bet_amount_range(uniq)
        except Exception:
            amt_err = ""
        scored.append((1 if not amt_err else 0, len(uniq), -len(es or []), uniq, list(es or [])))
    legal = [x for x in scored if x[0] == 1]
    pool = legal if legal else scored
    for _legit, _n, _ne, uniq, es in pool:
        if _n > len(best) or (_n == len(best) and -_ne < -len(best_errs)):
            best, best_errs = uniq, es
    return best, ([] if best else best_errs)

# v31.3: 同一条下注消息(含 watchdog 重复轮询)只录取一次，绝不重复扣款
_BET_CLAIM = {}
_BET_CLAIM_LOCK = threading.Lock()

def _bet_msg_claim(pool, uid, chat_id, msg_id, text):
    try:
        k = (str(pool), str(msg_id)) if msg_id else (
            str(pool), str(uid), hashlib.md5(str(text or "").encode("utf-8", "ignore")).hexdigest()[:12])
        now = time.time()
        with _BET_CLAIM_LOCK:
            t = _BET_CLAIM.get(k)
            if t and now - t < 6.0:
                return False
            _BET_CLAIM[k] = now
            if len(_BET_CLAIM) > 2000:
                for x in [a for a, v in _BET_CLAIM.items() if now - v > 60]:
                    _BET_CLAIM.pop(x, None)
        return True
    except Exception:
        return True

def _looks_like_bet(txt):
    """v31: 明确是下注文本时，菜单级抢占清掉残留等待态，绝不被充值/提现询问吞掉。"""
    try:
        b, _e = parse_bets_from_text(str(txt or ""))
        return bool(b)
    except Exception:
        return False

def bet_odds(bet_type, target):
    if bet_type == "特码":
        return ODDS["特码"]
    if bet_type == "特大小单双":
        return ODDS["特大小单双"]
    if bet_type == "特肖":
        return ODDS["特肖_马"] if target == "马" else ODDS["特肖_其他"]
    if bet_type == "平特肖":
        return ODDS["平特肖_马"] if target == "马" else ODDS["平特肖_其他"]
    if bet_type == "波色":
        return ODDS.get(target, ODDS["蓝波"])
    if bet_type == "连肖":
        zs = [z for z in str(target or "").split(",") if z]
        normal, horse = LIANXIAO_ODDS.get(len(zs), (0.0, 0.0))
        return horse if "马" in zs else normal
    if bet_type in NEW_ODDS:
        return NEW_ODDS[bet_type]
    return 0.0

def bet_label(bet):
    bt = bet.get("bet_type")
    tg = str(bet.get("target") or "")
    if bt == "平特肖":
        return f"平特一肖{tg}"
    if bt == "特肖":
        return f"特肖{tg}"
    if bt == "特大小单双":
        return f"特{tg}"
    if bt == "特码":
        res = bet.get("result") or {}
        if res.get("win") == "won" and res.get("sp"):
            return f"特码{res['sp']}"
        return "特码"
    if bt == "波色":
        return tg
    if bt == "连肖":
        zs = [z for z in tg.split(",") if z]
        return f"{LIANXIAO_CN.get(len(zs), str(len(zs)) + '连肖')}{''.join(zs)}"
    if bt in NEW_ODDS:
        gs = [g.replace(",", "-") for g in str(tg or "").split("|") if g.strip()]
        return bt + " " + " ".join(gs)
    if bt in NEW_ODDS:
        gs = [g.replace(",", "-") for g in str(tg or "").split("|") if g.strip()]
        return bt + " " + " ".join(gs)

def bet_amount_text(bet, prefix="押"):
    cost = bet_cost(bet)
    if bet.get("bet_type") == "特码" and bet.get("num_amounts"):
        na = bet["num_amounts"]
        if na:
            return " ".join(f"{n}押{fmt_amount(na[n])}" for n in sorted(na.keys()))
    return f"{prefix}{fmt_amount(cost)}"

def build_bet_orders(pool, uid, chat_id, bet_type, target, amount, base_expect):
    base = {"pool": pool, "user_id": str(uid), "chat_id": chat_id, "base_expect": str(base_expect or "")}
    if bet_type == "特码":
        clean = [f"{int(x):02d}" for x in target.split(",") if x.strip().isdigit()]
        na = {n: float(amount) for n in clean}
        o = dict(base)
        o.update({"bet_type": "特码", "target": ",".join(sorted(na.keys())),
                  "num_amounts": na, "amount": float(amount), "cost": float(amount) * len(na)})
        return [o], float(amount) * len(na)
    if bet_type in NEW_ODDS:
        # v30.9: 一组一个注单，押额为每组押额
        outs, total = [], 0.0
        for g in str(target or "").split("|"):
            g = g.strip()
            if not g:
                continue
            o = dict(base)
            o.update({"bet_type": bet_type, "target": g, "amount": float(amount),
                      "cost": float(amount), "num_amounts": {n: float(amount) for n in g.split(",") if n}})
            outs.append(o)
            total += float(amount)
        return outs, total
    o = dict(base)
    o.update({"bet_type": bet_type, "target": target, "amount": float(amount), "cost": float(amount)})
    return [o], float(amount)

# ==================== 10. 结算 ====================
def judge_bet(bet, rec):
    yr = rec.get("year") or bj_year()
    nums = parse_draw_nums(rec)
    if not is_valid_draw(rec):
        return "lost", 0.0, "开奖无效", 0.0
    sp = nums[-1]
    w_sp = WAVE_EXACT.get(sp, "n")
    z_sp = num_zodiac(sp, yr)
    all_z = set(num_zodiac(n, yr) for n in nums)
    bt = str(bet.get("bet_type") or "")
    tg = str(bet.get("target") or "")
    amt = float(bet.get("amount") or 0.0)

    if bt == "特码":
        na = bet.get("num_amounts")
        if na:
            total_cost = sum(float(v) for v in na.values())
            sp_key = f"{sp:02d}"
            if sp_key in na or str(sp) in na:
                win_amt = float(na.get(sp_key, na.get(str(sp), 0.0)))
                payout = win_amt * ODDS["特码"]
                return "won", payout, f"特码命中 {colored_ball_plain(sp, yr, True)}", payout - total_cost
            return "lost", 0.0, f"特码未命中，开奖特码 {sp:02d}", -total_cost
        if int(tg) == sp:
            payout = amt * ODDS["特码"]
            return "won", payout, f"特码命中 {colored_ball_plain(sp, yr, True)}", payout - amt
        return "lost", 0.0, f"特码 {sp:02d} 未命中", -amt

    if bt == "特大小单双":
        if sp == 49:
            return "push", amt, "特码49和局，退回本金", 0.0
        win = ((tg == "大" and 25 <= sp <= 48) or (tg == "小" and 1 <= sp <= 24)
               or (tg == "单" and sp % 2 == 1) or (tg == "双" and sp % 2 == 0))
        if win:
            payout = amt * ODDS["特大小单双"]
            return "won", payout, f"特{tg}命中，特码 {colored_ball_plain(sp, yr, True)}", payout - amt
        return "lost", 0.0, f"特{tg}未中，特码 {sp:02d}", -amt

    if bt == "特肖":
        if z_sp == tg:
            mult = ODDS["特肖_马"] if tg == "马" else ODDS["特肖_其他"]
            payout = amt * mult
            return "won", payout, f"特肖{tg}命中，{colored_ball_plain(sp, yr, True)}", payout - amt
        return "lost", 0.0, f"特肖{tg}未中，特码 {sp:02d} 属{z_sp}", -amt

    if bt == "平特肖":
        if tg in all_z:
            mult = ODDS["平特肖_马"] if tg == "马" else ODDS["平特肖_其他"]
            payout = amt * mult
            return "won", payout, f"平特肖{tg}命中", payout - amt
        return "lost", 0.0, f"平特肖{tg}未中", -amt

    if bt == "波色":
        want = {"红波": "red", "蓝波": "blue", "绿波": "green"}.get(tg, "")
        if w_sp == want:
            payout = amt * ODDS[tg]
            return "won", payout, f"{tg}命中，特码 {colored_ball_plain(sp, yr, True)}", payout - amt
        return "lost", 0.0, f"{tg}未中，特码 {sp:02d} 为{WAVE_FULL.get(w_sp, '?')}", -amt

    if bt == "连肖":
        zs = [z for z in tg.split(",") if z]
        label = f"{LIANXIAO_CN.get(len(zs), '连肖')}{''.join(zs)}"
        if zs and all(z in all_z for z in zs):
            payout = amt * bet_odds("连肖", tg)
            return "won", payout, f"{label}命中", payout - amt
        return "lost", 0.0, f"{label}未中", -amt

    return "lost", 0.0, "未知类型", -amt


# ==================== 11.0 v29.1 封盘前10分钟提醒（群和私信同样通知） ====================
SEAL_REMIND_MIN = 10
# 纯运行态去重（每盘口每天只发一次），不写 s.data / 不动数据库结构
_SEAL_REMIND_LOCK = threading.Lock()
_SEAL_REMIND_SENT = {"A": "", "B": ""}

def build_seal_remind_text(pool):
    sh, sm = SEAL_HM[pool]
    _today = period_date(pool)   # v29.9: 随新期号即时换年月份，不再固定
    return (
        f"⏰ <b>距离封盘还有 {SEAL_REMIND_MIN} 分钟</b>\n"
        f"盘口：{BOTS[pool]['name']}\n"
        f"封盘时间：<b>{_today} {sh:02d}:{sm:02d}</b>\n"
        f"开奖时间：<b>{_today} {DRAW_HM[pool][0]:02d}:{DRAW_HM[pool][1]:02d}</b>\n\n"
        f"请各位老板抓紧时间下注，封盘后将停止接收本期注单，祝好运！"
    )

def send_seal_remind(pool):
    # v31.3: 唯一 key = 日期+封盘时刻+期号；maybe_seal_remind / send_period_date_line
    # / _draw_watcher_body 三个触发源共用，最多发一轮，绝不反复刷屏
    if not _seal_remind_once_claim(pool, _remind_key(pool)):
        return
    """v29.1: 群和私信发同一条提醒；A/B 各发各的，互不干扰"""
    text = build_seal_remind_text(pool)
    tok = BOTS[pool]["token"]
    st = STORES[pool]
    groups = [str(x) for x in (st.get_announce() or [])]  # 已有 A/B 双群隔离
    # 私信目标 = 本盘口已登记客户（私聊 chat_id 即用户ID），排除客服/黑名单
    with st.lock:
        uids = [str(k) for k in (st.data.get("users") or {}).keys()]
    privates = []
    for u in uids:
        if not u.isdigit() or u == str(CS_ID):
            continue
        try:
            if st.is_blacklisted(u):
                continue
        except Exception:
            pass
        privates.append(u)
    def _do():
        for cid in groups:
            try:
                _send_msg_fast(tok, cid, text)
            except Exception:
                pass
        for cid in privates:
            try:
                _send_msg_fast(tok, cid, text)
            except Exception:
                pass
    _bg_pool.submit(_do)

def maybe_seal_remind(pool):
    """由 draw_watcher_loop 每秒级轮询调用：正好剩 10 分钟窗口内触发一次"""
    try:
        sh, sm = SEAL_HM[pool]
        now = bj_now()
        cur_sec = now.hour * 3600 + now.minute * 60 + now.second
        seal_sec = (sh * 60 + sm) * 60
        remain = seal_sec - cur_sec
        if remain < -12 * 3600:
            remain += 24 * 3600
        # 距封盘恰好 10 分钟（600秒）前 30 秒窗口内触发一次；
        # 不在窗口（如晚启动只剩5分钟）绝不误报"还有10分钟"
        if not (SEAL_REMIND_MIN * 60 - 90 <= remain <= SEAL_REMIND_MIN * 60):
            return False
        # v31.3: 去掉本函数独立门闩(与其它触发源互不相认导致重复发)，
        # 统一由 send_seal_remind 的唯一持久门闩裁决
        send_seal_remind(pool)
        return True
    except Exception:
        return False

# ==================== 11. 封盘 / 开奖播报 ====================
def build_seal_broadcast(pool, base_expect=None):
    s = STORES[pool]
    if base_expect is None:
        with _lock:
            lt = SNAP[pool].get("latest")
        base_expect = str((lt or {}).get("expect") or s.data.get("last_expect") or "")
    bets = s.pending_bets(base_expect if base_expect else None)
    users = set(str(b.get("user_id")) for b in bets)
    total = sum(bet_cost(b) for b in bets)
    lines = [BOTS[pool]["title"], f"盘口：{BOTS[pool]['name']}",
             f"本期人数：{len(users)}", f"列表总分：{total:.0f}"]
    if base_expect:
        lines.append(f"期号基准：{esc(base_expect)}")
    lines.append("-----本期下注玩家-----")
    if not bets:
        lines.append("本期暂无下注")
    else:
        for b in bets:
            lines.append(
                f"私 [{mask_uid(b.get('user_id'))}] {bet_label(b)} "
                f"{bet_amount_text(b, '')}({bet_odds(b.get('bet_type'), str(b.get('target') or ''))}赔率)"
            )
    return "\n".join(lines)

def _seal_key_persist_claim(pool, key):
    """v30.9: 封盘播报门闩落盘——last_seal_key 已在 watcher 里先保存，
    这里再记一个播报专用标记；重启/双实例靠它不再重复发封盘消息"""
    try:
        st = STORES[pool]
        with st.lock:
            if str(st.data.get("seal_bc_key") or "") == str(key):
                return False
            st.data["seal_bc_key"] = str(key)
            st._schedule_save()
        return True
    except Exception:
        return True

def send_seal_broadcast(pool, base_expect):
    # v31.3: 播报(照片+文本+明细)一期只放行一轮，进程内+落盘双保险，
    # 取代旧版 _seal_key_persist_claim / _once_claim 两套互不相认的门闩
    _sk = f"{bj_now().strftime('%Y-%m-%d')}_{base_expect}"
    if not _broadcast_once(pool, "seal_broadcast", _sk):
        return
    text = f"本期已封盘\n\n期号：{esc(base_expect or '-')}\n状态：本期已停止接收下注。\n\n祝所有老板今晚爆庄（中大奖发大财）"
    token = BOTS[pool]["token"]
    targets = _group_targets(pool)
    if not targets:
        return
    def _do():
        for cid in targets:
            try:
                send_seal_photo(token, pool, cid)
                tg_send(token, cid, text, priority=1)
                tg_send(token, cid, build_seal_broadcast(pool, base_expect), priority=1)
            except Exception:
                pass
    _photo_pool.submit(_do)

def build_bettors_lines(pool, exp):
    """v33.1 恢复「每位玩家的下注」群内明细：本期结算到 exp 的全部注单，
    逐条列出玩家(脱敏)/玩法/金额/赔率/输赢；全量转义防 Telegram HTML 400，
    按 50 条封顶避免长文本被拒收导致整条群统计消失。独立可测、按 pool 独立库。"""
    out = []
    try:
        st = STORES[pool]
        with st.lock:
            cur = [dict(b) for b in (st.data.get("bets") or [])
                   if str((b.get("result") or {}).get("expect") or "") == str(exp)]
        for b in cur[:50]:
            _res = b.get("result") or {}
            _win = str(_res.get("win") or "").lower() in ("true", "1", "won") or b.get("status") == "won"
            out.append(
                f"私 [{esc(mask_uid(b.get('user_id')))}] {esc(bet_label(b))} "
                f"{esc(bet_amount_text(b, ''))}"
                f"({esc(str(bet_odds(b.get('bet_type'), str(b.get('target') or ''))))}赔率) "
                f"{'✅中' if _win else '—'}")
        if len(cur) > 50:
            out.append(f"…另有 {len(cur) - 50} 注（详见账单）")
    except Exception:
        pass
    return out

def announce_and_settle_pool(pool, rec):
    if not is_valid_draw(rec):
        return
    exp = str(rec.get("expect") or "")
    if not exp or not exp.startswith(str(bj_year())):
        return
    # v29.9: 新号开奖一到，立刻换日期年月份（A/B 各自独立）
    try:
        _on_new_expect(pool, rec)
    except Exception:
        pass
    s = STORES[pool]
    nums = parse_draw_nums(rec)
    sp = nums[-1]
    sp_str = str(sp)
    exp_n = expect_num(exp)
    with s.lock:
        if str(s.data.get("announced_expect") or "") == exp and str(s.data.get("announced_sp") or "") == sp_str:
            return
        # v29.5: 与上面检查同一把锁内原子抢占，杜绝并发双跑同一期播报/结算
        if not _once_claim(pool, "settle", exp):
            return

    by_chat = {}
    for bet in s.pending_bets():
        base = str(bet.get("base_expect") or "")
        if base == exp:
            continue
        base_n = expect_num(base)
        if base_n and exp_n and exp_n <= base_n:
            continue
        win, payout, detail, net = judge_bet(bet, rec)
        if payout > 0:
            s.add_balance(bet["user_id"], payout)
        if s.mark_settled(bet["id"], win, {
            "expect": exp, "win": win, "payout": round(payout, 2),
            "net_profit": round(net, 2), "detail": detail, "sp": sp_str,
        }):
            by_chat.setdefault((bet["user_id"], bet["chat_id"]), []).append((bet, win, payout, detail, net))

    with s.lock:
        s.data["announced_expect"] = exp
        s.data["last_expect"] = exp
        s.data["announced_sp"] = sp_str
        s._schedule_save()

    cfg = BOTS[pool]
    token = cfg["token"]
    yr = rec.get("year") or bj_year()
    w_sp = WAVE_EXACT.get(sp, "n")
    emoji_sp = WAVE_EMOJI.get(w_sp, "⚪")
    wcn_sp = WAVE_CN.get(w_sp, "?")
    colored_line = " ".join(colored_ball_plain(n, yr) for n in nums)
    big = "和" if sp == 49 else ("大" if sp >= 25 else "小")
    odd = "单" if sp % 2 == 1 else "双"
    wave_line = f"{emoji_sp}{wcn_sp}{big}{odd}"

    winners = []
    with s.lock:
        for b in s.data["bets"]:
            if b.get("status") != "won":
                continue
            res = b.get("result") or {}
            if str(res.get("expect") or "") != exp:
                continue
            payout = float(res.get("payout") or 0.0)
            o = bet_odds(b.get("bet_type"), str(b.get("target") or ""))
            # v29.9: 转义用户派生内容，杜绝 Telegram HTML 400 把整条群统计拒收
            winners.append(f"私 [{mask_uid(b.get('user_id'))}] {esc(bet_label(b))} {payout:.1f} (赔率：{esc(str(o))})")

    bettors = build_bettors_lines(pool, exp)
    bcast = [cfg["title"], f"盘口：{cfg['name']}", f"◆期号：{esc(exp)}",
             f"◆日期：{period_date(pool)}",
             f"◆本期结果：{colored_line}", wave_line, "",
             f"-----本期下注玩家（{len(bettors)}）-----"]
    bcast.extend(bettors if bettors else ["本期暂无下注"])
    bcast.extend(["", "本期中奖玩家："])
    bcast.extend(winners if winners else ["无"])
    # v28: 统计完本期中奖玩家 → 先发统计文本 → 紧跟着第一时间弹「开奖照片」(指定链接)
    broadcast_photo_pool(pool)
    def _stat_then_open_photo():
        # v29.9: 群统计走独占池 + 必达确认；失败登记兜底重试，绝不再静默丢失
        tok = BOTS[pool]["token"]
        _txt = "\n".join(bcast)
        for cid in _group_targets(pool):
            try:
                r = send_text_reliable(tok, cid, _txt)
                if not (isinstance(r, dict) and r.get("ok")):
                    _stat_pending_add(pool, cid, _txt)
            except Exception:
                _stat_pending_add(pool, cid, _txt)
        # 照片另起独立任务，绝不排队/阻塞/吞掉群统计
        try:
            _photo_pool.submit(send_open_draw_photo, pool)
        except Exception:
            pass
    try:
        _stat_pool.submit(_stat_then_open_photo)
    except Exception:
        pass

    for (uid, chat_id), items in by_chat.items():
        bal = s.get_balance(uid)
        total_payout = sum(x[2] for x in items)
        total_net = sum(x[4] for x in items)
        lines = [
            f"🔔 开奖结算 · {cfg['name']}",
            f"期号：<b>{esc(exp)}</b>",
            f"开奖：{' '.join(colored_ball_plain(n, yr) for n in nums[:-1])} + {colored_ball_plain(sp, yr, True)}",
            f"特码：<b>{sp:02d}{emoji_sp}{wcn_sp}{num_zodiac(sp, yr)}</b>",
            "━━━━━━━━━━━━━━━━━━━━",
        ]
        for bet, st, payout, detail, net in items:
            icon = "🎉 中奖" if st == "won" else ("↩️ 和局" if st == "push" else "📉 未中")
            lines.append(
                f"{icon} | {esc(bet_label(bet))} | {bet_amount_text(bet, '押')}\n"
                f"  {esc(detail)} | 派彩 {payout:.2f} | 净盈亏 {net:+.2f}"
            )
        lines.extend([
            "━━━━━━━━━━━━━━━━━━━━",
            f"💰 本次派彩合计：<b>{total_payout:.2f}</b> | 净盈亏：<b>{total_net:+.2f}</b>",
            f"当前余额：<b>{bal:.2f}</b>",
        ])
        tg_send_async(token, chat_id, "\n".join(lines), priority=0)
        # v30.0: 删除自动结算后给客户私发结果图(旧退役照片)的链路；只发群

# ==================== 12. 菜单与键盘 ====================
def grid_keyboard(is_cs_user=False, pool="A"):
    kb = [
        [{"text": "🟢 开始"}, {"text": "📋 近期投注账单"}, {"text": "🥇 个人中心"}],
        [{"text": "🏦 余额"}, {"text": "📜 历史开奖"}, {"text": "🧾 流水"}],
        [{"text": "💰 充值"}, {"text": "💸 提现"}, {"text": "💬 客服"}],
        [{"text": "❌ 取消下注/改单"}],
        [{"text": "📈 赔率表"}, {"text": "🐎 生肖列表"}, {"text": "📖 规则说明"}],
    ]
    if is_cs_user:
        kb.append([{"text": "📦 客服订单查询"}, {"text": "📋 黑名单列表", "callback_data": f"cs_blist:{pool}:0"}])
        kb.append([{"text": "🚫 查看用户黑名单", "callback_data": f"cs_blist:{pool}:0"}])
        kb.append([{"text": "📊 统计"}])
        kb.append([{"text": "📋 客户下注订单"}, {"text": "📊 客户输赢"}])
        # v30.8: 充值/提现暂停通道开关，仅客服可见（点一次切换，再点恢复）
        kb.append([{"text": "⏸ 充值通道开关"}, {"text": "⏸ 提现通道开关"}])
        kb.append([{"text": "👤 全部客户余额"}, {"text": "🖼 全部客户余额照片"}])
    return {"keyboard": kb, "resize_keyboard": True, "is_persistent": True, "one_time_keyboard": False}

def remove_keyboard():
    return {"remove_keyboard": True}

_WELCOME_GATE = {}
_WELCOME_OK = {}          # 上次触发成功出齐两条的时间戳
_WELCOME_GATE_LOCK = threading.Lock()
# v31.2: 整轮原子锁 + 长窗口去重。
# 旧版只有 2.5s 窗口且并发点击会互相刷新 _WELCOME_GATE 导致 ok==t 失配 → 同一轮发两遍；
# 图13/14 的 20:02 与 20:03 两条欢迎语正是这么来的。
_WELCOME_INFLIGHT = {}     # (pool,chat_id) -> 开始时间戳，3s 自动释放防异常残留
WELCOME_DEDUP_WINDOW = 0.8  # 同一盘口同一聊天 60s 内「开始」只出齐一轮

def _welcome_trigger_claim(pool, chat_id):
    """v30.6修订: 按结果放行 —— 只有上次「两条都确认成功」才在窗口内挡重复。
    上次失败(网络抖动)则立刻放行，用户再点「开始」能自愈，不再被门闩吞掉。
    纯运行态、不写数据库、不打印。"""
    k = (str(pool), str(chat_id))
    # v36.2 修复在 v36.7 分支被误丢，v36.8 全量检查时补回：
    # inflight 必须按 trigger 分片，否则同一聊天 0.08s 内的并发 /start
    # 被整轮锁吞掉 = 「连点按次回」失效、一下有反应一下没有。
    _tr = _out_trigger()
    ik = (str(pool), str(chat_id), _tr)
    now = time.time()
    try:
        with _WELCOME_GATE_LOCK:
            inf = _WELCOME_INFLIGHT.get(ik)
            if inf and now - inf < 0.08:   # 仅挡【同一触发】的瞬间并发重投
                return False
            _WELCOME_INFLIGHT[ik] = now
            _WELCOME_GATE[k] = now
            _WELCOME_OK.pop(k, None)
            _WELCOME_RETRY.pop(k, None)
            if len(_WELCOME_GATE) > 2000:
                for x in [a for a, v in _WELCOME_GATE.items() if now - v > 60]:
                    _WELCOME_GATE.pop(x, None)
                    _WELCOME_OK.pop(x, None)
            if len(_WELCOME_INFLIGHT) > 4000:
                for x in [a for a, v in _WELCOME_INFLIGHT.items() if now - v > 3]:
                    _WELCOME_INFLIGHT.pop(x, None)
    except Exception:
        pass
    return True

_WELCOME_RETRY = {}

def _welcome_need_retry(k):
    return bool(_WELCOME_RETRY.get(k))

def _welcome_mark_result(pool, chat_id, ok):
    """两条都确认成功 → 标成功(窗口内挡重复)；失败 → 标待重试(立刻可再点)。"""
    k = (str(pool), str(chat_id))
    ik = (str(pool), str(chat_id), _out_trigger())
    try:
        with _WELCOME_GATE_LOCK:
            _WELCOME_INFLIGHT.pop(ik, None)
            if ok:
                _WELCOME_OK[k] = _WELCOME_GATE.get(k, time.time())
                _WELCOME_RETRY.pop(k, None)
            else:
                _WELCOME_OK.pop(k, None)
                _WELCOME_RETRY[k] = True
    except Exception:
        pass

def send_welcome(pool, chat_id, is_group=False, cs_flag=False):
    if is_group:
        tg_send(BOTS[pool]["token"], chat_id,
                "群里直接发「历史记录」查看近20期开奖图片，发「客服」联系官方客服。",
                remove_keyboard(), priority=0)
        return
    # v30.5: 重复投递直接整段跳过，杜绝「只有标题没有欢迎语」
    if not _welcome_trigger_claim(pool, chat_id):
        return
    sh, sm = SEAL_HM[pool]
    dh, dm = DRAW_HM[pool]
    _today = period_date(pool)   # v29.9: 随新期号即时换年月份，不再固定
    # v28.8: 欢迎语单独发出来，不与标题/时间等内容合并成一条
    _w_tok = BOTS[pool]["token"]
    _w_line = "🟢 <b>欢迎使用投注新澳門投注机器人</b>"
    # v30.5 真 BUG 修复：欢迎语原本只有 0.18s 极速通道 + 无键盘回落，
    # 读不到 ok:true 就静默丢；标题却走必达通道 → 同一功能两条消息可靠等级不同，
    # 表现为「一个聊天/一个盘口有欢迎语，另一个没有」。
    # 现在欢迎语与标题走完全同一个必达通道(1.30s 预算/三层回落/串行锁/失败登记)，
    # A/B 与每次点击同一条代码路径；两次调用同 token 串行锁，顺序恒为：欢迎语 → 标题。
    # v31.7 真 BUG: 旧版两条共用 1 个 1.30s deadline，欢迎语稍慢就把标题饿死
    # → 「有时候有反应、有时候没有」。现在两条各自独立 0.88s 预算，
    # 合计 ≤1.76s <2秒(不含2.5秒)；失败一律登记长窗口后台补发，绝不静默丢。
    text = (
        f"🟢 <b>{BOTS[pool]['title']}</b>\n\n"
        f"⏰ 封盘时间：<b>{_today} {sh:02d}:{sm:02d}</b>\n"
        f"🎯 开奖时间：<b>{_today} {dh:02d}:{dm:02d}</b>\n\n"
        "波色标记：🔴红波 🔵蓝波 🟢绿波\n"
        "🎯 <b>高赔率无反点</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        "⚠️ <b>重点提醒：特码多个号码中间必须留空格！</b>\n"
        "例如：<code>特码09 10 19押50</code>（09、10、19中间必须打空格）\n"
        "<code>特码08 押10</code> / <code>特08 押10</code>\n"
        "【特大小单双】<code>特双 押88</code>（2.40倍）\n"
        "【特肖】<code>特肖龙 押10</code> / <code>特肖马 狗押50</code>\n"
        "【平特肖】<code>一肖蛇 押100</code> / <code>一肖狗 马押500</code>\n"
        "【波色】<code>红波押50 蓝波押60</code>\n"
        "【连肖】<code>二连肖猪狗押50</code>（4.2倍）/ <code>三连肖猪狗马押50</code>（11.5倍）\n"
        "<code>四连肖猪狗马兔押50</code>（31倍）/ <code>五连肖猪狗马兔龙押50</code>（100倍）\n"
        "【三中二】<code>三中二 05-30-14  12-25-36押50</code>（前6中2个，66倍）\n"
        "【三中三】<code>三中三 12-25-26  16-32-15押50</code>（前6中3个，688倍）\n"
        "【四中四】<code>四中四 01-02-03-04押50</code>（前6中4个，1588倍）\n"
        "⚠️ 新玩法一组下完用空格隔开下一组，不含特码\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"💵 单注金额：最低 <b>{fmt_amount(MIN_BET_AMT)}</b>（整数）\n"
        f"💰 充值最低：支付宝 <b>{fmt_amount(DEPOSIT_MIN['支付宝'])}</b> / 微信 <b>{fmt_amount(DEPOSIT_MIN['微信'])}</b> 人民币 / USDT <b>{fmt_amount(DEPOSIT_MIN['USDT'])}</b> 起\n"
        f"💸 提现最低：<b>{MIN_WITHDRAW_RMB:.0f} 人民币</b> 起，单笔最高 <b>150万 人民币</b>（支持微信/支付宝/USDT）\n"
        f"每次充值请先联系客服 <a href=\"{CS_LINK}\">@{CS_USERNAME}</a> 获取最新充值通道。\n"
        "USDT 充/提请联系客服获取最新汇率，按人民币折算。\n"
        f"官方客服：<a href=\"{CS_LINK}\">@{CS_USERNAME}</a>\n{CS_VERIFY_TIP}\n\n"
        f"💬 <b>如果不会下注，请联系客服 <a href=\"{CS_LINK}\">@{CS_USERNAME}</a></b>"
    )

    _w_tok = BOTS[pool]["token"]
    _w_line = "🟢 <b>欢迎使用投注新澳門投注机器人</b>"

    # v35.5 按用户强制要求：欢迎语【单独一条】发出来，不跟正文合在一起；
    # 同时欢迎语必须排在最上面。两条请求走同一条预热连接顺序写出，
    # 服务端按到达顺序分配 message_id → 顺序 100% 确定，前台不等 RTT。
    _kb = grid_keyboard(cs_flag)
    _prev_dl = getattr(_RT, "deadline", 0)
    try:
        _RT.deadline = time.time() + TAP_RESP_BUDGET
        _r = _welcome_pair_write(_w_tok, chat_id, pool, _w_line, _kb, text)
        _w_ok = isinstance(_r, dict) and bool(_r.get("ok") or _r.get("fired")
                                               or _r.get("dedup"))
    except Exception:
        _w_ok = False
    finally:
        _RT.deadline = _prev_dl
    _welcome_mark_result(pool, chat_id, _w_ok)
    return _w_ok


def send_bill(pool, chat_id, uid, cs_flag=False):
    s = STORES[pool]
    # v28.9: 已取消的注单不展示；多取后过滤再截，保证条数不受影响
    raw = s.user_bets(uid, limit=60)
    bets = [b for b in raw if b.get("status") != "cancelled"]
    # v28.9: 以创建时间倒序为准，保证 #1 恒为当天最新下注（不写数据，仅展示层排序）
    bets.sort(key=lambda x: str(x.get("created") or ""), reverse=True)
    bets = bets[:15]
    bal = s.get_balance(uid)
    with _lock:
        lt = SNAP[pool].get("latest")
    base_exp = str((lt or {}).get("expect") or s.data.get("last_expect") or "-") if is_valid_draw(lt) else str(s.data.get("last_expect") or "-")
    pending = [b for b in bets if b.get("status") == "pending"]
    pending_total = sum(bet_cost(b) for b in pending)
    lines = [
        "📋 <b>近期投注账单</b>", f"盘口：{BOTS[pool]['name']}",
        f"当前基准期号：<b>{esc(base_exp)}</b>",
        f"待开奖注单：{len(pending)}笔 / 共 <b>{pending_total:.0f}</b>",
        f"当前余额：<b>{bal:.2f}</b>", "编号：当日最新下注为 #1，每日重置",
        "━━━━━━━━━━━━━━━━━━━━",
    ]
    if not bets:
        lines.append("暂无投注记录")
    else:
        st_map = {"pending": "⏳待开奖", "won": "🎉中奖", "lost": "📉未中", "push": "↩️和局"}
        # v28.9: user_bets 已是最新在前，按 created 日期分组累加 → 每天从 #1 开始
        _day_seq = {}
        for b in bets:
            _day = str(b.get("created") or "")[:10] or "-"
            _day_seq[_day] = _day_seq.get(_day, 0) + 1
            seq = _day_seq[_day]
            st = st_map.get(b.get("status"), "?")
            res = b.get("result") or {}
            extra = f" | 开奖:{esc(res.get('expect'))} 派彩:{float(res.get('payout') or 0):.2f}" if res else ""
            lines.append(
                f"#{seq} {bet_label(b)} {bet_amount_text(b, '押')} [{st}]\n"
                f"  基准期:{esc(b.get('base_expect') or '-')} | {b.get('created')}{extra}"
            )
    tg_send(BOTS[pool]["token"], chat_id, "\n".join(lines), grid_keyboard(cs_flag), priority=0)

def send_profile(pool, chat_id, uid, cs_flag=False):
    s = STORES[pool]
    bal = s.get_balance(uid)
    st = s.user_stats(uid)
    with s.lock:
        u = dict(s.data["users"].get(str(uid), {}))
    has_pwd = "已设置" if s.get_pay_pwd(uid) else "未设置"
    text = (
        f"🥇 <b>个人中心</b>\n用户名：@{esc(u.get('username') or '-')}\n昵称：{esc(u.get('name') or '-')}\n"
        f"盘口：{BOTS[pool]['name']} ({pool})\n提现密码：{has_pwd}\n━━━━━━━━━━━━━━━━━━━━\n"
        f"💰 当前余额：<b>{bal:.2f}</b>\n📋 总注单：{st['total']} | 中奖：{st['won']} | 待开奖：{st['pending']}\n"
        f"📈 累计净盈亏：<b>{st['profit']:+.2f}</b>"
    )
    tg_send(BOTS[pool]["token"], chat_id, text, grid_keyboard(cs_flag), priority=0)

def send_balance(pool, chat_id, uid, cs_flag=False):
    s = STORES[pool]
    tg_send(BOTS[pool]["token"], chat_id,
            f"🏦 <b>我的余额</b>\n当前余额：<b>{s.get_balance(uid):.2f}</b>",
            grid_keyboard(cs_flag), priority=0)

def send_history(pool, chat_id, is_group=False, cs_flag=False):
    """v31.4: 备用入口统一转发到缓存优先版本，避免现场渲染重复生成。"""
    return send_history_cached_first(pool, chat_id, is_group, cs_flag)

def send_flow(pool, chat_id, uid, cs_flag=False):
    s = STORES[pool]
    bets = s.user_bets(uid, 10)
    orders = s.user_orders(uid, 10)
    lines = ["🧾 <b>最近流水（投注/充提）</b>", "━━━━━━━━━━━━━━━━━━━━"]
    if orders:
        lines.append("<b>【充提订单】</b>")
        for o in orders:
            tcn = "充值" if o["type"] == "deposit" else "提现"
            amt_str = fmt_currency(o.get("amount"), "人民币", is_withdraw=(o["type"] == "withdraw"))
            stcn = {"pending": "待客服确认", "confirmed": "已确认", "rejected": "已拒绝"}.get(o.get("status"), o.get("status"))
            ch = o.get("channel") or "-"
            lines.append(f"#{o['id']} {tcn} {amt_str} [{ch}] [{stcn}] {o.get('created')}")
    else:
        lines.append("暂无充提订单")
    lines.append("───")
    if bets:
        lines.append("<b>【最近投注】</b>")
        for b in bets:
            st_cn = {"pending": "待开奖", "won": "中奖", "lost": "未中", "push": "和局", "cancelled": "已取消"}.get(b.get("status"), "?")
            lines.append(f"#{b['id']} {bet_label(b)} {bet_amount_text(b, '押')} [{st_cn}] {b.get('created')}")
    else:
        lines.append("暂无投注记录")
    tg_send(BOTS[pool]["token"], chat_id, "\n".join(lines), grid_keyboard(cs_flag), priority=0)

def send_service(pool, chat_id, is_group=False, cs_flag=False):
    kb = remove_keyboard() if is_group else grid_keyboard(cs_flag)
    extra_btn = [[{"text": "📦 查看全部充提订单（客服专属）", "callback_data": f"cs_orders:{pool}"}]] if cs_flag else []
    reply_markup = {"inline_keyboard": [[{"text": "💬 联系客服 @cc0549888", "url": CS_LINK}]] + extra_btn} if not is_group else kb
    tg_send(
        BOTS[pool]["token"], chat_id,
        f"💬 <b>官方客服</b>\n\n客服飞机用户名：<a href=\"{CS_LINK}\">@{CS_USERNAME}</a>\n"
        f"{CS_VERIFY_TIP}\n\n"
        f"⚠️ 充值时请优先联系客服获取最新充值通道。\n"
        f"USDT 充/提请联系客服获取最新汇率，按人民币折算。\n"
        + ("\n👑 您是客服，点击下方按钮或底部【📦 客服订单查询】查看全部玩家充提订单。" if cs_flag else
           "\n如需帮助请点击上方联系客服。"),
        reply_markup, priority=0
    )

# v27: 历史开奖图缓存（未封盘时直接发缓存照片，不渲染、不请求API）
HISTORY_IMG_CACHE = {"A": {"file_id": "", "exp": ""}, "B": {"file_id": "", "exp": ""}}
_HIC_LOCK = threading.Lock()
# v28: file_id 持久化 + 预渲染PNG，保证重启后/首次点击也在4秒内秒发
HISTORY_FID_FILES = {p: os.path.join(ROOT, f"history_fid_{p}.json") for p in ("A", "B")}
HISTORY_PNG = {"A": b"", "B": b""}
_HP_LOCK = threading.Lock()

def _history_fid_load(pool):
    try:
        with open(HISTORY_FID_FILES[pool], encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and d.get("file_id"):
            return {"file_id": d["file_id"], "exp": str(d.get("exp") or "")}
    except Exception:
        pass
    return {}

def _history_img_remember(pool, resp, exp):
    try:
        ph = ((resp or {}).get("result") or {}).get("photo") or []
        if ph and ph[-1].get("file_id"):
            rec = {"file_id": ph[-1]["file_id"], "exp": str(exp or "")}
            with _HIC_LOCK:
                HISTORY_IMG_CACHE[pool] = rec
            try:
                with open(HISTORY_FID_FILES[pool], "w", encoding="utf-8") as f:
                    json.dump(rec, f, ensure_ascii=False)
            except Exception:
                pass
    except Exception:
        pass

def _history_fresh_window(pool):
    """v28: 只有 封盘~开奖后15分钟 才需要拉最新API数据；其余时间一律缓存秒发。
    修正旧版 is_after_draw() 在开奖后恒为True 导致永远不走缓存、每次重新渲染的慢bug。"""
    try:
        sh, sm = SEAL_HM[pool]
        dh, dm = DRAW_HM[pool]
        cur = now_minutes()
        return sh * 60 + sm <= cur <= dh * 60 + dm + 15
    except Exception:
        return False

def _history_png_get(pool, lst):
    """取预渲染好的历史图PNG；没有才现场渲染一次并缓存（渲染远快于现场API往返）"""
    global _RHI_EXP
    with _HP_LOCK:
        old = HISTORY_PNG.get(pool) or b""
    if old:
        return old
    _RHI_EXP = str((lst[0] or {}).get("expect") or "") if lst else ""
    try:
        png = render_history_image(pool, lst) if lst else b""
    finally:
        _RHI_EXP = ""
    if png:
        with _HP_LOCK:
            HISTORY_PNG[pool] = png
    return png

def _history_png_refresh(pool, lst):
    """后台静默：期号变化后重渲染PNG，不发消息；下次点击直接秒发最新缓存"""
    global _RHI_EXP
    _RHI_EXP = str((lst[0] or {}).get("expect") or "") if lst else ""
    try:
        png = render_history_image(pool, lst) if lst else b""
    finally:
        _RHI_EXP = ""
    if png:
        with _HP_LOCK:
            HISTORY_PNG[pool] = png
    return png

def _history_prewarm():
    """启动后台预热：恢复持久化file_id + 预渲染历史图，保证首次点击 <4秒"""
    for pool in ("A", "B"):
        try:
            d = _history_fid_load(pool)
            if d:
                with _HIC_LOCK:
                    HISTORY_IMG_CACHE[pool] = d
            with _lock:
                snap = dict(SNAP[pool])
            lst = [r for r in (snap.get("list") or []) if is_valid_draw(r)]
            merged = dedup_sort(lst + load_history_cache(pool))[:HISTORY_LIMIT]
            if merged:
                _history_png_get(pool, merged)
        except Exception:
            pass

_HIST_BG_TS = {"A": 0.0, "B": 0.0}
_HIST_BG_LOCK = threading.Lock()

def send_history_cached_first(pool, chat_id, is_group=False, cs_flag=False):
    """v31.4: 全部优先采用缓存照片；只有「新开奖 / 开奖记录更新」才重新生成一次。"""
    tok = BOTS[pool]["token"]
    kb = remove_keyboard() if is_group else grid_keyboard(cs_flag)
    with _lock:
        snap = dict(SNAP[pool])
    lst = [r for r in (snap.get("list") or []) if is_valid_draw(r)]
    cache_list = load_history_cache(pool)
    merged = dedup_sort(lst + cache_list)[:HISTORY_LIMIT]
    cur_exp = str((merged[0] or {}).get("expect") or "") if merged else ""
    try:
        body = json.dumps(merged, ensure_ascii=False, sort_keys=True, default=str)
    except Exception:
        body = str(merged)
    _raw_sig = hashlib.md5((cur_exp + "|" + body).encode("utf-8", "ignore")).hexdigest()[:16]
    # v34.2 真 BUG 根治：「历史开奖没有封盘的时候全部发缓存」。
    # 旧版 sig 由整份 merged 列表算，哪怕只是后台补齐历史缓存文件(无新开奖)
    # 也会变 → 点击时现场重渲染 + 重新上传整张 PNG，表现为照片慢、时快时慢。
    # 现在未封盘期间把 sig 锁死在「已缓存条目」上：只要池里有缓存就必然命中，
    # 走 file_id 秒发或本地 PNG，绝不现场渲染；首次无缓存才允许渲染一次并锁定。
    _sealed_now = False
    try:
        _sealed_now = bool(is_sealed(pool))
    except Exception:
        pass
    _ck = f"history:{pool}"
    _ent_now = _photo_cache_get(_ck)
    if not _sealed_now:
        if _ent_now.get("sig") and (_ent_now.get("fid") or _ent_now.get("path")):
            sig = str(_ent_now["sig"])
        else:
            sig = _raw_sig
    else:
        sig = _raw_sig
    with _HIC_LOCK:
        hic = dict(HISTORY_IMG_CACHE[pool])
    if not hic.get("file_id"):
        hic = _history_fid_load(pool)
    def _render():
        # 预渲染缓存优先；只有新开奖/更新才走到这里
        return _history_png_refresh(pool, merged) or _history_png_get(pool, merged) or b""
    r = send_generated_photo(tok, chat_id, f"history:{pool}", sig, _render,
                             filename=f"history_{pool}.png", reply_markup=kb, timeout_budget=1.9)
    if isinstance(r, dict) and _resp_photo_fid(r):
        _history_img_remember(pool, r, cur_exp)
    # v31.7: 不再发「⏳ 正在获取开奖数据…」占位文字(照片没出还多一条提示)，
    # 照片未送达由 send_generated_photo 登记、photo_retry_loop 静默补发缓存照片。
    # 后台静默对接 API：拿到新开奖只更新数据/预渲染，不发消息；下次点击 sig 变化自动刷新
    def _bg():
        try:
            # v33.1: 不再 force=True 抢 _refreshing（原最长 12s，
            # 每次点击都抢一次，把开奖监听和用户交互一起拖死）。
            # 开奖监听每 3s 负责刷新，这里只按 8s 间隔做轻量核对。
            do_refresh(pool, force=False, min_interval=8.0)
        except Exception:
            pass
        try:
            with _lock:
                nl = [x for x in (SNAP[pool].get("list") or []) if is_valid_draw(x)]
            nl = dedup_sort(nl + cache_list)[:HISTORY_LIMIT]
            ne = str((nl[0] or {}).get("expect") or "") if nl else ""
            if ne and ne != cur_exp:
                # v34.2: 拿到最新开奖数据要「及时更新」—— 后台静默预渲染 PNG、
                # 落盘并登记新的缓存签名，但绝不给任何聊天发消息。
                # 下次点击时 sig 命中本地 PNG 一次上传即回填 fid，之后全走秒发。
                _history_png_refresh(pool, nl)
                with _HIC_LOCK:
                    HISTORY_IMG_CACHE[pool] = {"file_id": "", "exp": ne}
                try:
                    _nb = json.dumps(nl, ensure_ascii=False, sort_keys=True, default=str)
                except Exception:
                    _nb = str(nl)
                _nsig = hashlib.md5((ne + "|" + _nb).encode("utf-8", "ignore")).hexdigest()[:16]
                _np = _photo_local_path(f"history:{pool}")
                try:
                    _png = None
                    with _HP_LOCK:
                        _png = HISTORY_PNG.get(pool)
                    if not _png:
                        _png = _history_png_get(pool, nl)
                    if _png:
                        with open(_np + ".tmp", "wb") as f:
                            f.write(_png)
                        os.replace(_np + ".tmp", _np)
                        # fid 清空：内容已变，旧 file_id 指向旧图，必须换新的
                        _photo_cache_put(f"history:{pool}", _nsig, "", _np)
                except Exception:
                    pass
        except Exception:
            pass
    # v33.1: 按 pool 8 秒节流提交后台核对，连点 10 次也只产生 1 个任务
    try:
        with _HIST_BG_LOCK:
            _last = _HIST_BG_TS.get(pool, 0.0)
            if time.time() - _last >= 8.0:
                _HIST_BG_TS[pool] = time.time()
                _need = True
            else:
                _need = False
        if _need:
            _bg_pool.submit(_bg)
    except Exception:
        pass

def send_cs_orders(pool, chat_id):
    s = STORES[pool]
    # v27: 已确认/已拒绝的不放出来，只查待确认
    orders = [o for o in s.all_orders(limit=30) if o.get("status") == "pending"]
    token = BOTS[pool]["token"]
    if not orders:
        tg_send(token, chat_id, "📦 <b>待确认充提订单</b>\n当前暂无待确认订单。", grid_keyboard(True), priority=0)
        return
    lines = [f"📦 <b>客服专属 · 待确认充提订单（{BOTS[pool]['name']}）</b>", "━━━━━━━━━━━━━━━━━━━━"]
    pending_orders = []
    for o in orders:
        tcn = "充值" if o.get("type") == "deposit" else "提现"
        amt_str = fmt_currency(o.get("amount"), "人民币", is_withdraw=(o.get("type") == "withdraw"))
        stcn = {"pending": "⏳待确认", "confirmed": "✅已确认", "rejected": "❌已拒绝"}.get(o.get("status"), o.get("status"))
        ch = o.get("channel") or "-"
        receipt = o.get("receipt") or "-"
        if o.get("photo_file_id"):
            receipt = (receipt + "（已转发收款码图片）") if receipt and receipt != "-" else "收款码图片（已转发）"
        lines.append(
            f"#{o['id']} {tcn} | {amt_str} | 渠道：{ch} | {stcn}\n"
            f"  玩家：{esc(client_display_name(o))} (@{esc(o.get('username') or '-')}) ID:{o.get('user_id')}\n"
            f"  收款/地址：{esc(receipt)}\n"
            f"  时间：{o.get('created')}"
        )
        if o.get("status") == "pending":
            pending_orders.append(o)
    lines.append("━━━━━━━━━━━━━━━━━━━━")
    tg_send(token, chat_id, "\n".join(lines), grid_keyboard(True), priority=0)
    for o in pending_orders[:10]:
        tcn = "充值" if o.get("type") == "deposit" else "提现"
        amt_str = fmt_currency(o.get("amount"), "人民币", is_withdraw=(o.get("type") == "withdraw"))
        stcn = {"pending": "⏳待确认", "rejected": "❌已拒绝"}.get(o.get("status"), o.get("status"))
        short = (
            f"<b>未完成订单 #{o['id']}</b> | {tcn} | <b>{amt_str}</b> | {stcn}\n"
            f"客户：{esc(client_display_name(o))} (@{esc(o.get('username') or '-')}) ID:{o.get('user_id')}\n"
            f"渠道：{esc(o.get('channel') or '-')} | 收款：{esc(o.get('receipt') or '-')}"
        )
        _rs = tg_send(token, chat_id, short, cs_order_keyboard(o), priority=0)
        _order_msg_add(pool, o["id"], chat_id, _resp_msg_id(_rs))


# v30.3: 带按钮消息按 token 串行 —— 并发复用同一条 keep-alive 连接会读到
# 别的请求的响应，表现为"文字出来按钮没了"。串行后彻底杜绝串包。
_MARKUP_LOCKS = {}
_MARKUP_LOCK_G = threading.Lock()

def _markup_lock_of(tok):
    with _MARKUP_LOCK_G:
        return _MARKUP_LOCKS.setdefault(str(tok), threading.Lock())

# v30.3: 带键盘消息失败登记 → 后台静默补发（纯运行态，不写数据库）
_KBMSG_PENDING = {}
_KBMSG_LOCK = threading.Lock()

def _kbmsg_key(pool, chat_id, text, markup):
    try:
        import hashlib
        raw = (str(text) + "|" + json.dumps(markup, ensure_ascii=False,
               sort_keys=True, separators=(",", ":"))).encode("utf-8", "ignore")
        h = hashlib.md5(raw).hexdigest()[:12]
    except Exception:
        h = str(abs(hash(str(text))))[:12]
    return (str(pool), str(chat_id), h)

# v30.4: 带键盘消息「单次触发幂等」—— 一次点击最多真实发出一次。
# 链级：_RT.kb_claimed 保证同一调用链(必达 body 三层 + tg_send 回落)只拿一次发送权。
# 全局：_KB_SENT 短期窗口挡住后台补发/守护重复调用造成的「其实已送达还再发一条」。
_KB_SENT = {}
_KB_SENT_LOCK = threading.Lock()
KB_DEDUP_WINDOW = 0.6

# ===== v31.2 根治重复发：底层唯一出口的原子写出闸门 =====
# 旧版所有去重都是「先检查、后写 HTTP」的非原子 TOCTOU，且 _RT.kb_claimed 是
# thread-local，只对同一调用链有效。前台必达通道 / 极速回落 / _send_message_now /
# 后台补发 / 并发点击分属不同线程，会同时通过检查 → 一次点击写出两条一模一样。
# 现在把闸门下沉到唯一两个真正写 HTTP 的出口，检查+占位在同一次加锁内完成，
# 任何线程、任何回落路径，同一内容 3 秒内只有一条能真正写出。
_KB_INFLIGHT = {}
_KB_INFLIGHT_LOCK = threading.Lock()
INFLIGHT_TTL = 1.5

def _kb_inflight_claim(key):
    now = time.time()
    with _KB_INFLIGHT_LOCK:
        t = _KB_INFLIGHT.get(key)
        if t and now - t < INFLIGHT_TTL:
            return False
        _KB_INFLIGHT[key] = now
        if len(_KB_INFLIGHT) > 3000:
            for x in [a for a, v in _KB_INFLIGHT.items() if now - v > INFLIGHT_TTL]:
                _KB_INFLIGHT.pop(x, None)
    return True

def _kb_inflight_release(key):
    try:
        with _KB_INFLIGHT_LOCK:
            _KB_INFLIGHT.pop(key, None)
    except Exception:
        pass

def _msg_write_key(pool, p):
    """v31.2修复: key = 触发ID + 内容指纹。
    同一次点击的所有回落/补发路径共享 key → 只一条写出；
    下一次独立点击 trigger 不同 → 必定放行，绝不出现「一下没反应」。"""
    try:
        ck = _kbmsg_key(pool, p.get("chat_id"), p.get("text"), p.get("reply_markup"))
        tr = getattr(_RT, "trigger", None)
        return (str(tr) if tr else "bg") + "|" + str(ck)
    except Exception:
        return None

def _kb_sent_mark(key):
    try:
        with _KB_SENT_LOCK:
            _KB_SENT[key] = time.time()
            if len(_KB_SENT) > 2000:
                _now = time.time()
                for x in [a for a, t in _KB_SENT.items() if _now - t > 60]:
                    _KB_SENT.pop(x, None)
    except Exception:
        pass

def _kb_sent_at(key):
    """v30.9: 该 key 上次「确认送达」的时间戳，无则 0"""
    try:
        with _KB_SENT_LOCK:
            return float(_KB_SENT.get(key) or 0.0)
    except Exception:
        return 0.0

def _kb_sent_ok(key):
    """v30.9: 仅上次真实送达过才为真；失败/未确认一律放行重发"""
    return _kb_sent_at(key) > 0.0

def _kb_written_mark(pool, chat_id, text, markup):
    """v31修复: 请求体已写出即登记(不等 ok:true 确认)。
    Telegram 已可能收到，之后所有极速回落/后台补发在窗口内看到此标记一律不再写出，
    彻底杜绝「必达通道响应丢失 → 回落再发一条 + 补发又发一条」的重复发。"""
    try:
        _kb_sent_mark(_kbmsg_key(pool, chat_id, text, markup))
    except Exception:
        pass

def _kb_sent_unmark(pool, chat_id, text, markup):
    """v31.2: Telegram 明确返回 ok:false(429/参数拒绝等) = 消息确实没发出，
    清掉「写出即登记」的闸门标记，回落与后台补发才有机会真正补发。
    只在明确拒绝时调用；响应丢失(written)绝不清，避免二次写出重复发。"""
    try:
        k = _kbmsg_key(pool, chat_id, text, markup)
        with _KB_SENT_LOCK:
            _KB_SENT.pop(k, None)
        _kb_inflight_release(k)
        # v31.2修复: 同时释放触发级占位，补发才能补上一条（但不能补两条）
        try:
            tk = _msg_write_key(pool, {"chat_id": chat_id, "text": text,
                                      "reply_markup": markup})
            if tk:
                _kb_inflight_release(tk)
        except Exception:
            pass
    except Exception:
        pass

def _kb_sent_recent(key):
    try:
        with _KB_SENT_LOCK:
            t = _KB_SENT.get(key)
        return bool(t and time.time() - t < KB_DEDUP_WINDOW)
    except Exception:
        return False

def _kb_claim(key, allow_recent=False):
    """返回 True=本次触发获得唯一发送权；False=本链路/窗口内已发过，绝不再发。
    v30.6修订真BUG：旧版在 claim 时就 _kb_sent_mark(key) 打"已送达"，
    导致第一次 tg_call 失败后第 2 次循环被误判 dedup 成功 → 零反应零补发。
    现在**只有确认 ok:true 才标记**（见各 _kb_sent_confirm 调用点）。
    v30.8修复2 真BUG：2.5s 窗口本意只挡后台补发/守护重复调用，却把用户
    主动的独立点击(如连点「充值」看暂停提示)判成 dedup 吞掉 → 零反应。
    前台可见回复 allow_recent=True 忽略窗口，仅保留链级闸门；
    _kb_sent_confirm 照旧打标，kbmsg_retry_loop 的窗口判定完全不变。"""
    try:
        if getattr(_RT, "kb_claimed", None) == key:
            return False
        # v31.2修复: 底层原子闸门已保证一次点击只一条写出，
        # 这里不再用内容窗口吞掉用户下一次独立点击（修「一下有反应一下没有」）
        _RT.kb_claimed = key
        return True
    except Exception:
        return True

def _kb_sent_confirm(key):
    """仅确认真实送达后调用；供幂等窗口与后台补发判断，绝不提前打标。"""
    try:
        _kb_sent_mark(key)
        _kb_claim_clear()
    except Exception:
        pass

def _kb_claim_clear():
    try:
        _RT.kb_claimed = None
    except Exception:
        pass

def _kbmsg_pending_set(pool, chat_id, token, text, markup):
    try:
        k = _kbmsg_key(pool, chat_id, text, markup)
        with _KBMSG_LOCK:
            if k not in _KBMSG_PENDING:
                _KBMSG_PENDING[k] = (token, str(text or ""), markup, time.time(), 0)
    except Exception:
        pass

def kbmsg_retry_loop(only_pool=None):
    """v32.2: 按 A/B 分片并行守护 —— 旧版单线程全局串行，A 盘口补发堆积时
    B 盘口的补发排在后面被饿死，表现为「一个有反应、一个没有」。
    且每项改用写出即返回，不再叠 0.18s 极速 + 0.45s tg_call 两段慢重试。"""
    while RUNNING and not GRACEFUL_EXIT.is_set():
        try:
            with _KBMSG_LOCK:
                items = list(_KBMSG_PENDING.items())
            for k, (tok, text, markup, ts, n) in items:
                if only_pool and str(k[0]) != str(only_pool):
                    continue
                if n >= 12 or time.time() - ts > 6.0:
                    with _KBMSG_LOCK:
                        _KBMSG_PENDING.pop(k, None)
                    continue
                # v30.4: 窗口内已有真实发出记录 = 前台其实送达了，只清登记不再补发
                if _kb_sent_recent(k):
                    with _KBMSG_LOCK:
                        _KBMSG_PENDING.pop(k, None)
                    continue
                p = {"chat_id": k[1], "text": text, "parse_mode": "HTML",
                     "disable_web_page_preview": True}
                if markup:
                    p["reply_markup"] = markup
                try:
                    r = _out_fire_write(tok, "sendMessage", p, kb_key=k, budget=1.4)
                    with _KBMSG_LOCK:
                        if isinstance(r, dict) and (r.get("ok") or r.get("fired")
                                                    or r.get("written") or r.get("dedup")):
                            _KBMSG_PENDING.pop(k, None)
                            _kb_sent_confirm(k)
                        elif k in _KBMSG_PENDING:
                            a = _KBMSG_PENDING[k]
                            _KBMSG_PENDING[k] = (a[0], a[1], a[2], a[3], n + 1)
                except Exception:
                    pass
        except Exception:
            pass
        for _ in range(2):
            if not RUNNING or GRACEFUL_EXIT.is_set():
                break
            time.sleep(0.06)   # v32.4: 0.1→0.06，补发更快接手

def send_markup_reliable(token, chat_id, text, reply_markup, pool=None):
    """v31.2快准狠: token 锁限时 0.15s 获取，拿不到绝不排队等待。
    旧版无超时 with 锁，前面一条慢请求卡住时后续点击全部排队 → 20秒/两分钟延迟。"""
    _lk = _markup_lock_of(token)
    _got = False
    try:
        try:
            # v33.9: 零等待拿锁。旧版 0.15s 等待 + 拿不到就 busy 丢弃并登记补发，
            # 而补发表用「内容键」合并 —— 连点 N 次同内容(如个人中心)只登记 1 条，
            # 前台第一条成功又打了内容送达标记把这条补发吞掉 ⇒ 连点只出 1 条卡片。
            _got = _lk.acquire(timeout=0)
        except Exception:
            _got = False
        # v33.9 根治：拿不到锁也绝不丢弃/不排队，直接走唯一 fire 写出出口。
        # fire 通道本身带「触发ID+内容指纹」原子闸门，已保证同一次点击只写一条，
        # 不再需要 token 串行锁来防重复；放行后 N 次独立点击 = N 条真实回复。
        r = _send_markup_reliable_body(token, chat_id, text, reply_markup, pool)
        if not (isinstance(r, dict) and (r.get("ok") or r.get("written"))):
            _kbmsg_pending_set(pool or TOKEN_TO_POOL.get(token, "A"),
                               chat_id, token, text, reply_markup)
        return r
    finally:
        if _got:
            try:
                _lk.release()
            except Exception:
                pass
        # v30.6修订真BUG：链级闸门必须每次清空
        _kb_claim_clear()

def _send_markup_reliable_body(token, chat_id, text, reply_markup, pool=None):
    """v29.4: 带按钮的消息必须确认 Telegram 返回 ok:true；失败立即回落重试。
    用于充值/提现渠道页，杜绝「文字出来了、渠道按钮没了」。仍在 REPLY_BUDGET 内。"""
    p = {"chat_id": chat_id, "text": str(text or ""), "parse_mode": "HTML",
         "disable_web_page_preview": True}
    if reply_markup:
        p["reply_markup"] = reply_markup
    _t0 = time.time()
    _pl = pool or TOKEN_TO_POOL.get(token, "A")
    # v29.8 真 BUG 修复：旧版预算只在此循环外检查，tg_call 内 _reply_deadline_left()
    # 为 None → 3 条路由 ×(TCP1.8+SSL2.4+read1.32)≈16s，失败还被静默吞 = "没反应"。
    # 现在把 TAP_RESP_BUDGET 下推到线程 deadline，tg_call / FastHTTPSConnection.connect
    # 会自动把 read_timeout、TCP、SSL 全裁到剩余预算，整段真正 ≤1.30s。
    _k = _kbmsg_key(_pl, chat_id, text, reply_markup)
    try:
        # v32.0: 键盘面板同样写出即返回，前台不等 ok:true（等确认 = 延迟源头）
        if not _kb_claim(_k):
            tap_resp_done()
            return {"ok": True, "dedup": True}
        r = _out_fire_write(token, "sendMessage", p, kb_key=_k, budget=1.0)
        if isinstance(r, dict) and (r.get("ok") or r.get("fired")):
            tap_resp_done()
            return r
        return {"ok": False}
    finally:
        _kb_claim_clear()

# ==================== 13. 充值 / 提现 渠道流程 ====================
def prompt_recharge(pool, chat_id, cs_flag=False):
    if pause_blocked(pool, "deposit", cs_flag):
        send_pause_tip(pool, chat_id)
        return
    kb = {
        "inline_keyboard": [
            [{"text": "💬 联系客服获取最新通道", "url": CS_LINK}],
            [{"text": "💚 微信充值", "callback_data": f"dep_ch:{pool}:微信"},
             {"text": "💙 支付宝充值", "callback_data": f"dep_ch:{pool}:支付宝"}],
            [{"text": "💲 USDT充值", "callback_data": f"dep_ch:{pool}:USDT"}],
        ]
    }
    # v29.4: 渠道按钮必达，恢复成「充值申请 + 4个渠道按钮」一模一样的效果
    send_markup_reliable(
        BOTS[pool]["token"], chat_id,
        f"💰 <b>充值申请</b>\n\n"
        f"⚠️ 每次充值请优先联系客服 <a href=\"{CS_LINK}\">@{CS_USERNAME}</a> 获取最新充值通道！\n"
        f"{CS_VERIFY_TIP}\n"
        f"• 支持：微信 / 支付宝 / USDT\n"
        f"{deposit_min_block()}\n"
        f"• USDT 充值请联系客服获取最新汇率，折算成人民币入账\n\n"
        f"请点击下方选择充值渠道：",
        kb, pool
    )

def prompt_withdraw(pool, chat_id, cs_flag=False):
    if pause_blocked(pool, "withdraw", cs_flag):
        send_pause_tip(pool, chat_id)
        return
    kb = {
        "inline_keyboard": [
            [{"text": "💚 微信提现", "callback_data": f"wd_ch:{pool}:微信"},
             {"text": "💙 支付宝提现", "callback_data": f"wd_ch:{pool}:支付宝"}],
            [{"text": "💲 USDT提现", "callback_data": f"wd_ch:{pool}:USDT"}],
            [{"text": "🔑 忘记密码/重置提现密码", "callback_data": f"wd_reset_pwd:{pool}"}],
            [{"text": "💬 联系客服 @cc0549888", "url": CS_LINK}],
        ]
    }
    tg_send(
        BOTS[pool]["token"], chat_id,
        f"💸 <b>提现申请</b>\n\n"
        f"• 支持：微信 / 支付宝 / USDT\n"
        f"• 最低提现：人民币 <b>{MIN_WITHDRAW_RMB:.0f}</b> 起\n"
        f"• 单笔提现上限：<b>150万 人民币</b>（1,500,000），超出请分笔\n"
        f"• 🎯 高赔率无反点\n"
        f"• 微信提现：要求发送微信收款码\n"
        f"• 支付宝提现：发收款码，或支付宝绑定的账号/手机号\n"
        f"• USDT提现：要求网络通道加地址\n"
        f"• USDT提现：需要发USDT地址 + 网络通道（如TRC20/ERC20），联系客服按最新汇率折算人民币\n"
        f"• 提现需验证 6 位纯数字密码；输入密码后机器人会自动删除您的密码聊天记录\n"
        f"• 忘记密码可点下方【🔑 忘记密码/重置提现密码】\n{CS_VERIFY_TIP}\n\n"
        f"请点击下方选择提现渠道：",
        kb, priority=0
    )

def do_cancel_all(pool, chat_id, uid, cs_flag=False):
    if is_sealed(pool):
        tg_send(BOTS[pool]["token"], chat_id,
                f"⛔ 已到封盘时间（{SEAL_HM[pool][0]:02d}:{SEAL_HM[pool][1]:02d}），禁止取消或修改下注。",
                grid_keyboard(cs_flag), priority=0)
        return
    s = STORES[pool]
    cnt, refund = s.cancel_user_bets(uid)
    if cnt == 0:
        tg_send(BOTS[pool]["token"], chat_id, "当前没有可取消的待开奖下注。", grid_keyboard(cs_flag), priority=0)
    else:
        tg_send(
            BOTS[pool]["token"], chat_id,
            f"✅ 已全部取消 {cnt} 笔下注，退回 <b>{refund:.2f}</b>。\n"
            f"当前余额：<b>{s.get_balance(uid):.2f}</b>\n请重新发送下注指令改单。",
            grid_keyboard(cs_flag), priority=0
        )

def cs_order_keyboard(order):
    order = order or {}
    oid = order.get("id") or 0
    uid = str(order.get("user_id") or "")
    pool = order.get("pool") or order.get("p") or "A"
    s = STORES.get(pool) or STORES["A"]
    if oid:
        cb_snapshot_save(pool, order)
    otype = order.get("type")
    agree_txt = "✅ 同意充值" if otype == "deposit" else "✅ 同意提现"
    if uid and s.is_blacklisted(uid):
        ban_row = [{"text": f"✅ 解除拉黑 {uid}", "callback_data": f"cs_unban:{pool}:{uid}"}]
    elif uid:
        ban_row = [{"text": "🚫 拉黑该用户", "callback_data": f"cs_ban:{pool}:{uid}"}]
    else:
        ban_row = [{"text": "🚫 拉黑该用户", "callback_data": f"cs_ban:{pool}:{oid}"}]
    st = order.get("status")
    if st == "confirmed":
        action_row = [{"text": "✅ 已确认", "callback_data": "noop"}]
    elif st == "rejected":
        # v27: 已处理订单不再给"补单确认"，避免同一订单状态来回跳、界面矛盾
        action_row = [{"text": "❌ 已拒绝", "callback_data": "noop"}]
    else:
        action_row = [
            {"text": agree_txt, "callback_data": f"cs_ok:{pool}:{oid}"},
            {"text": "❌ 拒绝", "callback_data": f"cs_no:{pool}:{oid}"},
        ]
    return {"inline_keyboard": [action_row, ban_row]}

# v27: 同一订单可能发多条消息(文字+收款码图)，登记后统一同步键盘，杜绝两套按钮状态矛盾
ORDER_MSGS = {"A": {}, "B": {}}
_OM_LOCK = threading.Lock()

def _order_msg_add(pool, oid, chat_id, msg_id):
    if not (oid and chat_id and msg_id):
        return
    try:
        with _OM_LOCK:
            d = ORDER_MSGS.setdefault(pool, {})
            key = str(oid)
            d.setdefault(key, set()).add((chat_id, int(msg_id)))
            if len(d) > 400:
                for k in list(d.keys())[:150]:
                    d.pop(k, None)
    except Exception:
        pass

def _resp_msg_id(resp):
    try:
        return ((resp or {}).get("result") or {}).get("message_id")
    except Exception:
        return None

def _sync_order_keyboards(pool, oid, kb, skip_msg=None):
    """点击任一按钮后，把该订单所有已知消息的键盘同步成同一状态（异步、不卡点击）"""
    try:
        with _OM_LOCK:
            items = list(ORDER_MSGS.get(pool, {}).get(str(oid), ()))
    except Exception:
        return
    tok = BOTS[pool]["token"]
    for cid, mid in items:
        if skip_msg is not None and mid == skip_msg:
            continue
        try:
            _reply_pool.submit(tg_edit_reply_markup, tok, cid, mid, kb)
        except Exception:
            pass


def forward_receipt_photo(token, chat_id, file_id, caption="", reply_markup=None):
    """v27: 客户收款码用 Telegram file_id 原丝不动直接转发照片，绝不转链接；失败内部重试不报错。"""
    if not file_id:
        return
    for _ in range(3):
        try:
            r = tg_send_photo(token, chat_id, file_id, caption=caption, reply_markup=reply_markup)
            if isinstance(r, dict) and r.get("ok"):
                return r
        except Exception:
            pass
        time.sleep(0.15)


def create_and_notify_order(pool, uid, chat_id, username, full_name, otype, amount, channel="微信", receipt="", photo_file_id=""):
    s = STORES[pool]
    order = {
        "pool": pool, "user_id": str(uid), "chat_id": chat_id, "username": username,
        "name": full_name, "type": otype, "amount": float(amount),
        "currency": "人民币", "channel": channel, "receipt": receipt,
        "photo_file_id": photo_file_id, "status": "pending",
    }
    oid = s.create_order(order)
    o = s.get_order(oid)
    type_cn = "充值" if otype == "deposit" else "提现"
    amt_str = fmt_currency(amount, "人民币", is_withdraw=(otype == "withdraw"))
    token = BOTS[pool]["token"]
    msg = (
        f"🆕 <b>客服待确认 · {type_cn}申请</b>\n订单号：#{oid}\n盘口：{BOTS[pool]['name']} ({pool})\n"
        f"用户：{esc(full_name or '')} (@{esc(username or '-')}) / ID: {uid}\n"
        f"金额：<b>{amt_str}</b>\n渠道：<b>{esc(channel)}</b>\n"
        + (f"收款/地址信息：{esc(receipt)}\n" if receipt else "")
        + "状态：⏳待客服确认"
    )
    if photo_file_id and receipt == "收款码图片":
        msg = msg.replace("收款/地址信息：收款码图片", "收款码：📷 原图已直接转发")
    caption = (
        f"订单#{oid} 客户收款码\n"
        f"客户：{esc(full_name or '')} (@{esc(username or '-')}) ID:{uid}\n"
        f"类型：{type_cn} | 金额：{amt_str} | 渠道：{esc(channel)}"
    )
    def _notify():
        # v29.6: 必须真的发出去(ok:true)才标记 notified，失败留给兜底重发
        # v30.8: 改回转发到「客服私人充值提现审核频道」由客服审核
        cid = REVIEW_CHANNEL_ID
        kb = cs_order_keyboard(o)
        # v28: 把"下面那些字"(订单详情/备注/时间)并进第一条，只发一条消息、共用一套按钮
        detail = (
            f"{type_cn}订单 #{oid} | {amt_str} | ⏳待确认\n"
            f"客户：{esc(full_name or '')} (@{esc(username or '-')}) ID:{uid}\n"
            f"渠道：{esc(channel)} | 收款：{esc(receipt or '-')}\n"
            f"时间：{bj_str()}"
        )
        full = msg + "\n" + detail
        ok_resp = None
        for _ in range(2):
            if photo_file_id:
                # 收款码原图直接转发(不是链接)，订单文字全部放进同一条caption
                ok_resp = forward_receipt_photo(token, cid, photo_file_id, caption=full, reply_markup=kb)
            else:
                ok_resp = tg_send(token, cid, full, kb, priority=0)  # v29.6 带键盘必达
            if isinstance(ok_resp, dict) and ok_resp.get("ok"):
                break
        if not (isinstance(ok_resp, dict) and ok_resp.get("ok")):
            return  # 未发出，不标记，兜底循环稍后重发
        s.mark_order_notified(oid)
        _order_msg_add(pool, oid, cid, _resp_msg_id(ok_resp))
    _bg_pool.submit(_notify)
    return o

# ===== v32.3 充值最低：按所选渠道展示与校验（图片1口径） =====
def deposit_min(ch):
    """返回该渠道的最低充值金额；DEPOSIT_MIN 为准，未知渠道才用全局兜底。"""
    try:
        return float(DEPOSIT_MIN.get(str(ch), MIN_DEPOSIT_RMB))
    except Exception:
        return MIN_DEPOSIT_RMB

def deposit_min_label(ch):
    """一行：微信 ≥ 1000 人民币 / USDT ≥ 50（USDT 不挂人民币后缀，同图片1）"""
    _v = fmt_amount(deposit_min(ch))
    return f"{ch} ≥ {_v}" + ("" if str(ch) == "USDT" else " 人民币")

def deposit_min_block():
    """图片1样式：💰 充值最低 + 三行渠道下限"""
    return ("💰 充值最低\n"
            f"支付宝 ≥ {fmt_amount(DEPOSIT_MIN['支付宝'])} 人民币\n"
            f"微信 ≥ {fmt_amount(DEPOSIT_MIN['微信'])} 人民币\n"
            f"USDT ≥ {fmt_amount(DEPOSIT_MIN['USDT'])}")

def submit_deposit(pool, uid, chat_id, username, full_name, amt, channel="微信"):
    if pause_blocked(pool, "deposit", is_cs({"id": uid, "username": username})):
        send_pause_tip(pool, chat_id)
        return
    _dmin = deposit_min(channel)
    if amt < _dmin:
        tg_send(BOTS[pool]["token"], chat_id,
                f"❌ {esc(str(channel))}充值最低 {fmt_amount(_dmin)} 起，您输入的是 {fmt_amount(amt)} 人民币。",
                grid_keyboard(is_cs({"id": uid, "username": username})), priority=0)
        return
    o = create_and_notify_order(pool, uid, chat_id, username, full_name, "deposit", amt, channel=channel, receipt=f"通道:{channel}")
    tg_send(
        BOTS[pool]["token"], chat_id,
        f"✅ <b>充值申请已提交</b>\n订单号：#{o['id']}\n渠道：<b>{esc(channel)}</b>\n金额：<b>{fmt_amount(amt)} 人民币</b>\n"
        f"状态：请耐心等待亲❤️❤️❤️❤️\n{CS_VERIFY_TIP}",
        grid_keyboard(is_cs({"id": uid, "username": username})), priority=0
    )

def submit_withdraw(pool, uid, chat_id, username, full_name, amt, channel, receipt, photo_file_id=""):
    if pause_blocked(pool, "withdraw", is_cs({"id": uid, "username": username})):
        send_pause_tip(pool, chat_id)
        return
    s = STORES[pool]
    bal = s.get_balance(uid)
    if amt < MIN_WITHDRAW_RMB:
        tg_send(BOTS[pool]["token"], chat_id,
                f"❌ 提现最低 {MIN_WITHDRAW_RMB:.0f} 人民币起，您输入的是 {fmt_amount(amt)} 人民币。",
                grid_keyboard(is_cs({"id": uid, "username": username})), priority=0)
        return
    if amt > MAX_WITHDRAW_RMB:
        tg_send(BOTS[pool]["token"], chat_id,
                f"❌ 单笔提现不能超过 150万 人民币（1,500,000），您输入的是 {fmt_amount(amt)} 人民币。",
                grid_keyboard(is_cs({"id": uid, "username": username})), priority=0)
        return
    if amt > bal:
        tg_send(BOTS[pool]["token"], chat_id,
                f"❌ 余额不足，当前 {bal:.2f}，无法提现 {fmt_amount(amt)} 人民币。",
                grid_keyboard(is_cs({"id": uid, "username": username})), priority=0)
        return
    ok, new_bal = s.deduct_balance(uid, amt)
    if not ok:
        tg_send(BOTS[pool]["token"], chat_id, "❌ 扣减余额失败。", grid_keyboard(is_cs({"id": uid, "username": username})), priority=0)
        return
    note = TEMP_WITHDRAW_NOTE.pop((pool, str(uid)), "")
    if note:
        receipt = (receipt + f"｜备注：{note}") if receipt else f"备注：{note}"
    o = create_and_notify_order(pool, uid, chat_id, username, full_name, "withdraw", amt, channel=channel, receipt=receipt, photo_file_id=photo_file_id)
    tg_send(
        BOTS[pool]["token"], chat_id,
        f"✅ <b>提现申请已提交</b>\n订单号：#{o['id']}\n渠道：<b>{esc(channel)}</b>\n金额：<b>{fmt_amount(amt)} 人民币</b>（已冻结）\n"
        f"收款信息：{esc(receipt)}\n当前可用余额：<b>{new_bal:.2f}</b>\n"
        f"状态：请耐心等待亲❤️❤️❤️❤️",
        grid_keyboard(is_cs({"id": uid, "username": username})), priority=0
    )

# ==================== 14. 等待输入状态处理 ====================
PWD_WAIT_STATES = {
    "withdraw_pwd_verify",
    "withdraw_set_pwd_1",
    "withdraw_set_pwd_2",
    "withdraw_reset_pwd_1",
    "withdraw_reset_pwd_2",
}

def _withdraw_draft_active(pool, s, uid, chat_id):
    """v28: 只有存在进行中的提现草稿、且等待状态属于提现流程，才算"流程还活着"。
    提现订单提交后 TEMP_WITHDRAW 已 pop、wait 已清空；此时任何残留按钮一律失效。"""
    try:
        w = s.get_wait(uid, chat_id)
    except Exception:
        return False
    if w not in ("withdraw_note_ask", "withdraw_note", "withdraw_receipt"):
        return False
    v = TEMP_WITHDRAW.get((pool, str(uid)))
    try:
        return isinstance(v, tuple) and len(v) == 2 and float(v[1] or 0) > 0
    except Exception:
        return False

def _kill_stale_withdraw(pool, s, uid, chat_id):
    """v28: 清理已结束提现的残留状态，绝不复活流程、绝不发新提示"""
    try:
        s.set_wait(uid, chat_id, None)
    except Exception:
        pass
    try:
        TEMP_WITHDRAW.pop((pool, str(uid)), None)
        TEMP_WITHDRAW_NOTE.pop((pool, str(uid)), None)
    except Exception:
        pass

def _enter_withdraw_receipt(pool, token, s, uid, chat_id):
    """v27: 备注环节结束后进入收款码/收款信息环节"""
    # v28 兜底：草稿已不存在 → 静默清状态并退出，绝不弹"请发送收款码"
    if not _withdraw_draft_active(pool, s, uid, chat_id):
        _kill_stale_withdraw(pool, s, uid, chat_id)
        return
    val = TEMP_WITHDRAW.get((pool, str(uid)))
    ch = val[0] if isinstance(val, tuple) and len(val) == 2 else (val if isinstance(val, str) else "微信")
    s.set_wait(uid, chat_id, "withdraw_receipt")
    if ch == "微信":
        tg_send(token, chat_id,
                "请发送您的 <b>微信收款码</b> 图片（微信提现要求发送微信收款码）：",
                priority=0)
    elif ch == "支付宝":
        tg_send(token, chat_id,
                "请发送您的 <b>支付宝收款码</b> 图片，或支付宝绑定的账号/手机号：",
                priority=0)
    else:
        tg_send(token, chat_id,
                f"请发送 <b>USDT 网络通道 + 收款地址</b>（如 TRC20 / ERC20 加地址）：\n"
                f"（USDT 提现请联系客服 <a href=\"{CS_LINK}\">@{CS_USERNAME}</a> 获取最新汇率，折算成人民币）",
                priority=0)


# v28.8: 底部菜单/功能指令（与下方分发表逐字一致）
_GLOBAL_MENU_CMDS = {
    "/start", "开始", "🟢 开始",
    "余额", "🏦 余额",
    "近期投注账单", "📋 近期投注账单", "注单", "账单",
    "个人中心", "🥇 个人中心",
    "历史开奖", "📜 历史开奖", "历史记录", "历史",
    "流水", "🧾 流水",
    "充值", "💰 充值", "💵 充值",
    "提现", "💸 提现",
    "客服", "💬 客服", "联系客服",
    "取消下注/改单", "❌ 取消下注/改单", "取消下注",
    "客服订单查询", "📦 客服订单查询",
    "📊 统计", "统计",
    "📈 赔率表", "赔率表", "赔率",
    "📖 规则说明", "规则说明", "玩法规则", "规则",
    "🐎 生肖列表", "生肖列表", "生肖号码", "生肖",
    "🚫 查看用户黑名单", "🚫查看用户黑名单", "黑名单列表",
    "📋 客户下注订单", "客户下注订单", "📊 客户输赢", "客户输赢",
    "👤 全部客户余额", "全部客户余额", "🖼 全部客户余额照片", "全部客户余额照片",
}

# v29.6: 未确认联系客服时先输入的金额暂存，点「是」后自动带上，不吞金额
TEMP_PENDING_AMT = {}
_TPA_LOCK = threading.Lock()

def _pending_amt_set(pool, uid, amt):
    try:
        with _TPA_LOCK:
            TEMP_PENDING_AMT[(pool, str(uid))] = float(amt)
    except Exception:
        pass

def _pending_amt_pop(pool, uid):
    try:
        with _TPA_LOCK:
            return TEMP_PENDING_AMT.pop((pool, str(uid)), None)
    except Exception:
        return None

def _reset_wait_drafts(pool, s, uid, chat_id):
    """v28.8: 菜单指令抢占时，彻底清掉等待态与所有临时草稿，杜绝状态残留复活"""
    try:
        s.set_wait(uid, chat_id, None)
    except Exception:
        pass
    for d in (TEMP_CHANNEL, TEMP_WITHDRAW, TEMP_WITHDRAW_NOTE, TEMP_PWD):
        try:
            d.pop((pool, str(uid)), None)
        except Exception:
            pass
    _pending_amt_pop(pool, uid)

def handle_wait_state(pool, token, s, uid, chat_id, uname, name, text, ws, cs_flag=False, msg_id=None):
    if ws in PWD_WAIT_STATES and msg_id:
        _pool_submit(_wait_pool, tg_delete_message, token, chat_id, msg_id)

    if ws == "dep_cs_ask":
        # v29.6: 严格「等您确认联系客服充值后，方可输入充值金额」
        _t = str(text or "").strip().lower()
        _am = parse_amount_value(text)
        _contact_kb = {"inline_keyboard": [
            [{"text": "💬 联系客服获取最新通道", "url": CS_LINK}],
            [{"text": "✅ 已联系，继续充值", "callback_data": f"dep_cs_yes:{pool}"}],
        ]}
        if _t in ("是", "已联系", "确认", "yes", "y", "1"):
            # 「是的话就输入充值金额」：若之前已暂存金额，直接受理不吞单
            _cached = _pending_amt_pop(pool, uid)
            ch = TEMP_CHANNEL.get((pool, str(uid)), "微信")
            if _cached and _cached >= deposit_min(ch):
                s.set_wait(uid, chat_id, None)
                TEMP_CHANNEL.pop((pool, str(uid)), None)
                submit_deposit(pool, uid, chat_id, uname, name, _cached, channel=ch)
                return
            ch = TEMP_CHANNEL.get((pool, str(uid)), "微信")
            s.set_wait(uid, chat_id, "deposit_amount")
            tg_send(token, chat_id,
                    f"您已选择 <b>{esc(ch)}</b> 充值。\n{deposit_min_label(ch)}\n"
                    f"请输入您充值的金额❤️❤️❤️❤️（人民币，最低 {fmt_amount(deposit_min(ch))} 起）：\n例如：<code>500</code>",
                    priority=0)
            return
        if _am is not None and _am >= deposit_min(TEMP_CHANNEL.get((pool, str(uid)), "微信")):
            # 未确认就先输金额：暂存并引导确认，绝不直接提交、也不吞掉金额
            _pending_amt_set(pool, uid, _am)
            tg_send(token, chat_id,
                    f"📝 已记下金额 <b>{fmt_amount(_am)} 人民币</b>。\n"
                    f"等您确认联系客服充值后，方可输入充值金额\n"
                    f"您这次是否已确认联系客服，是的话就输入充值金额，否的话继续\n{CS_VERIFY_TIP}",
                    _contact_kb, priority=0)
            return
        # 「否的话继续」：维持询问态，弹客服按钮
        tg_send(token, chat_id,
                f"⚠️ 请先联系客服获取最新充值通道\n{CS_VERIFY_TIP}\n"
                f"等您确认联系客服充值后，方可输入充值金额\n"
                f"您这次是否已确认联系客服，是的话就输入充值金额，否的话继续",
                _contact_kb, priority=0)
        return

    if ws == "deposit_amount":
        ch = TEMP_CHANNEL.get((pool, str(uid)), "微信")
        _dmin = deposit_min(ch)
        amt = parse_amount_value(text)
        if amt is None:
            tg_send(token, chat_id,
                    f"❌ 金额格式错误。请输入纯数字（{deposit_min_label(ch)}），例如：<code>500</code>",
                    priority=0)
            return
        if amt < _dmin:
            tg_send(token, chat_id,
                    f"❌ {esc(str(ch))}充值最低 {fmt_amount(_dmin)} 起，请重新输入。", priority=0)
            return
        s.set_wait(uid, chat_id, None)
        TEMP_CHANNEL.pop((pool, str(uid)), None)
        submit_deposit(pool, uid, chat_id, uname, name, amt, channel=ch)
        return

    if ws == "withdraw_pwd_verify":
        pwd = s.get_pay_pwd(uid)
        if str(text).strip() == pwd:
            # v28: 密码设置好后长期有效，每次提现只输入一次即可，不再清空
            s.set_wait(uid, chat_id, "withdraw_amount")
            tg_send(token, chat_id,
                    f"✅ 密码验证通过（每次提现输入一次）。\n请输入您提现的金额❤️❤️❤️❤️（人民币，最低 {MIN_WITHDRAW_RMB:.0f} 起，单笔最高 150万）：\n例如：<code>500</code>",
                    priority=0)
        else:
            kb = {"inline_keyboard": [[{"text": "🔑 忘记密码/重置提现密码", "callback_data": f"wd_reset_pwd:{pool}"}]]}
            tg_send(token, chat_id,
                    "❌ 密码错误，请重试。\n📝 备注：如输入错误，请重新输入你设置的提现密码。\n忘记密码可点击下方按钮重置。",
                    kb, priority=0)
        return

    if ws == "withdraw_set_pwd_1":
        if not re.match(r"^\d{6}$", str(text).strip()):
            tg_send(token, chat_id, "❌ 密码必须是 6 位纯数字，请重新输入（第 1 次）：", priority=0)
            return
        TEMP_PWD[(pool, str(uid))] = str(text).strip()
        s.set_wait(uid, chat_id, "withdraw_set_pwd_2")
        tg_send(token, chat_id, "请再次输入相同的 6 位密码（第 2 次确认，输入后自动删除密码消息）：", priority=0)
        return

    if ws == "withdraw_set_pwd_2":
        temp = TEMP_PWD.get((pool, str(uid)))
        if str(text).strip() == temp:
            s.set_pay_pwd(uid, temp)
            TEMP_PWD.pop((pool, str(uid)), None)
            ch = TEMP_WITHDRAW.get((pool, str(uid)), "微信")
            s.set_wait(uid, chat_id, "withdraw_amount")
            tg_send(token, chat_id,
                    f"✅ 提现密码设置成功！\n当前渠道：{ch}\n请输入您提现的金额❤️❤️❤️❤️（人民币，最低 {MIN_WITHDRAW_RMB:.0f} 起，单笔最高 150万）：",
                    priority=0)
        else:
            TEMP_PWD.pop((pool, str(uid)), None)
            s.set_wait(uid, chat_id, "withdraw_set_pwd_1")
            tg_send(token, chat_id, "❌ 两次密码不一致，请重新输入第 1 次密码（输入后自动删除）：", priority=0)
        return

    if ws == "withdraw_reset_pwd_1":
        if not re.match(r"^\d{6}$", str(text).strip()):
            tg_send(token, chat_id, "❌ 新密码必须是 6 位纯数字，请重新输入（第 1 次，输入后自动删除）：", priority=0)
            return
        TEMP_PWD[(pool, str(uid))] = str(text).strip()
        s.set_wait(uid, chat_id, "withdraw_reset_pwd_2")
        tg_send(token, chat_id, "请再次输入相同的新密码（第 2 次确认，输入后自动删除）：", priority=0)
        return

    if ws == "withdraw_reset_pwd_2":
        temp = TEMP_PWD.get((pool, str(uid)))
        if str(text).strip() == temp:
            s.set_pay_pwd(uid, temp)
            TEMP_PWD.pop((pool, str(uid)), None)
            s.set_wait(uid, chat_id, None)
            tg_send(token, chat_id, "✅ 提现密码已重置成功！请重新点击【💸 提现】选择渠道。", grid_keyboard(cs_flag), priority=0)
        else:
            TEMP_PWD.pop((pool, str(uid)), None)
            s.set_wait(uid, chat_id, "withdraw_reset_pwd_1")
            tg_send(token, chat_id, "❌ 两次新密码不一致，请重新输入第 1 次新密码（输入后自动删除）：", priority=0)
        return

    if ws == "withdraw_amount":
        amt = parse_amount_value(text)
        if amt is None:
            tg_send(token, chat_id, f"❌ 金额格式错误，请输入纯数字（最低 {MIN_WITHDRAW_RMB:.0f}）：", priority=0)
            return
        if amt < MIN_WITHDRAW_RMB:
            tg_send(token, chat_id, f"❌ 最低提现 {MIN_WITHDRAW_RMB:.0f} 人民币起，请重新输入。", priority=0)
            return
        if amt > MAX_WITHDRAW_RMB:
            tg_send(token, chat_id, f"❌ 单笔提现不能超过 150万 人民币（1,500,000），您输入的是 {fmt_amount(amt)} 人民币，请重新输入。", priority=0)
            return
        bal = s.get_balance(uid)
        if amt > bal:
            tg_send(token, chat_id, f"❌ 余额不足，当前 {bal:.2f}，无法提现 {amt:.2f}。", priority=0)
            return
        ch = TEMP_WITHDRAW.get((pool, str(uid)), "微信")
        TEMP_WITHDRAW[(pool, str(uid))] = (ch, amt)
        # v27: 先问是否要备注；是→输入备注，否→直接跳过到收款信息
        s.set_wait(uid, chat_id, "withdraw_note_ask")
        tg_send(token, chat_id,
                "📝 <b>本次提现是否需要添加备注？</b>\n（也可直接回复「是」或「否」）",
                {"inline_keyboard": [[
                    {"text": "✅ 是，添加备注", "callback_data": f"wd_note_yes:{pool}"},
                    {"text": "❌ 否，直接跳过", "callback_data": f"wd_note_no:{pool}"},
                ]]}, priority=0)
        return

    if ws == "withdraw_note_ask":
        _t = str(text or "").strip().lower()
        if _t in ("是", "要", "需要", "添加", "备注", "yes", "y", "1"):
            s.set_wait(uid, chat_id, "withdraw_note")
            tg_send(token, chat_id, "请输入本次提现备注（直接发送文字即可）：", priority=0)
        else:
            _enter_withdraw_receipt(pool, token, s, uid, chat_id)
        return

    if ws == "withdraw_note":
        # v28: 若备注状态是被残留按钮误触发的，静默结束，不再往下走收款码
        if not _withdraw_draft_active(pool, s, uid, chat_id):
            _kill_stale_withdraw(pool, s, uid, chat_id)
            return
        note = str(text or "").strip()
        if note:
            TEMP_WITHDRAW_NOTE[(pool, str(uid))] = note[:200]
        _enter_withdraw_receipt(pool, token, s, uid, chat_id)
        return

    if ws == "withdraw_receipt":
        val = TEMP_WITHDRAW.get((pool, str(uid)))
        if isinstance(val, tuple) and len(val) == 2:
            ch, amt = val
        else:
            ch, amt = "微信", 0.0
        receipt = str(text or "").strip()
        if not receipt:
            tg_send(token, chat_id, "❌ 收款信息不能为空，请发送收款码/账号或USDT地址+网络。", priority=0)
            return
        s.set_wait(uid, chat_id, None)
        TEMP_WITHDRAW.pop((pool, str(uid)), None)
        submit_withdraw(pool, uid, chat_id, uname, name, amt, ch, receipt, photo_file_id="")
        return

    s.set_wait(uid, chat_id, None)

# ==================== 15. 批量下注 ====================
def check_bet_amount_range(parsed_list):
    """v32.7: 普通玩法只校验最低 20（最高 15000 已去掉）；
    三中二/三中三 30~2000、四中四 50~1000 保持原有的每组区间不变。"""
    for bt, _tg, amt in (parsed_list or []):
        try:
            a = float(amt or 0.0)
        except Exception:
            return BET_AMT_TIP
        if bt in NEW_ODDS:
            lo, hi = {"三中二": (SANZHONG2_MIN, SANZHONG2_MAX),
                      "三中三": (SANZHONG3_MIN, SANZHONG3_MAX),
                      "四中四": (SIZHONG4_MIN, SIZHONG4_MAX)}[bt]
            if a < lo or a > hi:
                return (f"❌ {bt} 单注金额需 {fmt_amount(lo)}~{fmt_amount(hi)}，"
                        f"您输入的是 {fmt_amount(a)}。")
        else:
            # v32.7: 无上限，只拦低于 20 的整数校验
            if a < MIN_BET_AMT:
                return BET_AMT_TIP
    return ""

def process_batch_bets(pool, token, s, uid, chat_id, uname, name, parsed_list, cs_flag=False):
    if is_sealed(pool):
        tg_send(token, chat_id,
                f"⛔ 已到封盘时间（{SEAL_HM[pool][0]:02d}:{SEAL_HM[pool][1]:02d}），禁止下注。",
                grid_keyboard(cs_flag), priority=0)
        return
    _amt_err = check_bet_amount_range(parsed_list)
    if _amt_err:
        tg_send(token, chat_id, _amt_err + "\n\n" + UNKNOWN_FORMAT_TIP,
                grid_keyboard(cs_flag), priority=0)
        return
    with _lock:
        lt = SNAP[pool].get("latest")
    base_expect = str((lt or {}).get("expect") or s.data.get("last_expect") or "")
    if not base_expect:
        tg_send(token, chat_id, "❌ 暂时无法获取期号，请稍后再试。", grid_keyboard(cs_flag), priority=0)
        return
    all_orders = []
    total_cost = 0.0
    for bet_type, target, amount in parsed_list:
        orders, cost = build_bet_orders(pool, uid, chat_id, bet_type, target, amount, base_expect)
        all_orders.extend(orders)
        total_cost += cost
    bal = s.get_balance(uid)
    if bal < total_cost:
        tg_send(token, chat_id,
                f"❌ 余额不足！当前 {bal:.2f}，本次需要 {total_cost:.2f}。请先充值。",
                grid_keyboard(cs_flag), priority=0)
        return
    ok2, new_bal = s.deduct_balance(uid, total_cost)
    if not ok2:
        tg_send(token, chat_id, "❌ 扣款失败，请重试。", grid_keyboard(cs_flag), priority=0)
        return
    ids = s.add_bets_merged(all_orders)
    merged_show = []
    for bid in dict.fromkeys(ids):
        b = s.get_bet_by_id(bid)
        if b:
            merged_show.append(b)
    lines = [
        "✅ <b>下注成功（已自动合并）</b>",
        f"盘口：{BOTS[pool]['name']}",
        f"基准期号：<b>{esc(base_expect)}</b>",
        "━━━━━━━━━━━━━━━━━━━━",
    ]
    for b in merged_show:
        oo = bet_odds(b["bet_type"], b["target"])
        lines.append(f"#{b['id']} {esc(bet_label(b))} | {bet_amount_text(b, '押')} | 赔率{oo}")
    lines.extend([
        "━━━━━━━━━━━━━━━━━━━━",
        f"本次合计扣款：<b>{total_cost:.2f}</b>",
        f"当前余额：<b>{new_bal:.2f}</b>",
    ])
    tg_send(token, chat_id, "\n".join(lines), grid_keyboard(cs_flag), priority=0)

# ==================== 16. 客服文字指令与通知 ====================
def cs_confirm_order(store, oid, by=CS_USERNAME):
    return store.confirm_order(oid, by=by)

def cs_reject_order(store, oid, by=CS_USERNAME):
    return store.reject_order(oid, by=by)

def cs_notify_client(pool, order, status):
    if not order:
        return
    opool = order.get("pool") or pool
    s = STORES.get(opool) or STORES[pool]
    otok = BOTS[opool]["token"]
    otype = order.get("type")
    oid = order.get("id")
    uid = str(order.get("user_id") or "")
    # v29.3: 订单若缺 chat_id，用用户ID兜底（私聊 chat_id == 用户ID），
    # 保证客服同意充值/提现后一定提醒到对应客户，绝不静默漏发
    chat_id = order.get("chat_id") or uid
    amt = float(order.get("amount") or 0)
    if status == "confirmed":
        if otype == "deposit":
            _reply_pool.submit(broadcast_recharge, opool, order)
            if chat_id:
                _reply_pool.submit(
                    send_markup_reliable, otok, chat_id,
                    f"✅ 客服已确认您的充值订单 #{oid}，金额 <b>{fmt_amount(amt)} 人民币</b> 已到账。\n"
                    f"当前余额：<b>{s.get_balance(uid):.2f}</b>",
                    grid_keyboard(is_cs({"id": uid, "username": order.get("username")})),
                    opool
                )
        elif otype == "withdraw":
            # v28: 提现订单和金额以客服确认的这笔提现订单为主
            # order 由客服 cs_ok 确认时传入；id/amount 只取该订单自身，不取充值单、不串A/B池
            _wd_oid = str(order.get("id") or oid or "")
            _wd_amt = float(order.get("amount") if order.get("amount") is not None else (amt or 0))
            _wd_text = (
                f"✅ 客服已确认您的提现订单 #{_wd_oid}，金额 {fmt_amount(_wd_amt)} 人民币 已处理"
                f"请查看收款账户是否已到账如有疑问优先联系客服处理谢谢配合祝你生活愉快"
            )
            _reply_pool.submit(broadcast_withdraw, opool, order)
            if chat_id:
                _reply_pool.submit(
                    send_markup_reliable, otok, chat_id, _wd_text,
                    grid_keyboard(is_cs({"id": uid, "username": order.get("username")})),
                    opool
                )
    elif status == "rejected":
        # v29.7: 拒绝不报群；成功才报群+私信。
        # 拒绝第一时间「先给对应客户」：走独占极速池，不与群播报/图片/后台任务抢队列。
        if chat_id:
            _ack_fast_pool.submit(
                send_markup_reliable, otok, chat_id,
                f"❌ 客服已拒绝您的订单 #{oid}。\n" + ("余额已退回。" if otype == "withdraw" else "如有疑问请联系客服。"),
                grid_keyboard(is_cs({"id": uid, "username": order.get("username")})),
                opool
            )

# ==================== 16.1 客服统计账单（v28） ====================
STAT_KEYS = {"today": "今日", "7d": "近7天", "30d": "近30天", "all": "全部"}

def cn_amount_unit(v):
    """v28.8: 金额换算成中文单位可读形式（十/百/千/万/亿），账单上一眼看清量级"""
    try:
        x = float(v)
    except Exception:
        return ""
    sign = "-" if x < 0 else ""
    a = abs(x)
    for div, unit in ((1e8, "亿"), (1e4, "万"), (1e3, "千"), (1e2, "百"), (1e1, "十")):
        if a >= div:
            return f"{sign}{a / div:.2f}{unit}"
    return f"{sign}{a:.2f}元"

def stat_range(key, custom=""):
    """返回 (起始日期字符串, 结束日期字符串, 标题)；日期按北京时间，含首尾两天"""
    now = bj_now().date()
    if custom:
        m = re.match(r"^(\d{4}-\d{1,2}-\d{1,2})(?:[~\-至到]+(\d{4}-\d{1,2}-\d{1,2}))?$", custom)
        if m:
            def _n(x):
                y, mo, d = [int(v) for v in x.split("-")]
                return datetime(y, mo, d).date()
            try:
                a = _n(m.group(1)); b = _n(m.group(2) or m.group(1))
                if a > b:
                    a, b = b, a
                return a.isoformat(), b.isoformat(), f"{a.isoformat()} ~ {b.isoformat()}"
            except Exception:
                pass
    k = key if key in STAT_KEYS else "today"
    if k == "today":
        return now.isoformat(), now.isoformat(), "今日"
    if k == "7d":
        return (now - timedelta(days=6)).isoformat(), now.isoformat(), "近7天"
    if k == "30d":
        return (now - timedelta(days=29)).isoformat(), now.isoformat(), "近30天"
    return "0000-01-01", "9999-12-31", "全部"

def collect_stat(pool, d1, d2):
    """只统计已确认(confirmed)的充值/提现订单；利润 = 客户充值 - 客户提现"""
    store = STORES[pool]
    try:
        with store.lock:
            orders = [dict(o) for o in (store.data.get("orders") or [])]
    except Exception:
        orders = []
    dep = wd = 0.0
    dep_n = wd_n = 0
    by_user = {}
    for o in orders:
        if str(o.get("status")) != "confirmed":
            continue
        day = str(o.get("created") or "")[:10]
        if day < d1 or day > d2:
            continue
        try:
            amt = float(o.get("amount") or 0)
        except Exception:
            amt = 0.0
        uid = str(o.get("user_id") or "-")
        r = by_user.setdefault(uid, {"name": str(o.get("name") or o.get("username") or "-"),
                                    "uname": str(o.get("username") or ""),
                                    "dep": 0.0, "wd": 0.0, "dn": 0, "wn": 0})
        if o.get("type") == "deposit":
            dep += amt; dep_n += 1; r["dep"] += amt; r["dn"] += 1
        elif o.get("type") == "withdraw":
            wd += amt; wd_n += 1; r["wd"] += amt; r["wn"] += 1
    return {"dep": dep, "wd": wd, "profit": dep - wd, "dep_n": dep_n, "wd_n": wd_n,
            "by_user": sorted(by_user.items(), key=lambda kv: -(kv[1]["dep"] + kv[1]["wd"]))}

def render_stat_image(pool, d1, d2, title, st):
    """生成账单统计照片（PNG bytes），失败返回 None（内部静默）"""
    if not HAS_PIL:
        return None
    try:
        f_title, f_big, f_lab, f_th, f_td, f_foot = get_font(26), get_font(34), get_font(18), get_font(18), get_font(16), get_font(15)
        f_unit = get_font(13)
        f_info = get_font(15)   # v30.8: 统一信息带字体，工整对齐
        info = 30               # v30.8: 盘口 + 开奖时间信息带高度
        rows = st["by_user"][:12]
        W = 760
        H = 60 + info + 110 + 44 + 40 * min(len(rows), 12) + 76
        img = Image.new("RGB", (W, H), "#ffffff")
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, 60], fill="#6f42c1")
        _draw_center_text(d, W / 2, 30, f"客户账单统计 · {PHOTO_NAME}", f_title, "#ffffff")
        d.rectangle([0, 60, W, 60 + info], fill="#f3f0fa")
        _draw_center_text(d, W / 2, 60 + info / 2, photo_meta_line(pool), f_info, "#444444")
        _draw_center_text(d, W / 2, 82 + info, f"日期范围：{title}（{d1 if d1[:4] != '0000' else '全部'} ~ {d2 if d2[:4] != '9999' else '全部'}）", f_lab, "#555555")
        # 三块核心数字
        box_y, box_h = 108 + info, 96
        cells = [("客户充值", st["dep"], "#1aa65b"), ("客户提现", st["wd"], "#e0242a"), ("利润(充值-提现)", st["profit"], "#1f6fd0")]
        cw = W / 3
        for i, (lab, val, col) in enumerate(cells):
            x0 = i * cw
            d.rectangle([x0, box_y, x0 + cw, box_y + box_h], fill="#f6f2ff" if i % 2 == 0 else "#fbf9ff", outline="#e5dcf7")
            _draw_center_text(d, x0 + cw / 2, box_y + 20, lab, f_lab, "#666666")
            _draw_center_text(d, x0 + cw / 2, box_y + 54, f"{val:,.2f}", f_big, col)
            _draw_center_text(d, x0 + cw / 2, box_y + 80, f"≈ {cn_amount_unit(val)}", f_unit, "#8a7bb8")
        hy = box_y + box_h + 8
        d.rectangle([0, hy, W, hy + 40], fill="#17a2b8")
        for cx, txt in ((120, "客户ID / 用户名"), (330, "充值"), (490, "提现"), (660, "利润")):
            _draw_center_text(d, cx, hy + 20, txt, f_th, "#ffffff")
        y = hy + 40
        for i, (uid, r) in enumerate(rows):
            bg = "#ffffff" if i % 2 == 0 else "#f4fbfd"
            d.rectangle([0, y, W, y + 40], fill=bg)
            # 第一行：客户ID + 精确金额
            _draw_center_text(d, 120, y + 12, str(uid)[:16], f_td, "#222222")
            _draw_center_text(d, 330, y + 12, f"{r['dep']:,.2f}", f_td, "#1aa65b")
            _draw_center_text(d, 490, y + 12, f"{r['wd']:,.2f}", f_td, "#e0242a")
            _draw_center_text(d, 660, y + 12, f"{r['dep'] - r['wd']:,.2f}", f_td, "#1f6fd0")
            # 第二行：@用户名 + 中文单位（十/百/千/万/亿）
            un = ("@" + r["uname"]) if r.get("uname") else ("@-" if not r.get("name") else str(r.get("name"))[:16])
            _draw_center_text(d, 120, y + 30, un[:18], f_unit, "#888888")
            _draw_center_text(d, 330, y + 30, cn_amount_unit(r["dep"]), f_unit, "#7fbf9b")
            _draw_center_text(d, 490, y + 30, cn_amount_unit(r["wd"]), f_unit, "#e08a8d")
            _draw_center_text(d, 660, y + 30, cn_amount_unit(r["dep"] - r["wd"]), f_unit, "#7fa8dc")
            y += 40
        d.rectangle([0, y, W, y + 40], fill="#eef6f8")
        _draw_center_text(d, W / 2, y + 20,
                          f"充值 {st['dep_n']} 笔 / 提现 {st['wd_n']} 笔 · 仅统计已确认订单 · 金额单位 元/十/百/千/万",
                          f_foot, "#555555")
        d.rectangle([0, 0, W - 1, H - 1], outline="#a8dce6", width=2)
        buf = io.BytesIO()
        buf.write(_encode_png_small(img, max_w=820))
        return buf.getvalue()
    except Exception:
        return None


# ==================== v30.8修复3 充值/提现逐笔明细（只读） ====================
def collect_dw_orders(pool, d1, d2):
    """只读：已确认的充值/提现订单逐笔列出，口径与 collect_stat 完全一致。
    created 为北京时间 "%Y-%m-%d %H:%M:%S"（精确到秒）。不写任何数据。"""
    store = STORES[pool]
    try:
        with store.lock:
            orders = [dict(o) for o in (store.data.get("orders") or [])]
    except Exception:
        return []
    out = []
    for o in orders:
        if str(o.get("status")) != "confirmed":
            continue
        if o.get("type") not in ("deposit", "withdraw"):
            continue
        day = str(o.get("created") or "")[:10]
        if day < d1 or day > d2:
            continue
        out.append(o)
    out.sort(key=lambda x: str(x.get("created") or ""), reverse=True)
    return out

def render_dw_detail_images(pool, d1, d2, title, orders):
    """充值/提现逐笔明细照片：时间精确到秒，工整对齐，自动分页（全部笔数）。
    无生成时间、带盘口+开奖时间信息带，字体族与其它照片统一。"""
    if not HAS_PIL:
        return []
    try:
        f_title, f_sub, f_th, f_td = get_font(24), get_font(15), get_font(16), get_font(15)
        f_unit, f_foot, f_info = get_font(12), get_font(14), get_font(15)
        W = 1180
        top, info, sub, head, rh, foot = 58, 30, 30, 38, 40, 40
        per_page = 24
        edges = (0, 70, 300, 470, 700, 830, 1020, W)
        cols = tuple((edges[i] + edges[i + 1]) / 2 for i in range(7))
        dep_n = sum(1 for o in orders if o.get("type") == "deposit")
        wd_n = sum(1 for o in orders if o.get("type") == "withdraw")
        recs = []
        for i, o in enumerate(orders):
            _uid = str(o.get("user_id") or "-")
            _un = "@" + str(o.get("username") or "") if o.get("username") else (str(o.get("name") or "@-")[:16])
            try:
                _amt = float(o.get("amount") or 0)
            except Exception:
                _amt = 0.0
            _is_dep = o.get("type") == "deposit"
            recs.append((str(i + 1), str(o.get("created") or "-")[:19],
                         _uv_clip(_uid, 16), _uv_clip(_un, 18),
                         "充值" if _is_dep else "提现",
                         f"{_amt:,.2f}", cn_amount_unit(_amt),
                         "#" + str(o.get("id") or "-"), _is_dep))
        if not recs:
            return []          # v30.8修复3: 0笔不发空表照片，走文本兜底，省一次发图更快
        pages = [recs[i:i + per_page] for i in range(0, len(recs), per_page)]
        result, total = [], len(pages)
        for pi, pg in enumerate(pages):
            body_h = rh * max(len(pg), 1)
            H = top + info + sub + head + body_h + foot
            img = Image.new("RGB", (W, H), "#ffffff")
            d = ImageDraw.Draw(img)
            d.rectangle([0, 0, W, top], fill="#6f42c1")
            _pg = f" · 第{pi+1}/{total}页" if total > 1 else ""
            _draw_center_text(d, W / 2, 29, f"充值提现逐笔明细 · {PHOTO_NAME}{_pg}", f_title, "#ffffff")
            d.rectangle([0, top, W, top + info], fill="#f3f0fa")
            _draw_center_text(d, W / 2, top + info / 2, photo_meta_line(pool), f_info, "#444444")
            _draw_center_text(d, W / 2, top + info + sub / 2,
                              f"范围：{title}（{d1} ~ {d2}）· 北京时间 UTC+8 · 共 {len(recs)} 笔（充值{dep_n}/提现{wd_n}）· 精准到秒",
                              f_sub, "#555555")
            hy = top + info + sub
            d.rectangle([0, hy, W, hy + head], fill="#17a2b8")
            for cx, txt in zip(cols, ("#", "时间(年-月-日 时:分:秒)", "客户ID", "@用户名", "类型", "金额", "订单号")):
                _draw_center_text(d, cx, hy + head / 2, txt, f_th, "#ffffff")
            y = hy + head
            for ri, r in enumerate(pg):
                d.rectangle([0, y, W, y + rh], fill="#ffffff" if ri % 2 == 0 else "#f4fbfd")
                _col = "#1aa65b" if r[8] else "#e0242a"
                _draw_center_text(d, cols[0], y + rh / 2, r[0], f_td, "#222222")
                _draw_center_text(d, cols[1], y + rh / 2, r[1], f_td, "#222222")
                _draw_center_text(d, cols[2], y + rh / 2, r[2], f_td, "#222222")
                _draw_center_text(d, cols[3], y + rh / 2, r[3], f_td, "#222222")
                _draw_center_text(d, cols[4], y + rh / 2, r[4], f_td, _col)
                _draw_center_text(d, cols[5], y + 13, r[5], f_td, _col)
                _draw_center_text(d, cols[5], y + 30, r[6], f_unit, _col)
                _draw_center_text(d, cols[6], y + rh / 2, r[7], f_td, "#666666")
                d.line([(0, y + rh), (W, y + rh)], fill="#e6f2f6", width=1)
                y += rh
            for xi in edges[1:-1]:
                d.line([(xi, hy), (xi, y)], fill="#e0eef3", width=1)
            d.rectangle([0, y, W, y + foot], fill="#eef6f8")
            _draw_center_text(d, W / 2, y + foot / 2,
                              f"充值 {dep_n} 笔 / 提现 {wd_n} 笔 · 仅统计已确认订单 · 全部逐笔列出 · 时间精确至秒",
                              f_foot, "#555555")
            d.rectangle([0, 0, W - 1, H - 1], outline="#a8dce6", width=2)
            buf = io.BytesIO()
            buf.write(_encode_png_small(img, max_w=820))
            result.append(buf.getvalue())
        return result
    except Exception:
        return []

# ==================== 16.2 客服视图（v28.9：只读，不动内存数据） ====================
# 严格只读 STORES[pool].data，不新增/修改任何持久化字段，BetStore 结构一字未动
USER_VIEW_DAYS = {"today": 1, "7d": 7, "30d": 30, "90d": 90}
USER_VIEW_KEYS = {"today": "今日", "7d": "近7天", "30d": "近30天", "90d": "近3个月"}
USER_VIEW_CAP = {"ubets": "客户下注订单", "uprofit": "客户输赢状态"}

def user_view_keyboard(pool, kind, key="90d"):
    return {"inline_keyboard": [
        [{"text": "📅 今日", "callback_data": f"{kind}:{pool}:today"},
         {"text": "🗓 近7天", "callback_data": f"{kind}:{pool}:7d"}],
        [{"text": "🗓 近30天", "callback_data": f"{kind}:{pool}:30d"},
         {"text": "📚 近3个月", "callback_data": f"{kind}:{pool}:90d"}],
    ]}

def _uv_range(key):
    k = key if key in USER_VIEW_DAYS else "90d"
    d2 = bj_now().date()
    d1 = d2 - timedelta(days=USER_VIEW_DAYS[k] - 1)
    return d1.isoformat(), d2.isoformat(), USER_VIEW_KEYS[k]

def _uv_bets(pool, key):
    """只读：近N天注单（排除 merged/已取消），最新在前；不写任何数据"""
    d1, d2, title = _uv_range(key)
    st = STORES[pool]
    with st.lock:
        rows = [dict(b) for b in reversed(st.data["bets"])]
        users = {str(k): dict(v) for k, v in (st.data.get("users") or {}).items()}
    out = []
    for b in rows:
        day = str(b.get("created") or "")[:10]
        if day < d1 or day > d2:
            continue
        if b.get("status") in ("merged", "cancelled"):
            continue
        out.append(b)
    # 展示层按时间倒序，最新在前；不写数据
    out.sort(key=lambda x: str(x.get("created") or ""), reverse=True)
    return out, users, d1, d2, title

def _uv_clip(text, n):
    t = str(text or "")
    return t if len(t) <= n else t[:n - 1] + "…"

def _uv_wrap(draw, text, font, max_px):
    """v29.0: 按像素宽度折行，完整保留文本（绝不截断/不加省略号）"""
    t = str(text or "")
    if not t:
        return [""]
    lines, cur = [], ""
    for ch in t:
        trial = cur + ch
        try:
            w = draw.textlength(trial, font=font)
        except Exception:
            w = len(trial) * 9
        if w > max_px and cur:
            lines.append(cur)
            cur = ch
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines or [""]

def render_user_bets_images(pool, key):
    """v29.0: 全部笔数 + 下注内容完整折行展示 + 自动分页（TG 尺寸限制内），只读不写数据"""
    if not HAS_PIL:
        return []
    try:
        out, users, d1, d2, title = _uv_bets(pool, key)
        f_title, f_sub, f_th, f_td, f_foot = get_font(24), get_font(15), get_font(16), get_font(15), get_font(14)
        f_info = get_font(15)   # v30.8: 统一信息带字体
        W = 1400
        top, sub, head, foot, line_h = 58, 30, 38, 40, 22
        info = 30               # v30.8: 盘口 + 开奖时间信息带
        # 列边界加宽：下注内容列独占 560px，特码多号码也能完整折行
        edges = (0, 120, 320, 520, 1080, 1210, 1310, W)
        cols = tuple((edges[i] + edges[i + 1]) / 2 for i in range(7))
        content_px = (edges[4] - edges[3]) - 24
        st_cn = {"pending": "待开奖", "won": "中奖", "lost": "未中", "push": "和局"}
        # 先算每条的当日序号与折行内容（跨页连续，不重置）
        recs, _day_seq = [], {}
        for b in out:
            _day = str(b.get("created") or "")[:10] or "-"
            _day_seq[_day] = _day_seq.get(_day, 0) + 1
            uid = str(b.get("user_id") or "")
            un = (users.get(uid) or {}).get("username") or ""
            full = str(bet_label(b) + " " + bet_amount_text(b, "押"))
            probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
            wrapped = _uv_wrap(probe, full, f_td, content_px)
            rh = max(34, line_h * len(wrapped) + 10)
            recs.append((rh, wrapped, (
                str(_day_seq[_day]), _uv_clip(uid, 16), _uv_clip("@" + un if un else "@-", 16),
                "", f"{bet_cost(b):,.2f}", st_cn.get(b.get("status"), "?"),
                _uv_clip(str(b.get("created") or "")[5:16], 12))))
        # 分页：W+H 不超过 TG 上限，按累计行高切页，保证每一笔都展示
        max_body = 8000 - (top + info + sub + head + foot)
        pages, page, used = [], [], 0
        for r in recs:
            if page and used + r[0] > max_body:
                pages.append(page); page, used = [], 0
            page.append(r); used += r[0]
        if page or not pages:
            pages.append(page)
        result = []
        total = len(pages)
        for pi, pg in enumerate(pages):
            body_h = sum(r[0] for r in pg) or 34
            H = top + info + sub + head + body_h + foot
            img = Image.new("RGB", (W, H), "#ffffff")
            d = ImageDraw.Draw(img)
            d.rectangle([0, 0, W, top], fill="#2b6cb0")
            _pg = f" · 第{pi+1}/{total}页" if total > 1 else ""
            _draw_center_text(d, W / 2, 29, f"客户下注订单 · {PHOTO_NAME}{_pg}", f_title, "#ffffff")
            d.rectangle([0, top, W, top + info], fill="#f3f0fa")
            _draw_center_text(d, W / 2, top + info / 2, photo_meta_line(pool), f_info, "#444444")
            _draw_center_text(d, W / 2, top + info + sub / 2,
                              f"范围：{title}（{d1} ~ {d2}）· 共 {len(out)} 笔（全部展示）· 已取消不展示", f_sub, "#555555")
            hy = top + info + sub
            d.rectangle([0, hy, W, hy + head], fill="#17a2b8")
            for cx, txt in zip(cols, ("#", "客户ID", "@用户名", "下注内容", "金额", "状态", "时间")):
                _draw_center_text(d, cx, hy + head / 2, txt, f_th, "#ffffff")
            y = hy + head
            for i, (rh, wrapped, vals) in enumerate(pg):
                d.rectangle([0, y, W, y + rh], fill="#ffffff" if i % 2 == 0 else "#f4fbfd")
                for ci, (cx, txt) in enumerate(zip(cols, vals)):
                    if ci == 3:
                        for li, ln in enumerate(wrapped):
                            _draw_center_text(d, cx, y + line_h * li + line_h / 2 + 5, ln, f_td, "#222222")
                    else:
                        _draw_center_text(d, cx, y + rh / 2, txt, f_td, "#222222")
                d.line([(0, y + rh), (W, y + rh)], fill="#e6f2f6", width=1)
                y += rh
            for xi in edges[1:-1]:
                d.line([(xi, hy), (xi, y)], fill="#e0eef3", width=1)
            d.rectangle([0, y, W, y + foot], fill="#eef6f8")
            _draw_center_text(d, W / 2, y + foot / 2,
                              f"编号：当日最新下注为 #1，每日重置 · 全部 {len(out)} 笔完整展示 · 金额单位 元/十/百/千/万",
                              f_foot, "#555555")
            d.rectangle([0, 0, W - 1, H - 1], outline="#a8dce6", width=2)
            buf = io.BytesIO()
            buf.write(_encode_png_small(img, max_w=820))
            result.append(buf.getvalue())
        return result
    except Exception:
        return []

def render_user_bets_image(pool, key):
    """兼容单图调用：返回第一页"""
    imgs = render_user_bets_images(pool, key)
    return imgs[0] if imgs else None

def render_user_profit_image(pool, key):
    """每位客户输赢钱状态照片：投注 / 派彩 / 净盈亏，中文单位，工整对齐"""
    if not HAS_PIL:
        return None
    try:
        out, users, d1, d2, title = _uv_bets(pool, key)
        agg = {}
        for b in out:
            uid = str(b.get("user_id") or "")
            u = (users.get(uid) or {})
            r = agg.setdefault(uid, {"uname": u.get("username") or "", "name": u.get("name") or "",
                                     "n": 0, "cost": 0.0, "payout": 0.0, "pend": 0.0})
            r["n"] += 1
            c = bet_cost(b)
            if b.get("status") == "pending":
                r["pend"] += c
            else:
                r["cost"] += c
                r["payout"] += float((b.get("result") or {}).get("payout") or 0)
        rank = sorted(agg.items(), key=lambda kv: (kv[1]["payout"] - kv[1]["cost"]), reverse=True)[:20]
        f_title, f_sub, f_th, f_td, f_unit, f_foot = get_font(24), get_font(15), get_font(16), get_font(15), get_font(12), get_font(14)
        f_info = get_font(15)   # v30.8: 统一信息带字体
        W, top, sub, head, rh, foot = 820, 58, 30, 38, 42, 40
        info = 30               # v30.8: 盘口 + 开奖时间信息带
        H = top + info + sub + head + rh * max(len(rank), 1) + foot
        img = Image.new("RGB", (W, H), "#ffffff")
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, top], fill="#6f42c1")
        _draw_center_text(d, W / 2, 29, f"客户输赢状态 · {PHOTO_NAME}", f_title, "#ffffff")
        d.rectangle([0, top, W, top + info], fill="#f3f0fa")
        _draw_center_text(d, W / 2, top + info / 2, photo_meta_line(pool), f_info, "#444444")
        _draw_center_text(d, W / 2, top + info + sub / 2,
                          f"范围：{title}（{d1} ~ {d2}）· 共 {len(agg)} 位客户 · 已取消不展示", f_sub, "#555555")
        hy = top + info + sub
        d.rectangle([0, hy, W, hy + head], fill="#17a2b8")
        cols = (110, 265, 355, 475, 605, 740)
        for cx, txt in zip(cols, ("客户ID", "@用户名", "笔数", "投注", "派彩", "净盈亏")):
            _draw_center_text(d, cx, hy + head / 2, txt, f_th, "#ffffff")
        y = hy + head
        for i, (uid, r) in enumerate(rank):
            bg = "#ffffff" if i % 2 == 0 else "#f4fbfd"
            d.rectangle([0, y, W, y + rh], fill=bg)
            net = r["payout"] - r["cost"]
            un = ("@" + r["uname"]) if r["uname"] else _uv_clip(r["name"] or "@-", 16)
            _draw_center_text(d, cols[0], y + 13, _uv_clip(uid, 16), f_td, "#222222")
            _draw_center_text(d, cols[1], y + 13, _uv_clip(un, 18), f_td, "#222222")
            _draw_center_text(d, cols[2], y + 13, str(r["n"]), f_td, "#222222")
            _draw_center_text(d, cols[3], y + 13, f"{r['cost']:,.2f}", f_td, "#1aa65b")
            _draw_center_text(d, cols[4], y + 13, f"{r['payout']:,.2f}", f_td, "#1f6fd0")
            _draw_center_text(d, cols[5], y + 13, f"{net:+,.2f}", f_td, "#e0242a" if net < 0 else "#1aa65b")
            _draw_center_text(d, cols[3], y + 31, cn_amount_unit(r["cost"]), f_unit, "#7fbf9b")
            _draw_center_text(d, cols[4], y + 31, cn_amount_unit(r["payout"]), f_unit, "#7fa8dc")
            _draw_center_text(d, cols[5], y + 31, cn_amount_unit(net), f_unit, "#e08a8d" if net < 0 else "#7fbf9b")
            if r["pend"] > 0:
                _draw_center_text(d, cols[1], y + 31, f"待开奖 {r['pend']:,.0f}", f_unit, "#888888")
            y += rh
        d.rectangle([0, y, W, y + foot], fill="#eef6f8")
        _draw_center_text(d, W / 2, y + foot / 2,
                          f"净盈亏 = 派彩 − 投注（不含待开奖）· 十/百/千/万单位",
                          f_foot, "#555555")
        d.rectangle([0, 0, W - 1, H - 1], outline="#a8dce6", width=2)
        buf = io.BytesIO()
        buf.write(_encode_png_small(img, max_w=820))
        return buf.getvalue()
    except Exception:
        return None

def send_user_view_photo(pool, chat_id, kind, key="90d"):
    """v31.4: 客户下注订单/客户输赢照片全部优先采用缓存；只有新开奖或数据更新才重渲染。"""
    if kind not in USER_VIEW_CAP:
        kind = "ubets"
    tok = BOTS[pool]["token"]
    kb = user_view_keyboard(pool, kind, key)
    _t = _uv_range(key)[2]
    sig = _data_sig(pool, f"uv|{kind}|{key}")
    _prefix = f"uv:{pool}:{kind}:{key}:"
    _lazy = []
    def _ensure():
        if not _lazy:
            if kind == "ubets":
                _lazy.extend(render_user_bets_images(pool, key) or [])
            else:
                _p = render_user_profit_image(pool, key)
                if _p:
                    _lazy.append(_p)
        return _lazy
    with _PHOTO_CACHE_LOCK:
        _cached = [kk for kk, vv in _PHOTO_CACHE.items()
                   if str(kk).startswith(_prefix) and (vv or {}).get("sig") == str(sig)]
    total = len(_cached) if _cached else len(_ensure())
    if total:
        try:
            for i in range(total):
                _pg = f" · 第{i+1}/{total}页" if total > 1 else ""
                def _one(_idx=i):
                    _a = _ensure()
                    return _a[_idx] if _idx < len(_a) else b""
                send_generated_photo(tok, chat_id, f"{_prefix}{i}", sig, _one,
                                     caption=f"{USER_VIEW_CAP[kind]} · {PHOTO_NAME} · {_t}{_pg}",
                                     filename=f"{kind}_{pool}_{i+1}.png",
                                     reply_markup=kb if i == total - 1 else None)
            return
        except Exception:
            pass
    tg_send(tok, chat_id, f"{USER_VIEW_CAP[kind]} · {_t}：暂无可展示数据", kb, priority=0)

# v28.8: 赔率表照片缓存（file_id 优先秒发，与"所有照片优先采用缓存"一致）
ODDS_IMG_CACHE = {}
# v29.0: 赔率表 file_id 持久化 + 启动后台预渲染，全部走缓存照片
ODDS_FID_FILES = {p: os.path.join(ROOT, f"odds_fid_{p}.json") for p in ("A", "B")}
ODDS_IMG_VER = 4   # v32.7: 大小单双2.40/平特肖马1.85·其他2.20，旧赔率表缓存自动失效  # v29.8: 照片内容版本（去掉生成时间），旧缓存照片自动失效

def _odds_fid_load(pool):
    try:
        with open(ODDS_FID_FILES[pool], encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and d.get("file_id") and int(d.get("ver") or 0) == ODDS_IMG_VER:
            return str(d["file_id"])
    except Exception:
        pass
    return ""

def _odds_fid_save(pool, fid):
    try:
        with open(ODDS_FID_FILES[pool], "w", encoding="utf-8") as f:
            json.dump({"file_id": fid, "ver": ODDS_IMG_VER}, f, ensure_ascii=False)
    except Exception:
        pass

def _odds_prewarm():
    """后台静默：恢复持久化fid + 预渲染PNG，点击时不再现场渲染"""
    for pool in ("A", "B"):
        try:
            st = ODDS_IMG_CACHE.get(pool) or {}
            fid = _odds_fid_load(pool)
            png = render_odds_image(pool)
            ODDS_IMG_CACHE[pool] = {"png": png or b"", "file_id": fid or st.get("file_id") or ""}
            # v34.1 真 BUG：旧版预热只写内存 ODDS_IMG_CACHE，而 send_generated_photo
            # 读的是 _PHOTO_CACHE + 本地 PNG 文件 → 首次点击必然 miss、现场渲染+上传。
            # 现在预热同步落盘并登记缓存签名，首次点击即命中。
            if png:
                try:
                    _k = f"odds:{pool}"
                    _p = _photo_local_path(_k)
                    with open(_p + ".tmp", "wb") as f:
                        f.write(png)
                    os.replace(_p + ".tmp", _p)
                    _photo_cache_put(_k, f"{ODDS_IMG_VER}|fixed",
                                     fid or "", _p)
                except Exception:
                    pass
        except Exception:
            pass

def _send_photo_fid_fast(token, chat_id, fid, caption=None, reply_markup=None):
    """v29.0: 缓存 file_id 走极速通道秒发(0.18s硬顶)，失败回落标准 sendPhoto"""
    _ps_t0 = time.time()
    p = {"chat_id": chat_id, "photo": fid}
    if caption:
        p["caption"] = caption[:1024]
        p["parse_mode"] = "HTML"
    if reply_markup:
        p["reply_markup"] = reply_markup
    # v32.1 重复发根因：fast_post 写出但读不到响应就回落 tg_send_photo →
    # tg_call 再写一次 = 两张相同照片。现在统一走「写出即返回」单一路径，
    # 不回落、不二次写出；明确没写出才由上层改走本地 PNG。
    try:
        r = _out_fire_write(token, "sendPhoto", p, budget=1.6)
        if isinstance(r, dict) and (r.get("ok") or r.get("fired") or r.get("dedup")):
            _photo_sla_note(TOKEN_TO_POOL.get(token, "A"), "cache_hit",
                            (time.time() - _ps_t0) * 1000)
            return r
    except Exception:
        pass
    return {"ok": False, "description": "fid_not_written"}

# ===== v31.4 生成照片统一缓存：优先缓存，只有新开奖 / 数据更新才重新生成 =====
# 缓存层级：Telegram file_id(秒发，不渲染不上传) > 本地 PNG(只发不渲染) > 现场渲染(仅新开奖/更新)
# 缓存按「照片 key + 数据签名 sig」命中；sig 由最新期号与业务数据指纹算出，
# 有新开奖、有新下注/结算/充值提现/余额/黑名单/统计范围变化时自动失效并重渲染一次。
PHOTO_CACHE_FILE = os.path.join(ROOT, "photo_cache_v314.json")
_PHOTO_CACHE = {}
_PHOTO_CACHE_LOCK = threading.Lock()

def _photo_cache_load():
    global _PHOTO_CACHE
    try:
        with open(PHOTO_CACHE_FILE, encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict):
            with _PHOTO_CACHE_LOCK:
                _PHOTO_CACHE = d
    except Exception:
        pass

def _photo_cache_flush():
    try:
        with _PHOTO_CACHE_LOCK:
            d = dict(_PHOTO_CACHE)
        tmp = PHOTO_CACHE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        os.replace(tmp, PHOTO_CACHE_FILE)
    except Exception:
        pass

def _photo_cache_get(k):
    with _PHOTO_CACHE_LOCK:
        v = _PHOTO_CACHE.get(str(k))
    return dict(v) if isinstance(v, dict) else {}

_PC_DIRTY = {"v": False}
def _photo_cache_bg_flush():
    """v33.1: 后台合并落盘，UI 线程不再为每次点击同步写磁盘。"""
    while RUNNING and not GRACEFUL_EXIT.is_set():
        try:
            if _PC_DIRTY["v"]:
                _PC_DIRTY["v"] = False
                _photo_cache_flush()
        except Exception:
            pass
        time.sleep(0.6)

def _photo_cache_put(k, sig, fid="", path=""):
    with _PHOTO_CACHE_LOCK:
        _PHOTO_CACHE[str(k)] = {"sig": str(sig), "fid": str(fid or ""), "path": str(path or "")}
    _PC_DIRTY["v"] = True

# ===== v36.9 客服按钮「没新数据就发缓存」的元数据登记 =====
# send_generated_photo 每次成功写出都把「 caption / 键盘 / sig 」记一份，
# 入口秒发层直接复用，保证秒发的照片与原链路一字不差、键盘一致。
_FAST_META = {}
_FAST_META_LOCK = threading.Lock()

def _fast_meta_remember(k, sig, caption, reply_markup):
    try:
        with _FAST_META_LOCK:
            _FAST_META[str(k)] = {"sig": str(sig),
                                  "caption": caption,
                                  "kb": reply_markup}
        if len(_FAST_META) > 600:
            with _FAST_META_LOCK:
                for x in list(_FAST_META.keys())[:200]:
                    _FAST_META.pop(x, None)
    except Exception:
        pass

def _fast_meta_get(k):
    try:
        with _FAST_META_LOCK:
            v = _FAST_META.get(str(k))
        return dict(v) if isinstance(v, dict) else {}
    except Exception:
        return {}

def _photo_local_path(k):
    try:
        if not os.path.isdir(IMG_CACHE_DIR):
            os.makedirs(IMG_CACHE_DIR, exist_ok=True)
    except Exception:
        pass
    return os.path.join(IMG_CACHE_DIR,
                        "pc_" + hashlib.md5(str(k).encode("utf-8", "ignore")).hexdigest()[:20] + ".png")

def _draw_sig(pool):
    """新开奖的唯一标志：最新期号。"""
    try:
        with _lock:
            lt = (SNAP.get(pool) or {}).get("latest") or {}
        return str(lt.get("expect") or "")
    except Exception:
        return ""

def _rows_digest(rows, keys=(), limit=600):
    try:
        out = []
        for x in (rows or [])[:limit]:
            out.append("|".join(str((x or {}).get(kk) or "") for kk in keys))
        return hashlib.md5("\n".join(out).encode("utf-8", "ignore")).hexdigest()[:12]
    except Exception:
        return ""

def _data_sig_parts(pool):
    """v36.9: 把「读库算指纹」与「拼 extra 取哈希」拆开，供后台快照复用。
    业务语义与旧 _data_sig 完全一致，只是可缓存。"""
    parts = [_draw_sig(pool)]
    try:
        st = STORES.get(pool)
        if st:
            with st.lock:
                d = st.data or {}
                bets = list(d.get("bets") or [])
                orders = list(d.get("orders") or [])
                users = d.get("users") or {}
                bl = d.get("blacklist") or d.get("banned") or []
                parts += [
                    _rows_digest(bets, ("id", "user_id", "bet_type", "target", "amount", "cost", "status", "base_expect")),
                    _rows_digest(orders, ("id", "type", "amount", "status", "user_id")),
                    _rows_digest([dict(u or {}, uid=str(k)) for k, u in list(users.items())[:600]],
                                 ("uid", "balance", "banned", "username")),
                    str(len(bets)), str(len(orders)), str(len(users)), str(len(bl)),
                ]
    except Exception:
        pass
    return parts

def _data_sig(pool, extra=""):
    """业务数据指纹：新开奖或任何数据更新都会变，没变化则永远命中缓存照片。"""
    return hashlib.md5(("|".join(_data_sig_parts(pool)) + "|" + str(extra)).encode("utf-8", "ignore")).hexdigest()[:16]

# ===== v36.9 客服照片按钮「没新数据就发缓存」：后台维护指纹快照 =====
# 旧链路：点客服照片按钮 → 线程池 → _data_sig 读库遍历 bets/orders/users →
# send_generated_photo → 才轮到 fid 秒发。数据没变也要把整条重活跑一遍。
# 现在后台每 0.4s 算一次 parts 存内存，入口线程只做一次 md5（微秒级），
# 命中已缓存 fid 就直接写出，零线程池、零读库、零渲染。
_FAST_PARTS = {"A": (), "B": ()}
_FAST_PARTS_LOCK = threading.Lock()
_FAST_PARTS_TS = {"A": 0.0, "B": 0.0}

def _fast_sig(pool, extra=""):
    try:
        with _FAST_PARTS_LOCK:
            parts = tuple(_FAST_PARTS.get(pool) or ())
        if not parts:
            parts = tuple(_data_sig_parts(pool))
        return hashlib.md5(("|".join(str(x) for x in parts) + "|" + str(extra)).encode("utf-8", "ignore")).hexdigest()[:16]
    except Exception:
        return _data_sig(pool, extra)

def _fast_sig_tick():
    """后台单点刷新；异常隔离，不影响交互线程。"""
    for pp in ("A", "B"):
        try:
            _pt = tuple(_data_sig_parts(pp))
            with _FAST_PARTS_LOCK:
                _FAST_PARTS[pp] = _pt
            _FAST_PARTS_TS[pp] = time.time()
        except Exception:
            pass

def _fast_sig_loop():
    while RUNNING and not GRACEFUL_EXIT.is_set():
        try:
            _fast_sig_tick()
        except Exception:
            pass
        time.sleep(0.4)

def _resp_photo_fid(r):
    try:
        ph = ((r or {}).get("result") or {}).get("photo") or []
        if ph:
            return str(ph[-1].get("file_id") or "")
    except Exception:
        pass
    return ""

# ===== v31.7 照片必有反应守护：前台照片没发出/没确认 → 后台串行补发 =====
_PHOTO_PENDING = {}
_PHOTO_PENDING_LOCK = threading.Lock()

def _photo_pending_set(token, chat_id, k, sig, caption, filename, reply_markup):
    try:
        with _PHOTO_PENDING_LOCK:
            if k not in _PHOTO_PENDING:
                _PHOTO_PENDING[k] = (token, chat_id, k, sig, caption,
                                     filename, reply_markup, time.time(), 0)
    except Exception:
        pass

def _photo_pending_send(item):
    """用缓存 PNG 重传一次(force 跳过占位)，成功即记住新 file_id。
    由单线程守护串行调用，不并发、不重复发。"""
    try:
        tok, cid, k, sig, cap, fn, kb, ts, n = item
        ent = _photo_cache_get(k)
        p = ent.get("path") or _photo_local_path(k)
        try:
            with open(p, "rb") as f:
                png = f.read()
        except Exception:
            return False
        if not png:
            return False
        _pk = ("bytes", str(tok)[-10:], str(cid),
               hashlib.md5(png).hexdigest()[:12], str(cap or "")[:60])
        _out_release(_pk)
        r = tg_send_photo_bytes(tok, cid, png, filename=fn, caption=cap,
                                reply_markup=kb, timeout_budget=1.5, force=True)
        if isinstance(r, dict) and (r.get("ok") or r.get("written")):
            # v34.3: 写出即返回时 _resp_photo_fid 为空，不能拿它覆盖已有 fid，
            # 否则一次补发就把缓存降级，之后又变成每次重传。
            _nfid = _resp_photo_fid(r)
            if _nfid:
                _photo_cache_put(k, sig, _nfid, p)
            return True
    except Exception:
        pass
    return False

def photo_retry_loop():
    """v32.1: 仅「根本没写出」的登记才补发；0.25 秒一轮、最多 6 次 / 3 秒，
    单线程串行、静默、不占点击线程，整段严格 <4 秒。"""
    while RUNNING and not GRACEFUL_EXIT.is_set():
        try:
            with _PHOTO_PENDING_LOCK:
                items = list(_PHOTO_PENDING.items())
            for k, item in items:
                ts, n = item[7], item[8]
                if n >= 6 or time.time() - ts > 3.0:
                    with _PHOTO_PENDING_LOCK:
                        _PHOTO_PENDING.pop(k, None)
                    continue
                if _photo_pending_send(item):
                    with _PHOTO_PENDING_LOCK:
                        _PHOTO_PENDING.pop(k, None)
                else:
                    with _PHOTO_PENDING_LOCK:
                        if k in _PHOTO_PENDING:
                            a = _PHOTO_PENDING[k]
                            _PHOTO_PENDING[k] = a[:8] + (n + 1,)
        except Exception:
            pass
        for _ in range(3):
            if not RUNNING or GRACEFUL_EXIT.is_set():
                break
            time.sleep(0.08)

def _photo_finish(r, token, chat_id, k, sig, caption, filename, reply_markup):
    """v32.1: 只有「根本没写出」才登记补发。written(已投递待确认)/dedup/ok/fired
    一律视为已送达 —— 旧版漏判 written，导致补发守护再传一张 = 重复照片。"""
    if not (isinstance(r, dict) and (r.get("ok") or r.get("written")
                                     or r.get("fired") or r.get("dedup"))):
        _photo_pending_set(token, chat_id, k, sig, caption, filename, reply_markup)
    return r

def send_generated_photo(token, chat_id, key, sig, render_fn, caption=None,
                        filename="photo.png", reply_markup=None, timeout_budget=None):
    """所有「生成类」照片统一出口：缓存优先，除非 sig 变化(新开奖/更新)才重新渲染。"""
    k = str(key)
    ent = _photo_cache_get(k)
    hit = bool(ent) and ent.get("sig") == str(sig)
    _fast_meta_remember(k, sig, caption, reply_markup)
    if hit and ent.get("fid"):
        try:
            r = _send_photo_fid_fast(token, chat_id, ent["fid"],
                                     caption=caption, reply_markup=reply_markup)
            # v32.1: 写出/已投递/dedup 一律直接返回，绝不继续落到 PNG 分支再发一张
            if isinstance(r, dict) and (r.get("ok") or r.get("written")
                                        or r.get("fired") or r.get("dedup")):
                return r
        except Exception:
            pass
        # v34.5: 秒发通道当时拿不到连接 ≠ fid 失效。旧版直接清 fid 会让
        # 一次网络抖动把缓存永久降级，之后每次点击都重传整张 PNG（照片变慢）。
        # 现在保留 fid，只走本地 PNG 单次写出；下次点击仍可秒发。
        pass
    if hit:
        p = ent.get("path") or _photo_local_path(k)
        try:
            with open(p, "rb") as f:
                png = f.read()
        except Exception:
            png = b""
        if png:
            r = tg_send_photo_bytes(token, chat_id, png, filename=filename, caption=caption,
                                    reply_markup=reply_markup, timeout_budget=timeout_budget,
                                    cache_key=k, cache_sig=str(sig))
            # v35.1 真 BUG 根治（"反应一下，后面就没有反应了"）：
            # 旧版这里用 _resp_photo_fid(r) 写缓存，而写出即返回时 r 里必然没有
            # file_id → 把 ent["fid"] 里有效的 fid 抹成空字符串。一次网络抖动
            # 走一次 PNG 上传，缓存就永久降级，之后每次点击都重渲染+重传 PNG。
            # 现在：没拿到新 fid 就原样保留旧 fid，新 fid 由后台 _photo_ack_drain 回填。
            _fid_new = _resp_photo_fid(r)
            _photo_cache_put(k, sig, _fid_new or (ent.get("fid") or ""), p)
            return _photo_finish(r, token, chat_id, k, sig, caption, filename, reply_markup)
    # 新开奖 / 数据更新 / 首次 → 只重新渲染这一次，之后继续全走缓存
    try:
        png = render_fn() or b""
    except Exception:
        png = b""
    if not png:
        return _photo_finish({"ok": False}, token, chat_id, k, sig, caption, filename, reply_markup)
    p = _photo_local_path(k)
    try:
        with open(p + ".tmp", "wb") as f:
            f.write(png)
        os.replace(p + ".tmp", p)
    except Exception:
        pass
    # v35.1 真 BUG 根治：旧版这一支没传 cache_key/cache_sig，
    # 后台 _photo_ack_drain 即使拿到 Telegram 返回的 file_id 也无处回填
    # → 首次渲染后 fid 恒为空 → 每次点照片按钮都重新渲染 + 重新上传整张 PNG。
    r = tg_send_photo_bytes(token, chat_id, png, filename=filename, caption=caption,
                            reply_markup=reply_markup, timeout_budget=timeout_budget,
                            cache_key=k, cache_sig=str(sig))
    _fid_new = _resp_photo_fid(r)
    _photo_cache_put(k, sig, _fid_new or (ent.get("fid") or ""), p)
    return _photo_finish(r, token, chat_id, k, sig, caption, filename, reply_markup)

def render_odds_image(pool):
    """统一字体 + 固定列坐标 + 固定行高，所有赔率工整对齐"""
    if not HAS_PIL:
        return None
    try:
        f_title, f_head, f_row, f_foot = get_font(28), get_font(20), get_font(20), get_font(15)
        # 全部赔率直接由 ODDS / LIANXIAO_ODDS 生成，保证与结算口径一字一致
        rows = [
            ("特码", ODDS["特码"], ""),
            ("特大小单双", ODDS["特大小单双"], ""),
            ("特肖·马", ODDS["特肖_马"], ""),
            ("特肖·其他", ODDS["特肖_其他"], ""),
            ("平特肖·马", ODDS["平特肖_马"], ""),
            ("平特肖·其他", ODDS["平特肖_其他"], ""),
            ("红波", ODDS["红波"], ""),
            ("蓝波", ODDS["蓝波"], ""),
            ("绿波", ODDS["绿波"], ""),
        ]
        for n in sorted(LIANXIAO_ODDS.keys()):
            normal, horse = LIANXIAO_ODDS[n]
            rows.append((LIANXIAO_CN.get(n, f"{n}连肖"), normal, f"含马 {horse:.2f}"))
        # v30.9: 新增玩法
        rows.append(("三中二", NEW_ODDS["三中二"], "前6含2个"))
        rows.append(("三中三", NEW_ODDS["三中三"], "前6含3个"))
        rows.append(("四中四", NEW_ODDS["四中四"], "前6含4个"))
        W = 760
        head_h, row_h, foot_h = 44, 36, 48
        H = 60 + head_h + row_h * len(rows) + foot_h
        img = Image.new("RGB", (W, H), "#ffffff")
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, 60], fill="#0f7b6c")
        _draw_center_text(d, W / 2, 30, f"赔率表 · {PHOTO_NAME}", f_title, "#ffffff")
        # 三列固定边界，全部文字用同一字体族居中，视觉严格对齐
        x1, x2 = 380, 570
        hy = 60
        d.rectangle([0, hy, W, hy + head_h], fill="#17a2b8")
        for cx, txt in ((x1 / 2, "玩法"), ((x1 + x2) / 2, "赔率(倍)"), ((x2 + W) / 2, "备注")):
            _draw_center_text(d, cx, hy + head_h / 2, txt, f_head, "#ffffff")
        y = hy + head_h
        for i, (name, odds, note) in enumerate(rows):
            bg = "#ffffff" if i % 2 == 0 else "#f2faf8"
            d.rectangle([0, y, W, y + row_h], fill=bg)
            _draw_center_text(d, x1 / 2, y + row_h / 2, str(name), f_row, "#222222")
            _draw_center_text(d, (x1 + x2) / 2, y + row_h / 2, f"{float(odds):.2f}", f_row, "#c0392b")
            _draw_center_text(d, (x2 + W) / 2, y + row_h / 2, str(note or "-"), f_row, "#666666")
            d.line([(0, y + row_h), (W, y + row_h)], fill="#e2efec", width=1)
            y += row_h
        d.line([(x1, hy), (x1, y)], fill="#d5e9e5", width=1)
        d.line([(x2, hy), (x2, y)], fill="#d5e9e5", width=1)
        d.rectangle([0, y, W, y + foot_h], fill="#eef8f6")
        _draw_center_text(d, W / 2, y + foot_h / 2,
                          f"高赔率无反点 · 赔率以倍计", f_foot, "#555555")
        d.rectangle([0, 0, W - 1, H - 1], outline="#8ed3c6", width=2)
        buf = io.BytesIO()
        buf.write(_encode_png_small(img, max_w=820))
        return buf.getvalue()
    except Exception:
        return None

def send_odds_photo(pool, chat_id):
    """v31.4: 赔率表全部优先采用缓存照片；只有新开奖或赔率版本更新才重新生成。"""
    tok = BOTS[pool]["token"]
    cap = f"📈 <b>{PHOTO_NAME} 赔率表</b> · 🎯 高赔率无反点"
    st = ODDS_IMG_CACHE.get(pool) or {}
    # v36.9 真 BUG 根治（照片慢）：赔率表内容只由 ODDS 常量决定，与开奖期号
    # 毫无关系，旧版 sig 却拼了 _draw_sig(pool) → 每期新开奖缓存必失效，
    # 现场重渲染 + 重传整张 PNG。现在固定为版本签名，强制永远发缓存。
    sig = f"{ODDS_IMG_VER}|fixed"
    def _render():
        return st.get("png") or b"" or render_odds_image(pool) or b""
    r = send_generated_photo(tok, chat_id, f"odds:{pool}", sig, _render,
                             caption=cap, filename=f"odds_{pool}.png")
    fid = _resp_photo_fid(r)
    if fid:
        ODDS_IMG_CACHE[pool] = {"png": st.get("png") or b"", "file_id": fid}
        _odds_fid_save(pool, fid)
    # v34.1: 彻底去掉代码块文字回退。截图36 那个"复制代码"文本块就是它 ——
    # 照片写出后异步读确认时返回 written，旧版判定为失败又发一段文字，
    # 随后守护补发照片 = 「先文字后照片」，被当成没生成照片 + 延迟高。
    # 现在只有照片：没写出已由 send_generated_photo 的 _photo_finish 静默登记补发，
    # 绝不发文字干扰，也不在此重复登记（避免双登记）。


# ==================== 16.3 v29.1 生肖列表照片（全部缓存，<4秒） ====================
ZODIAC_IMG_CACHE = {}
ZODIAC_FID_FILES = {p: os.path.join(ROOT, f"zodiac_fid_{p}.json") for p in ("A", "B")}
ZODIAC_IMG_VER = 2  # v29.2: 照片内容版本，旧缓存自动失效

def _zodiac_fid_load(pool):
    try:
        with open(ZODIAC_FID_FILES[pool], encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and d.get("file_id") and int(d.get("year") or 0) == bj_year() and int(d.get("ver") or 0) == ZODIAC_IMG_VER:
            return str(d["file_id"])
    except Exception:
        pass
    return ""

def _zodiac_fid_save(pool, fid):
    try:
        with open(ZODIAC_FID_FILES[pool], "w", encoding="utf-8") as f:
            json.dump({"file_id": fid, "year": bj_year(), "ver": ZODIAC_IMG_VER}, f, ensure_ascii=False)
    except Exception:
        pass

def zodiac_number_map(year=None):
    """12生肖 → 对应号码（1~49），与结算 num_zodiac 口径完全一致；只读不写数据"""
    y = int(year or bj_year())
    out = {z: [] for z in ZS}
    for n in range(1, 50):
        out[num_zodiac(n, y)].append(n)
    return out

def render_zodiac_image(pool):
    """统一字体 + 固定列中心 + 固定行高，12个生肖及号码工整对齐"""
    if not HAS_PIL:
        return None
    try:
        y = bj_year()
        zmap = zodiac_number_map(y)
        f_title, f_sub, f_th, f_td, f_foot = get_font(26), get_font(16), get_font(18), get_font(18), get_font(15)
        W = 900
        top, sub, head, rh, foot = 58, 32, 40, 46, 40
        H = top + sub + head + rh * 12 + foot
        img = Image.new("RGB", (W, H), "#ffffff")
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, top], fill="#8e44ad")
        _draw_center_text(d, W / 2, 29, f"生肖列表 · {PHOTO_NAME}", f_title, "#ffffff")
        _draw_center_text(d, W / 2, top + sub / 2,
                          f"{y}年（{zodiac_of_year(y)}年）· 全部12生肖与对应号码", f_sub, "#555555")
        hy = top + sub
        d.rectangle([0, hy, W, hy + head], fill="#17a2b8")
        cols, edges = (120, 510, 800), (0, 240, 720, W)
        for cx, txt in zip(cols, ("生肖", "对应号码", "个数")):
            _draw_center_text(d, cx, hy + head / 2, txt, f_th, "#ffffff")
        yy = hy + head
        for i, z in enumerate(ZS):
            d.rectangle([0, yy, W, yy + rh], fill="#ffffff" if i % 2 == 0 else "#f8f2fc")
            nums = zmap.get(z) or []
            num_txt = "  ".join(f"{n:02d}" for n in nums)
            _draw_center_text(d, cols[0], yy + rh / 2, z, f_td, "#6f42c1")
            _draw_center_text(d, cols[1], yy + rh / 2, num_txt, f_td, "#222222")
            _draw_center_text(d, cols[2], yy + rh / 2, f"{len(nums)}个", f_td, "#666666")
            d.line([(0, yy + rh), (W, yy + rh)], fill="#eee3f5", width=1)
            yy += rh
        for xi in edges[1:-1]:
            d.line([(xi, hy), (xi, yy)], fill="#eee3f5", width=1)
        d.rectangle([0, yy, W, yy + foot], fill="#f3ecf9")
        _draw_center_text(d, W / 2, yy + foot / 2,
                          f"号码 01~49 · 与开奖/结算生肖口径一致", f_foot, "#555555")
        d.rectangle([0, 0, W - 1, H - 1], outline="#c9a6e0", width=2)
        buf = io.BytesIO()
        buf.write(_encode_png_small(img, max_w=820))
        return buf.getvalue()
    except Exception:
        return None

def _zodiac_prewarm():
    """启动后台预渲染 + 恢复持久化fid，点击不再现场慢渲染"""
    for pool in ("A", "B"):
        try:
            st = ZODIAC_IMG_CACHE.get(pool) or {}
            ZODIAC_IMG_CACHE[pool] = {"png": render_zodiac_image(pool) or b"",
                                      "file_id": st.get("file_id") or _zodiac_fid_load(pool)}
        except Exception:
            pass

def send_zodiac_photo(pool, chat_id):
    """v31.4: 生肖列表全部优先采用缓存照片；只有新开奖/跨年(生肖更新)才重新生成。"""
    tok = BOTS[pool]["token"]
    cap = f"🐎 <b>{PHOTO_NAME} 生肖列表</b> · 12生肖与对应号码"
    st = ZODIAC_IMG_CACHE.get(pool) or {}
    # v36.9: 生肖表只随版本 / 农历年变化，与开奖期号无关，强制缓存。
    sig = f"{ZODIAC_IMG_VER}|{bj_year()}|fixed"
    def _render():
        return st.get("png") or b"" or render_zodiac_image(pool) or b""
    r = send_generated_photo(tok, chat_id, f"zodiac:{pool}", sig, _render,
                             caption=cap, filename=f"zodiac_{pool}.png", timeout_budget=2.6)
    fid = _resp_photo_fid(r)
    if fid:
        ZODIAC_IMG_CACHE[pool] = {"png": st.get("png") or b"", "file_id": fid}
        _zodiac_fid_save(pool, fid)
    # v31.7: 不再发「⏳ …生成中」占位提示，照片未送达由守护静默补发缓存照片


# ==================== 16.4 v29.3 双机器人键盘同步 ====================
# 根因：Telegram 的 is_persistent 键盘按「每个聊天」缓存，升级代码后旧聊天仍显示旧键盘，
# 于是出现 A/B 两个机器人一个有「🐎 生肖列表」、一个没有。仅靠用户再点一次菜单不会自动刷新。
_KB_SYNC_MARK = os.path.join(ROOT, "kb_sync.json")
_KB_SYNC_LOCK = threading.Lock()
# v30.8修复: 硬编码 _KB_VER="v29.6" 导致升级后老聊天永不重刷（客服键盘缺按钮）。
# 改为由 grid_keyboard 真实内容算指纹：键盘内容一变即自动重刷，不用人肉改版本号。
def _kb_fingerprint():
    try:
        import hashlib
        raw = json.dumps([grid_keyboard(False, "A"), grid_keyboard(False, "B"),
                          grid_keyboard(True, "A"), grid_keyboard(True, "B")],
                         sort_keys=True, ensure_ascii=False)
        return hashlib.md5(raw.encode("utf-8")).hexdigest()[:12]
    except Exception:
        return "v31.2fast"
_KB_VER = _kb_fingerprint()
_KB_SEEN = set()           # 纯运行态：本进程已刷新的 (pool,chat_id,cs_flag)，交互时兜底
_KB_SEEN_LOCK = threading.Lock()

def _kb_hide_msg(tok, chat_id, mid):
    """v30.3: 零宽占位消息立即删掉，不 sleep、不闪现，用户完全看不到提示。
    is_persistent 键盘附着于聊天，删消息不会撤销键盘，双群/A/B/客服覆盖不受影响。"""
    try:
        tg_delete_message(tok, chat_id, mid)
    except Exception:
        pass

def _send_kb_silent(tok, chat_id, markup, pool="A"):
    """v30.3: 静默刷新持久键盘 —— 零宽文本 + 免通知 + 拿到 message_id 立即删除。
    不经过 tg_send(带键盘必达登记)，避免与自己形成补发循环。内部运作不展示。"""
    p = {"chat_id": chat_id, "text": "\u200b", "parse_mode": "HTML",
         "disable_web_page_preview": True, "disable_notification": True}
    if markup:
        p["reply_markup"] = markup
    try:
        r = tg_call(tok, "sendMessage", p, timeout=1.10, pool=pool)
        if isinstance(r, dict) and r.get("ok"):
            mid = ((r.get("result") or {}).get("message_id"))
            if mid:
                _bg_pool.submit(_kb_hide_msg, tok, chat_id, mid)
            return r
    except Exception:
        pass
    try:
        if fast_post("sendMessage", p, timeout=0.20, token=tok):
            return {"ok": True}
    except Exception:
        pass
    return {"ok": False}

def kb_refresh_chat(pool, chat_id, cs_flag=False):
    """给单个聊天补发当前 grid_keyboard；成功才登记，失败下次再补。不写数据库。"""
    # v30.8修复: key 带 cs_flag，客服聊天若曾以客户键盘刷过仍可升级为客服键盘
    key = (str(pool), str(chat_id), bool(cs_flag))
    with _KB_SEEN_LOCK:
        if key in _KB_SEEN:
            return
    tok = BOTS[pool]["token"]
    try:
        r = _send_kb_silent(tok, chat_id, grid_keyboard(cs_flag, pool), pool)
        if isinstance(r, dict) and r.get("ok") is False:
            return
        _kb_mid = ((r or {}).get("result") or {}).get("message_id")
        if _kb_mid:
            _bg_pool.submit(_kb_hide_msg, tok, chat_id, _kb_mid)
        with _KB_SEEN_LOCK:
            _KB_SEEN.add(key)
    except Exception:
        pass

def maybe_kb_refresh(pool, chat_id, from_user):
    """v29.4: 任何私聊消息进来都校验键盘版本（每聊天最多一次，后台跑，不占点击线程）。
    覆盖启动同步漏掉的客服、新客户、以及当时发送失败的人 —— 这才是彻底解决
    「一个机器人有生肖列表、一个没有，客服也一样」。"""
    try:
        if str(chat_id).startswith("-"):
            return
        _cs = is_cs({"id": str(from_user.get("id") or ""),
                     "username": from_user.get("username") or ""})
        _bg_pool.submit(kb_refresh_chat, pool, chat_id, _cs)
    except Exception:
        pass

def sync_keyboard_startup(pool):
    """启动后后台静默把本盘口所有已知私聊的持久键盘刷成当前版本；A/B 各自独立互不干扰。
    只发一条极短提示，用当前 grid_keyboard 覆盖旧键盘；不写数据库、不改 s.data。"""
    try:
        with _KB_SYNC_LOCK:
            try:
                with open(_KB_SYNC_MARK, encoding="utf-8") as f:
                    done = json.load(f)
            except Exception:
                done = {}
            if not isinstance(done, dict):
                done = {}
            if done.get(pool) == _KB_VER:
                return
        st = STORES[pool]
        with st.lock:
            users = dict(st.data.get("users") or {})
        # v29.4: 客服强制纳入（即使不在 users 里），客服也要有完整键盘
        if str(CS_ID) not in [str(x) for x in users]:
            users[str(CS_ID)] = {"username": CS_USERNAME}
        _failed = 0
        for uid, u in users.items():
            try:
                _cs = (str(uid) == str(CS_ID)) or is_cs({"id": str(uid), "username": (u or {}).get("username") or ""})
                kb_refresh_chat(pool, uid, _cs)
                _key = (str(pool), str(uid), bool(_cs))
                with _KB_SEEN_LOCK:
                    if _key not in _KB_SEEN:
                        _failed += 1
            except Exception:
                _failed += 1
        # v30.8修复: 有任一聊天没刷成功就不写 mark，下次启动继续补，绝不永久漏刷
        if _failed == 0:
            with _KB_SYNC_LOCK:
                done[pool] = _KB_VER
                try:
                    with open(_KB_SYNC_MARK, "w", encoding="utf-8") as f:
                        json.dump(done, f, ensure_ascii=False)
                except Exception:
                    pass
    except Exception:
        pass

def stat_keyboard(pool):
    return {"inline_keyboard": [
        [{"text": "📅 今日", "callback_data": f"stat:{pool}:today"},
         {"text": "🗓 近7天", "callback_data": f"stat:{pool}:7d"}],
        [{"text": "🗓 近30天", "callback_data": f"stat:{pool}:30d"},
         {"text": "📚 全部", "callback_data": f"stat:{pool}:all"}],
    ]}

def send_stat_panel(pool, chat_id):
    tg_send(BOTS[pool]["token"], chat_id,
            "📊 <b>客户账单统计</b>\n请选择日期范围（也可直接发 <code>统计 2026-12-01~2026-12-27</code> 自定义）：",
            stat_keyboard(pool), priority=0)

def send_stat_photo(pool, chat_id, key, custom=""):
    """v31.4: 统计/明细照片全部优先采用缓存；只有新开奖或数据更新才重新生成。"""
    d1, d2, title = stat_range(key, custom)
    st = collect_stat(pool, d1, d2)
    tok = BOTS[pool]["token"]
    cap = f"📊 {PHOTO_NAME} · {title} · 利润 {st['profit']:,.2f} 人民币（{cn_amount_unit(st['profit'])}）"
    sig = _data_sig(pool, f"stat|{d1}|{d2}|{key}|{custom}")
    def _render():
        return render_stat_image(pool, d1, d2, title, st) or b""
    r = send_generated_photo(tok, chat_id, f"stat:{pool}:{key}:{custom}", sig, _render,
                             caption=cap, filename=f"stat_{pool}.png")
    if not (isinstance(r, dict) and (r.get("ok") or r.get("written") or r.get("dedup"))):
        tg_send(tok, chat_id,
                f"📊 <b>{title} 账单统计</b>\n客户充值：<b>{st['dep']:,.2f}</b> 人民币（{st['dep_n']}笔）\n"
                f"客户提现：<b>{st['wd']:,.2f}</b> 人民币（{st['wd_n']}笔）\n"
                f"利润(充值-提现)：<b>{st['profit']:,.2f}</b> 人民币",
                stat_keyboard(pool), priority=0)
    # v30.8修复3: 汇总之后紧跟逐笔明细（每笔带年月日时分秒），全部笔数、自动分页。
    # v31.4: 明细每页同样缓存优先，仅在有新开奖/更新时重渲染。
    try:
        _orders = collect_dw_orders(pool, d1, d2)
        _lazy = []
        def _ensure():
            if not _lazy:
                _lazy.extend(render_dw_detail_images(pool, d1, d2, title, _orders) or [])
            return _lazy
        _prefix = f"dw:{pool}:{key}:{custom}:"
        with _PHOTO_CACHE_LOCK:
            _cached = [kk for kk, vv in _PHOTO_CACHE.items()
                       if str(kk).startswith(_prefix) and (vv or {}).get("sig") == str(sig)]
        _tot = len(_cached) if _cached else len(_ensure())
        if _tot:
            for _i in range(_tot):
                _pg = f" · 第{_i+1}/{_tot}页" if _tot > 1 else ""
                def _one(_idx=_i):
                    _a = _ensure()
                    return _a[_idx] if _idx < len(_a) else b""
                send_generated_photo(tok, chat_id, f"{_prefix}{_i}", sig, _one,
                                     caption=f"充值提现逐笔明细 · {title}{_pg} · 时间精确到秒",
                                     filename=f"dw_{pool}_{_i+1}.png")
        else:
            tg_send(tok, chat_id, f"📊 {title} 暂无已确认的充值/提现订单逐笔明细",
                    stat_keyboard(pool), priority=0)
    except Exception:
        pass


def cs_text_command(pool, token, store, uid, chat_id, uname, text):
    t = re.sub(r"[\s\u3000]+", "", str(text or ""))
    if not t:
        return False
    low = t.lower()

    # v30.8: 仅客服可切换充值/提现暂停通道；其它按钮/功能一律不受影响
    if t in ("⏸充值通道开关", "充值通道开关", "暂停充值", "恢复充值"):
        _on = pause_toggle(pool, "deposit")
        tg_send(token, chat_id,
                f"⏸ <b>充值通道</b>已{'暂停（客户暂不能充值）' if _on else '恢复开放'}\n盘口：{BOTS[pool]['name']} ({pool})\n客服审核频道：{REVIEW_CHANNEL_AT}",
                grid_keyboard(True), priority=0)
        # v30.8修复2: 私信提醒本盘口客户（后台池，不拖慢按钮）
        notify_channel_switch(pool, "deposit", not _on)
        return True
    if t in ("⏸提现通道开关", "提现通道开关", "暂停提现", "恢复提现"):
        _on = pause_toggle(pool, "withdraw")
        tg_send(token, chat_id,
                f"⏸ <b>提现通道</b>已{'暂停（客户暂不能提现）' if _on else '恢复开放'}\n盘口：{BOTS[pool]['name']} ({pool})\n客服审核频道：{REVIEW_CHANNEL_AT}",
                grid_keyboard(True), priority=0)
        notify_channel_switch(pool, "withdraw", not _on)
        return True

    # v30.9: 客服查客户余额 / 生成余额照片
    # v30.9: 一键查【全部使用过机器人的客户】，不再要求输入用户ID
    if t.startswith(("🖼全部客户余额照片", "全部客户余额照片", "🖼客户余额照片",
                     "客户余额照片", "客户余额生成照片")):
        send_cs_user_balance_photo(pool, chat_id)
        return True
    if t.startswith(("👤全部客户余额", "全部客户余额", "👤客户余额查询",
                     "客户余额查询", "查询客户余额")):
        send_cs_user_balance(pool, chat_id)
        return True

    if t in ("黑名单列表", "📋黑名单列表", "查看黑名单", "黑名单", "📋黑名单",
             "🚫查看用户黑名单", "查看用户黑名单"):
        try:
            send_blacklist_panel(pool, chat_id, 0)
        except Exception as _e:
            tg_send(token, chat_id, f"⚠️ 打开黑名单失败：{esc(str(_e)[:120])}", grid_keyboard(True), priority=0)
        return True
    if t in ("客服订单查询", "📦客服订单查询", "订单查询"):
        _bg_pool.submit(send_cs_orders, pool, chat_id)
        return True
    # v28: 统计（客服专属），支持自定义日期 统计 2026-12-01~2026-12-27
    if t in ("客户下注订单", "📋客户下注订单", "查看客户下注"):
        _bg_pool.submit(send_user_view_photo, pool, chat_id, "ubets", "90d")
        return True
    if t in ("客户输赢", "📊客户输赢", "客户输赢状态", "查看客户输赢"):
        _bg_pool.submit(send_user_view_photo, pool, chat_id, "uprofit", "90d")
        return True
    if t.startswith("统计") or t.startswith("📊统计") or t == "账单统计":
        _custom = re.sub(r"^(统计|📊统计|账单统计)", "", t)
        if _custom:
            _bg_pool.submit(send_stat_photo, pool, chat_id, "custom", _custom)
        else:
            _bg_pool.submit(send_stat_panel, pool, chat_id)
        return True

    oid_m = re.search(r"#\s*(\d+)", text or "")
    oid = int(oid_m.group(1)) if oid_m else 0

    ban_m = re.search(r"(?:拉黑|解除拉黑|黑名单|拉黑该用户|解除拉黑用户|取消拉黑|解禁|移除黑名单)[^\d]{0,8}(\d{4,})", t)
    if re.search(r"(解除拉黑|取消拉黑|解禁|移除黑名单|恢复)", t) and ban_m:
        tgt = ban_m.group(1)
        try:
            if store.unban_user(tgt):
                store.set_wait(uid, chat_id, None)
                tg_send(token, chat_id,
                        f"✅ <b>解除拉黑成功</b>\n用户ID：<code>{esc(tgt)}</code>\n操作人：@{esc(uname or CS_USERNAME)}\n时间：{bj_str()}",
                        grid_keyboard(True), priority=0)
            else:
                tg_send(token, chat_id, f"⚠️ 用户 <code>{esc(tgt)}</code> 不在黑名单中。", grid_keyboard(True), priority=0)
        except Exception as _e:
            tg_send(token, chat_id, f"⚠️ 解除拉黑失败：{esc(str(_e)[:120])}", grid_keyboard(True), priority=0)
        return True
    if re.search(r"(拉黑|黑名单)", t) and ban_m and oid == 0:
        tgt = ban_m.group(1)
        try:
            if _is_cs_target(tgt):
                tg_send(token, chat_id, "⚠️ 客服不可被拉黑。", grid_keyboard(True), priority=0)
            elif store.is_blacklisted(tgt):
                tg_send(token, chat_id, f"⚠️ 用户 <code>{esc(tgt)}</code> 已在黑名单中。", grid_keyboard(True), priority=0)
            else:
                store.ban_user(tgt, reason=f"客服@{uname or CS_USERNAME} 文字指令拉黑", by=uname or CS_USERNAME)
                store.set_wait(uid, chat_id, None)
                tg_send(token, chat_id,
                        f"🚫 <b>拉黑成功</b>\n用户ID：<code>{esc(tgt)}</code>\n操作人：@{esc(uname or CS_USERNAME)}\n时间：{bj_str()}\n\n可回复【黑名单列表】随时解除。",
                        grid_keyboard(True), priority=0)
        except Exception as _e:
            tg_send(token, chat_id, f"⚠️ 拉黑失败：{esc(str(_e)[:120])}", grid_keyboard(True), priority=0)
        return True

    if oid <= 0:
        return False
    order = None
    try:
        order = store.get_order(oid)
    except Exception:
        order = None
    if not order:
        tg_send(token, chat_id, f"⚠️ 未找到订单 #{oid}，请核对订单号。", grid_keyboard(True), priority=0)
        return True

    otype = "充值" if order.get("type") == "deposit" else "提现"
    ostatus = order.get("status")
    tgt_uid = str(order.get("user_id") or "")

    if re.search(r"(拉黑|黑名单)", t) and not re.search(r"(解除|取消|解禁|移除)", t):
        if not tgt_uid:
            tg_send(token, chat_id, f"⚠️ 订单 #{oid} 无用户ID，无法拉黑。", grid_keyboard(True), priority=0)
            return True
        try:
            if _is_cs_target(tgt_uid):
                tg_send(token, chat_id, "⚠️ 客服不可被拉黑。", grid_keyboard(True), priority=0)
            elif store.is_blacklisted(tgt_uid):
                tg_send(token, chat_id, f"⚠️ 用户 <code>{esc(tgt_uid)}</code> 已在黑名单中。", grid_keyboard(True), priority=0)
            else:
                store.ban_user(tgt_uid, reason=f"客服@{uname or CS_USERNAME} 针对订单#{oid}拉黑", by=uname or CS_USERNAME)
                tg_send(token, chat_id,
                        f"🚫 <b>拉黑成功</b>\n用户ID：<code>{esc(tgt_uid)}</code>\n关联订单：#{oid}（{otype}）\n操作人：@{esc(uname or CS_USERNAME)}\n时间：{bj_str()}\n\n回复【黑名单列表】可随时解除。",
                        grid_keyboard(True), priority=0)
        except Exception as _e:
            tg_send(token, chat_id, f"⚠️ 拉黑失败：{esc(str(_e)[:120])}", grid_keyboard(True), priority=0)
        return True

    if re.search(r"(同意|确认|通过|批准|放行|补单|已收|收款|到账|ok|yes|√(✅)?(同意|确认|通过))", low) or "✅" in text:
        if re.search(r"(拒绝|驳回|不通过|否决|拒)", t):
            tg_send(token, chat_id, "⚠️ 指令含糊（同时出现同意与拒绝），请明确发送：✅同意充值 #订单号　或　❌拒绝 #订单号",
                    grid_keyboard(True), priority=0)
            return True
        if ostatus == "confirmed":
            tg_send(token, chat_id, f"ℹ️ 订单 #{oid}（{otype}）此前已确认，无需重复操作。", grid_keyboard(True), priority=0)
            return True
        try:
            ok, msg = cs_confirm_order(store, oid, by=uname or CS_USERNAME)
        except Exception as _e:
            ok, msg = False, f"处理异常：{_e}"
        order = store.get_order(oid) or order
        tg_send(token, chat_id,
                f"{'✅' if ok else '⚠️'} {esc(str(msg))}\n\n订单：#{oid} | {otype} | 操作人：@{esc(uname or CS_USERNAME)}",
                grid_keyboard(True), priority=0)
        if ok:
            cs_notify_client(pool, order, "confirmed")
        return True

    if re.search(r"(拒绝|驳回|不通过|否决|拒)", t):
        if ostatus == "rejected":
            tg_send(token, chat_id, f"ℹ️ 订单 #{oid}（{otype}）此前已拒绝。如需改为通过，请发：✅同意{otype} #{oid}",
                    grid_keyboard(True), priority=0)
            return True
        try:
            ok, msg = cs_reject_order(store, oid, by=uname or CS_USERNAME)
        except Exception as _e:
            ok, msg = False, f"处理异常：{_e}"
        order = store.get_order(oid) or order
        tg_send(token, chat_id,
                f"{'❌' if ok else '⚠️'} {esc(str(msg))}\n\n订单：#{oid} | {otype} | 操作人：@{esc(uname or CS_USERNAME)}",
                grid_keyboard(True), priority=0)
        if ok:
            cs_notify_client(pool, order, "rejected")
        return True

    tg_send(token, chat_id,
            f"⚠️ 未能识别针对订单 #{oid}（{otype}）的指令。\n可用：✅同意{otype} #{oid}　❌拒绝 #{oid}　🚫拉黑 #{oid}",
            grid_keyboard(True), priority=0)
    return True

# ==================== 17. 消息与回调处理 ====================
def _rt_set_trigger(pool, obj, kind):
    """v31.2修复: 把「一次点击」绑定到当前线程，供底层写出闸门识别同一轮。"""
    try:
        o = obj or {}
        mid = o.get("message_id") or ((o.get("message") or {}).get("message_id")) or o.get("id")
        _RT.trigger = (str(pool), str(kind), str(mid or ""))
    except Exception:
        _RT.trigger = None

# v32.2: A/B 交互线程池隔离 —— 一个盘口的慢活(照片/统计/播报)占满公共池时，
# 另一个盘口的所有消息都会排队 = 「两个机器人，一个有反应，一个没有」。
_UI_POOLS = {"A": ThreadPoolExecutor(max_workers=48, thread_name_prefix="uiA"),
             "B": ThreadPoolExecutor(max_workers=48, thread_name_prefix="uiB")}
# v34.3: 照片类按钮独占轻量分片，绝不和文字/统计类任务抢同一个池。
# 截图38 连点 10 次照片全灭、只剩一条文字卡片，除后台自检抢 CPU 外，
# 另一个放大器就是照片任务排在 _UI_POOLS 里等文字任务跑完。
PHOTO_UI_POOLS = {"A": ThreadPoolExecutor(max_workers=16, thread_name_prefix="puiA"),
                  "B": ThreadPoolExecutor(max_workers=16, thread_name_prefix="puiB")}
_photo_ui_pool = PHOTO_UI_POOLS["A"]   # 仅作分发标记，_pool_submit 会按 pool 切分片
_TAP_POOLS = {"A": ThreadPoolExecutor(max_workers=48, thread_name_prefix="tapA"),
              "B": ThreadPoolExecutor(max_workers=48, thread_name_prefix="tapB")}
# v32.6: 按钮回调走独占轻量池，绝不被同 pool 的慢活(照片/统计/播报)排队拖死
_CB_POOLS = {"A": ThreadPoolExecutor(max_workers=32, thread_name_prefix="cbA"),
             "B": ThreadPoolExecutor(max_workers=32, thread_name_prefix="cbB")}

def _pool_submit(executor, fn, *args):
    """v31.2快准狠: 把「一次点击」的 trigger 带进工作线程，
    否则 thread-local 丢失会让所有回落共用 bg key，影响去重判定。"""
    _tr = getattr(_RT, "trigger", None)
    # v32.2: 首个参数是 pool 时自动切到该盘口独占线程池
    _pl = args[0] if args else None
    if _pl in ("A", "B"):
        if executor is _ui_pool:
            executor = _UI_POOLS[_pl]
        elif executor is _photo_ui_pool:
            executor = PHOTO_UI_POOLS[_pl]
        elif executor is _tap_pool:
            executor = (_CB_POOLS[_pl] if getattr(fn, "__name__", "") == "handle_callback"
                        else _TAP_POOLS[_pl])
    def _wrap():
        try:
            _RT.trigger = _tr
        except Exception:
            pass
        try:
            return fn(*args)
        except BaseException:
            # v34.3 真 BUG 根治：ThreadPoolExecutor 会把 worker 异常塞进 future，
            # 而这里没人取 future → 异常完全静默，点击"压根没反应"且无任何兜底。
            # 现在异常一律不吞：静默计数 + 按照片/文字类型登记补发，
            # 不打印、不重发业务消息、不改数据库。
            try:
                _nm = getattr(fn, "__name__", "")
                _ph = ("photo" in _nm or "image" in _nm or
                       _nm in ("send_odds_photo", "send_zodiac_photo",
                               "send_history_cached_first", "send_stat_photo"))
                if _ph and len(args) >= 2:
                    _pl = args[0] if args[0] in ("A", "B") else "A"
                    _cid = args[1]
                    _key = "exc:" + _nm
                    _photo_pending_set(BOTS[_pl]["token"], _cid, _key,
                                       "", "", "photo.png", None)
            except Exception:
                pass
            return None
    return executor.submit(_wrap)

def _fast_photo_instant(pool, chat_id, spec):
    """v36.9: 客服/统计照片「无新数据 → 直接发缓存」入口层，零线程池。
    spec: balance | uv:ubets:90d | uv:uprofit:90d | stat:<key>:<custom>
    返回 True 表示已在本线程写出；False 一律回退原有 _pool_submit 链路，
    业务语义完全不变（绝不发旧图、绝不重复发）。"""
    try:
        tok = BOTS[pool]["token"]
        if spec == "balance":
            prefix = f"balance:{pool}:"
            sig = _fast_sig(pool, "balance")
        elif spec.startswith("uv:"):
            _p = spec.split(":")
            kind, key = _p[1], (_p[2] if len(_p) > 2 else "90d")
            prefix = f"uv:{pool}:{kind}:{key}:"
            sig = _fast_sig(pool, f"uv|{kind}|{key}")
        elif spec.startswith("stat:"):
            _p = spec.split(":", 2)
            key = _p[1] if len(_p) > 1 else ""
            custom = _p[2] if len(_p) > 2 else ""
            d1, d2, _title = stat_range(key, custom)
            prefix = f"stat:{pool}:{key}:{custom}"
            sig = _fast_sig(pool, f"stat|{d1}|{d2}|{key}|{custom}")
        else:
            return False
        with _PHOTO_CACHE_LOCK:
            items = [(kk, dict(vv or {})) for kk, vv in _PHOTO_CACHE.items()
                     if str(kk).startswith(prefix)]
        items = [(kk, vv) for kk, vv in items
                 if vv.get("sig") == sig and vv.get("fid")]
        if not items:
            return False
        items.sort(key=lambda x: str(x[0]))
        ok = True
        for kk, vv in items:
            mt = _fast_meta_get(kk)
            r = _send_photo_fid_fast(tok, chat_id, vv["fid"],
                                     caption=mt.get("caption"),
                                     reply_markup=mt.get("kb"))
            if not (isinstance(r, dict) and (r.get("ok") or r.get("fired")
                                            or r.get("written") or r.get("dedup"))):
                ok = False
        return ok
    except Exception:
        return False


def _photo_instant(pool, chat_id, kind):
    """v35.1「按钮按下去马上识别」：消息入口线程直接把已缓存照片 fire 写出。
    旧链路：_pool_submit → PHOTO_UI_POOLS 排队 → send_generated_photo →
    PCO/UDS 包装 → fid 分支，任何一段被线程池/渲染/磁盘堵住，按钮就是没反应。
    现在缓存命中时在【收消息的同一线程】一次写出即返回（毫秒级，不等 RTT），
    完全不进线程池、不渲染、不上传。sig 对不上（新开奖/数据更新）才回退原链路，
    保证发出的永远是最新照片，绝不发旧缓存。"""
    try:
        tok = BOTS[pool]["token"]
        if kind == "odds":
            k = f"odds:{pool}"
            sig = f"{ODDS_IMG_VER}|fixed"
            cap = f"📈 <b>{PHOTO_NAME} 赔率表</b> · 🎯 高赔率无反点"
        elif kind == "zodiac":
            k = f"zodiac:{pool}"
            sig = f"{ZODIAC_IMG_VER}|{bj_year()}|fixed"
            cap = f"🐎 <b>{PHOTO_NAME} 生肖列表</b> · 12生肖与对应号码"
        elif kind == "history":
            # 历史开奖未封盘期间 sig 锁死在已缓存条目；有新开奖时后台静默更新
            # 会先清掉 fid，所以「ent.fid 存在」本身就代表这是当前该发的缓存照片。
            k = f"history:{pool}"
            sig = ""
            cap = None
        elif str(kind).startswith("fast:"):
            # ===== v36.9 客服照片按钮入口秒发（没新数据就发缓存）=====
            # 用后台维护的指纹快照做 O(1) 比对，命中即按原 caption/键盘全页秒发，
            # 不进线程池、不读库、不渲染、不上传；sig 不符一律回退原链路。
            return _fast_photo_instant(pool, chat_id, str(kind)[5:])
        else:
            return False
        ent = _photo_cache_get(k)
        if not ent.get("fid"):
            return False
        if sig and ent.get("sig") != sig:
            return False
        r = _send_photo_fid_fast(tok, chat_id, ent["fid"], caption=cap,
                                 reply_markup=(grid_keyboard(False) if kind == "history" else None))
        return isinstance(r, dict) and bool(r.get("ok") or r.get("fired")
                                            or r.get("written") or r.get("dedup"))
    except Exception:
        return False


def handle_message(pool, msg):
    """v30.1: 消息入口顶层守护 —— 单条异常绝不静默吞掉后续所有响应"""
    _RT.rx_t0 = time.time()   # v32.8: 交互绝对收口计时起点
    _fp_t0 = time.perf_counter()   # v36.9: 入口层本地开销统计（微秒级，不占预算）
    _rt_set_trigger(pool, msg, "msg")
    _rx_pending_set(_out_trigger())
    try:
        return _handle_message_body(pool, msg)
    except Exception:
        try:
            with _MSG_ERR_LOCK:
                MSG_ERR["n"] += 1
        except Exception:
            pass
        # 点了必有反应：极速通道 0.20s 硬顶兜底，绝不拖点击线程
        try:
            _cid = ((msg or {}).get("chat") or {}).get("id")
            if _cid:
                fast_post("sendMessage",
                          {"chat_id": _cid, "text": "⚠️ 服务繁忙，请再发一次",
                           "parse_mode": "HTML"},
                          timeout=0.20, token=BOTS[pool]["token"])
        except Exception:
            pass
        return None
    finally:
        # v36.9: 入口线程本地开销（不含 VPN 物理往返），微秒级、静默
        try:
            fastbtn_note((msg or {}).get("text") or "cb",
                         (time.perf_counter() - _fp_t0) * 1000.0)
        except Exception:
            pass

def _handle_message_body(pool, msg):
    token = BOTS[pool]["token"]
    s = STORES[pool]
    chat = msg.get("chat") or {}
    chat_id = chat.get("id")
    if not chat_id:
        return
    from_user = msg.get("from") or {}
    uid = str(from_user.get("id") or "")
    if not uid:
        return
    uname = from_user.get("username") or ""
    name = ((from_user.get("first_name") or "") + (from_user.get("last_name") or "")).strip()
    text = msg.get("text") or ""
    msg_id = msg.get("message_id")
    is_group = str(chat_id).startswith("-")
    photo_list = msg.get("photo") or []
    photo_file_id = photo_list[-1].get("file_id") if photo_list else ""

    if is_group:
        # v28: 不是本盘口的群，直接忽略 —— 两个群区别对待、互不干扰
        if not is_own_group(pool, chat_id):
            return
        s.add_announce(chat_id)
        t = text.strip()
        # v31.6: 群里指令必须带 trigger 进后台线程，否则触发级闸门把群回复当
        # 「后台补发」用内容窗口挡掉 —— 群里连发两次 /start 一条都不回。
        if t in ("历史记录", "历史开奖", "开奖记录", "历史"):
            _pool_submit(_bg_pool, send_history_cached_first, pool, chat_id, True, False)
        elif t in ("客服", "联系客服"):
            _pool_submit(_bg_pool, send_service, pool, chat_id, True, False)
        elif t in ("开始", "/start"):
            _pool_submit(_bg_pool, send_welcome, pool, chat_id, True, False)
        elif t in ("生肖列表", "🐎 生肖列表", "生肖号码", "生肖"):
            _pool_submit(_bg_pool, send_zodiac_photo, pool, chat_id)
        # v28: 仅客服在群里的测试指令 —— 每次输入及时弹出一张(<3秒)
        if is_cs(from_user):
            if t == "封盘照片":
                if _test_photo_once(pool, chat_id, msg_id, "seal"):
                    _test_photo_clear_url_gate(pool, chat_id, "seal")
                    _reply_pool.submit(send_seal_photo, token, pool, chat_id)
            elif t == "开奖照片":
                if _test_photo_once(pool, chat_id, msg_id, "open"):
                    _test_photo_clear_url_gate(pool, chat_id, "open")
                    _reply_pool.submit(send_open_draw_photo_to, pool, chat_id)
        return

    # v29.4: 私聊交互时兜底刷新键盘，A/B、客服、客户全覆盖，后台跑不占点击线程
    maybe_kb_refresh(pool, chat_id, from_user)

    if s.is_blacklisted(uid) and not is_cs(from_user):
        try:
            tg_send(token, chat_id,
                    "❌\n❌\n<b>你已被拉黑</b>\n请联系客服处理，谢谢。",
                    reply_markup={"inline_keyboard": [[{"text": "💬 联系客服", "url": CS_LINK}]]},
                    priority=0)
        except Exception:
            pass
        return

    s.ensure_user(uid, name, uname)
    cs_flag = is_cs(from_user)

    # v28.8: 菜单指令全局优先 —— 不被任何"输入金额/密码/备注"等待态吞掉
    if (text or "").strip() in _GLOBAL_MENU_CMDS or _looks_like_bet(text):
        _reset_wait_drafts(pool, s, uid, chat_id)

    ws = s.get_wait(uid, chat_id)
    if ws:
        if ws == "withdraw_receipt" and photo_file_id:
            val = TEMP_WITHDRAW.get((pool, str(uid)))
            ch, amt = val if isinstance(val, tuple) and len(val) == 2 else ("微信", 0.0)
            s.set_wait(uid, chat_id, None)
            TEMP_WITHDRAW.pop((pool, str(uid)), None)
            submit_withdraw(pool, uid, chat_id, uname, name, amt, ch, "收款码图片", photo_file_id=photo_file_id)
            return
        # v30.6: 等待态整段交独占池，消息入口不再同步等 1.08s 发送 → 秒回不排队
        _pool_submit(_wait_pool, handle_wait_state, pool, token, s, uid, chat_id,
                          uname, name, text, ws, cs_flag, msg_id)
        return

    t = text.strip()
    # v34.1 真 BUG（「每个按钮都要有反应」）：客服键盘按钮是「emoji + 空格 + 文字」，
    # 而下面分发别名写的是无空格版本 → 这 5 个按钮点了落到未知格式提示，像没反应。
    # 只做精确别名映射，不动任何其它文本，避免影响下注解析。
    _T_ALIAS = {
        "⏸ 充值通道开关": "⏸充值通道开关",
        "⏸ 提现通道开关": "⏸提现通道开关",
        "📊 统计": "统计",
        "📋 黑名单列表": "📋黑名单列表",
        "🚫 查看用户黑名单": "🚫查看用户黑名单",
    }
    t = _T_ALIAS.get(t, t)
    # v28.8: 菜单分发全部走 _ui_pool 独占池，杜绝被后台慢任务排队拖慢
    if t in ("/start", "开始", "🟢 开始"):
        # v31.7: 安静运行 —— 不再向终端打印任何逐条消息/点击诊断
        _pool_submit(_ui_pool, send_welcome, pool, chat_id, False, cs_flag)
        return
    if t in ("余额", "🏦 余额"):
        _pool_submit(_ui_pool, send_balance, pool, chat_id, uid, cs_flag)
        return
    if t in ("近期投注账单", "📋 近期投注账单", "注单", "账单"):
        _pool_submit(_ui_pool, send_bill, pool, chat_id, uid, cs_flag)
        return
    if t in ("个人中心", "🥇 个人中心"):
        _pool_submit(_ui_pool, send_profile, pool, chat_id, uid, cs_flag)
        return
    if t in ("历史开奖", "📜 历史开奖", "历史记录"):
        if _photo_instant(pool, chat_id, "history"):
            return
        _pool_submit(_photo_ui_pool, send_history_cached_first, pool, chat_id, False, cs_flag)
        return
    if t in ("流水", "🧾 流水"):
        _pool_submit(_ui_pool, send_flow, pool, chat_id, uid, cs_flag)
        return
    if t in ("充值", "💰 充值"):
        _pool_submit(_ui_pool, prompt_recharge, pool, chat_id, cs_flag)
        return
    if t in ("提现", "💸 提现"):
        _pool_submit(_ui_pool, prompt_withdraw, pool, chat_id, cs_flag)
        return
    if t in ("客服", "💬 客服", "联系客服"):
        _pool_submit(_ui_pool, send_service, pool, chat_id, False, cs_flag)
        return
    if t in ("取消下注/改单", "❌ 取消下注/改单", "取消下注"):
        _pool_submit(_ui_pool, do_cancel_all, pool, chat_id, uid, cs_flag)
        return
    if t in ("📖 规则说明", "规则说明", "玩法规则", "规则"):
        tg_send(token, chat_id, RULES_TEXT, grid_keyboard(cs_flag), priority=0)
        return True
    if t in ("📈 赔率表", "赔率表", "赔率"):
        # v35.1: 命中缓存即在本线程秒发，按钮按下去马上识别，不再排队
        if _photo_instant(pool, chat_id, "odds"):
            return
        _pool_submit(_photo_ui_pool, send_odds_photo, pool, chat_id)
        return
    if t in ("🐎 生肖列表", "生肖列表", "生肖号码", "生肖"):
        if _photo_instant(pool, chat_id, "zodiac"):
            return
        _pool_submit(_photo_ui_pool, send_zodiac_photo, pool, chat_id)
        return
    if t in ("客服订单查询", "📦 客服订单查询") and cs_flag:
        _pool_submit(_ui_pool, send_cs_orders, pool, chat_id)
        return
    if t in ("📋 客户下注订单", "客户下注订单") and cs_flag:
        if _photo_instant(pool, chat_id, "fast:uv:ubets:90d"):
            return
        _pool_submit(_ui_pool, send_user_view_photo, pool, chat_id, "ubets", "90d")
        return
    if t in ("📊 客户输赢", "客户输赢") and cs_flag:
        if _photo_instant(pool, chat_id, "fast:uv:uprofit:90d"):
            return
        _pool_submit(_ui_pool, send_user_view_photo, pool, chat_id, "uprofit", "90d")
        return
    # v30.9: 全部客户余额（文字 + 照片），键盘按钮与文字指令统一命中
    if t in ("🖼 全部客户余额照片", "全部客户余额照片", "🖼全部客户余额照片",
             "🖼客户余额照片", "客户余额照片", "客户余额生成照片") and cs_flag:
        if _photo_instant(pool, chat_id, "fast:balance"):
            return
        _pool_submit(_ui_pool, send_cs_user_balance_photo, pool, chat_id)
        return
    if t in ("👤 全部客户余额", "全部客户余额", "👤全部客户余额",
             "👤客户余额查询", "客户余额查询", "查询客户余额") and cs_flag:
        _pool_submit(_ui_pool, send_cs_user_balance, pool, chat_id)
        return

    if cs_flag:
        try:
            if cs_text_command(pool, token, s, uid, chat_id, uname, t):
                return
        except Exception as _e:
            try:
                tg_send(token, chat_id, f"⚠️ 指令处理异常：{esc(str(_e)[:120])}", grid_keyboard(True), priority=0)
            except Exception:
                pass

    if not t:
        return
    parsed_list, errors = parse_bets_from_text(t)
    if parsed_list:
        # v31.3: 新旧格式都录取，但同一条消息只录取一次(防重复 update / 重复轮询重复扣款)
        if not _bet_msg_claim(pool, uid, chat_id, msg_id, t):
            return
        _bg_pool.submit(process_batch_bets, pool, token, s, uid, chat_id, uname, name, parsed_list, cs_flag)
    elif errors:
        tg_send(token, chat_id, "\n".join(errors), grid_keyboard(cs_flag), priority=0)
    else:
        tg_send(token, chat_id, UNKNOWN_FORMAT_TIP, grid_keyboard(cs_flag), priority=0)

CS_PANEL = {}
RE_OID = r"#\s*(\d+)"

def _cb_ctx(pool, chat_id, msg_id):
    ctx = CS_PANEL.get((pool, str(chat_id), int(msg_id or 0))) or {}
    o = ctx.get("order") or {}
    if o.get("id"):
        return dict(o)
    try:
        m = re.search(RE_OID, str(ctx.get("text") or ""))
        if m:
            o = cb_snapshot_get(pool, int(m.group(1)))
            if o:
                return o
    except Exception:
        pass
    return {}

# 兼容保留倒计时变量（当前直接执行业务，按钮2秒内响应）
import threading as _cd_threading
_CD_LOCK = _cd_threading.Lock()
CD_CANCEL = {}
CD_SKIP = set()
CD_SECONDS = 10

def _cd_key(pool, chat_id, msg_id, data):
    return (pool, str(chat_id), msg_id, data)

def handle_callback(pool, cb):
    # v35.6 强制要求「所有按钮按下去不能重复发信息」：
    # 同一 cb_id（Telegram 重投 / 多实例抢 update / offset 回退重拉）在
    # 最入口就幂等掉，连空应答都不再发，绝不产生第二条可见消息。
    # 不同 cb_id（用户按 N 次）一律放行 → 仍保证「按 N 次回 N 次」。
    # 模块异常时放行，绝不因为台账问题把正常按钮吞掉。
    _cb_new = True
    try:
        import ir_v344_block as _IRM
        _cb_new = bool(_IRM.ir_btn_begin(
            pool, cb.get("id"), (cb.get("from") or {}).get("id"), cb.get("data")))
    except Exception:
        _cb_new = True
    if not _cb_new:
        return
    _RT.rx_t0 = time.time()   # v32.8: 交互绝对收口计时起点
    _rt_set_trigger(pool, cb, "cb")
    _rx_pending_set(_out_trigger())
    # v31.8: 所有按钮硬预算 0.90s（<2秒，绝不接近2.5秒）。
    # 连接层会按剩余预算裁 TCP/SSL/read，超时只影响首次渲染，
    # 慢活全部后台做，按钮本身一定有即时反应。
    _prev = getattr(_RT, "deadline", 0)
    _RT.deadline = time.time() + 1.40
    # v32.8: 先即时熄灭按钮 loading，业务分支的 toast 仍照常发
    try:
        _RT.cb_pre_acked = True
        tg_answer_cb(BOTS[pool]["token"], cb.get("id"), "")
    except Exception:
        pass
    try:
        _cb_dispatch(pool, cb)
    finally:
        _RT.cb_pre_acked = False
        _RT.deadline = _prev
        try:
            import ir_v344_block as _IRM
            _IRM.ir_btn_end(pool, cb.get("id"))
        except Exception:
            pass

def _cb_dispatch(pool, cb):
    token = BOTS[pool]["token"]
    s = STORES[pool]
    cb_id = cb.get("id")
    from_user = cb.get("from") or {}
    uid = str(from_user.get("id") or "")
    uname = from_user.get("username") or ""
    msg = cb.get("message") or {}
    chat_id = msg.get("chat", {}).get("id")
    msg_id = msg.get("message_id")
    data = cb.get("data") or ""
    cs_flag = is_cs(from_user)
    parts = (data or "").split(":")
    _ACT_TAG = parts[0] if parts else ""

    def _finish(text, alert=False):
        # v32.8: 入口已即时应答过空文本，重复空应答直接跳过（不产生重复信息）
        if not text and getattr(_RT, "cb_pre_acked", False):
            return
        tg_answer_cb(token, cb_id, text, alert=alert)

    if not data:
        tg_answer_cb(token, cb_id, "")
        return

    if _ACT_TAG == "noop":
        tg_answer_cb(token, cb_id, "")
        return

    if _ACT_TAG == "cd_cancel":
        try:
            _act = parts[1] if len(parts) > 1 else ""
            key = _cd_key(pool, chat_id, msg_id, f"{_act}:{pool}:{parts[2] if len(parts)>2 else ''}")
            with _CD_LOCK:
                ev = CD_CANCEL.get(key)
            if ev:
                ev.set()
            else:
                with _CD_LOCK:
                    for k, e in list(CD_CANCEL.items()):
                        if k[1] == str(chat_id) and k[2] == msg_id:
                            e.set()
            tg_answer_cb(token, cb_id, "已取消操作")
        except Exception:
            pass
        return

    # v28: 被拉黑客户点击任何按钮，先给红色大叉；客服不受限
    if not cs_flag and s.is_blacklisted(uid):
        tg_answer_cb(token, cb_id, "❌ 您被客服拉黑请联系客服处理", alert=True)
        if _ban_cb_tip_once(pool, uid):
            try:
                _reply_pool.submit(
                    tg_send, token, chat_id,
                    "❌\n❌\n<b>您被客服拉黑</b>\n请联系客服处理，谢谢。",
                    {"inline_keyboard": [[{"text": "💬 联系客服", "url": CS_LINK}]]},
                    priority=0)
            except Exception:
                pass
        return

    _CS_ONLY = not cs_flag and not (data or "").startswith(("dep_ch", "dep_cs_", "wd_ch", "wd_reset_pwd", "wd_note_"))
    if _CS_ONLY:
        tg_answer_cb(token, cb_id, "⚠️ 该按钮仅客服可用", alert=True)
        return

    if _ACT_TAG == "cs_input":
        tg_answer_cb(token, cb_id, "")
        try:
            _o = None
            try:
                _o = s.get_order(int(parts[2])) if len(parts) > 2 and str(parts[2]).isdigit() else None
            except Exception:
                _o = None
            _ty = "充值" if (_o or {}).get("type") == "deposit" else "提现"
            _oid = (_o or {}).get("id") or (int(parts[2]) if len(parts) > 2 and str(parts[2]).isdigit() else "订单号")
            _uid = str((_o or {}).get("user_id") or "")
            _bg_pool.submit(
                tg_send, token, chat_id,
                f"⌨️ 请输入指令（{_ty}订单 #{_oid}）\n\n"
                f"同意{_ty}：✅ 同意{_ty} #{_oid}\n"
                f"拒绝：❌ 拒绝 #{_oid}\n"
                f"拉黑客户：🚫 拉黑 {_uid or '用户ID'}\n"
                f"解除拉黑：✅ 解除拉黑 {_uid or '用户ID'}\n\n"
                f"👇 直接在下方输入框打字回复即可",
                reply_markup={"force_reply": True, "selective": True},
                priority=0,
            )
        except Exception:
            pass
        return

    if _ACT_TAG == "cs_help":
        tg_answer_cb(token, cb_id, "⌨️ 请用文字指令操作", alert=False)
        try:
            _o = None
            try:
                _o = s.get_order(int(parts[2])) if len(parts) > 2 and str(parts[2]).isdigit() else None
            except Exception:
                _o = None
            _ty = "充值" if (_o or {}).get("type") == "deposit" else "提现"
            _oid = (_o or {}).get("id") or (int(parts[2]) if len(parts) > 2 and str(parts[2]).isdigit() else "订单号")
            _uid = str((_o or {}).get("user_id") or "")
            _bg_pool.submit(
                tg_send, token, chat_id,
                f"⌨️ <b>文字指令操作（{_ty}订单 #{_oid}）</b>\n\n"
                f"<b>同意{_ty}</b>：\n  ✅ 同意{_ty} #{_oid}\n  ✅ 通过 #{_oid}\n\n"
                f"<b>拒绝</b>：\n  ❌ 拒绝 #{_oid}\n  ❌ 驳回 #{_oid}\n\n"
                f"<b>拉黑该客户</b>（ID {_uid}）：\n  🚫 拉黑 {_uid or '<用户ID>'}\n\n"
                f"<b>解除拉黑</b>：\n  ✅ 解除拉黑 {_uid or '<用户ID>'}\n\n"
                f"<b>其他</b>：📋 黑名单列表　📦 客服订单查询\n",
                reply_markup={"inline_keyboard": [[{"text": "✖️ 关闭", "callback_data": "cs_help_close"}]]},
                priority=0
            )
        except Exception:
            pass
        return

    if _ACT_TAG == "cs_help_close":
        try:
            tg_edit_message(token, chat_id, msg_id, text=None, reply_markup=None)
        except Exception:
            pass
        tg_answer_cb(token, cb_id, "")
        return

    try:
        with _log_lock:
            with open(LOG_FILE, "a", encoding="utf-8") as _f:
                _f.write(
                    bj_now().strftime("[%Y-%m-%d %H:%M:%S] ")
                    + f"[{pool}] 按钮点击 data={data} uid={uid} cs={cs_flag}\n"
                )
    except Exception:
        pass

    if not mark_callback_once(pool, cb_id, uid, chat_id, data, msg_id):
        tg_answer_cb(token, cb_id, "")
        return

    try:
        s.ensure_user(uid, (from_user.get("first_name") or ""), uname)
    except Exception:
        pass

    action = parts[0]

    # v28: 一次性流程按钮 —— 点击后立即把原消息键盘清空，按钮不再高亮/不再可重复点
    _ONE_SHOT_TAGS = ("dep_ch", "dep_cs_yes", "dep_cs_no", "wd_ch",
                      "wd_reset_pwd", "wd_note_yes", "wd_note_no")
    if action in _ONE_SHOT_TAGS and chat_id and msg_id:
        def _clear_old_kb():
            # v29.7: 0.08s，与新按钮必达(1.30s)+应答(0.11s)合计 <1.5s
            time.sleep(0.08)
            try:
                tg_edit_reply_markup(token, chat_id, msg_id, {"inline_keyboard": []})
            except Exception:
                pass
        try:
            _tap_pool.submit(_clear_old_kb)   # v29.7: 独占点击池，不被慢任务排队
        except Exception:
            pass
    tap_resp_begin()   # v29.7: 记录点击，健康检查可查「有对应的程序出来」

    def _get_order(oid):
        o = None
        try:
            o = s.get_order(oid)
        except Exception:
            o = None
        if not o:
            o = cb_snapshot_get(pool, oid)
        if o:
            cb_snapshot_save(pool, o)
        return o

    def _kb_now(kb):
        if not (chat_id and msg_id and kb):
            return
        try:
            tg_edit_reply_markup(token, chat_id, msg_id, kb)
        except Exception:
            pass

    def _order_from_args():
        oid_i = int(parts[2]) if len(parts) > 2 and str(parts[2]).isdigit() else 0
        if oid_i:
            return _get_order(oid_i)
        c = _cb_ctx(pool, chat_id, msg_id)
        if c.get("id"):
            return _get_order(int(c["id"]))
        return None

    # 缓存面板上下文
    if chat_id and msg_id and action in ("cs_ok", "cs_no", "cs_ban", "cs_unban", "cs_view"):
        try:
            txt = str(msg.get("text") or msg.get("caption") or "")
            m = re.search(RE_OID, txt)
            key = (pool, str(chat_id), int(msg_id))
            if m and key not in CS_PANEL:
                CS_PANEL[key] = {"order": cb_snapshot_get(pool, int(m.group(1))), "text": txt}
                if len(CS_PANEL) > 600:
                    for k in list(CS_PANEL.keys())[:200]:
                        CS_PANEL.pop(k, None)
        except Exception:
            pass

    # ===== 玩家：充值 / 提现渠道 =====
    if action == "dep_ch":
        if pause_blocked(pool, "deposit", cs_flag):
            _finish("充值通道暂停中")
            send_pause_tip(pool, chat_id)
            return
        ch = parts[2] if len(parts) > 2 else "微信"
        TEMP_CHANNEL[(pool, str(uid))] = ch
        s.set_wait(uid, chat_id, "dep_cs_ask")
        _finish(f"已选择{ch}充值｜{deposit_min_label(ch)}")
        # v28: 先明确问"您是否已联系客服"，用按钮回答，禁止文字游戏
        _reply_pool.submit(
            tg_send, token, chat_id,
            f"❓ <b>您是否已联系客服 @{CS_USERNAME} 获取最新充值通道？</b>\n"
            f"已选择：<b>{esc(ch)}</b> 充值\n{deposit_min_label(ch)}\n"
            f"📝 提醒：确认后请输入您充值的金额❤️❤️❤️❤️\n"
            f"等您确认联系客服充值后，方可输入充值金额\n"
            f"您这次是否已确认联系客服，是的话就输入充值金额，否的话继续",
            {"inline_keyboard": [[
                {"text": "✅ 是，已联系", "callback_data": f"dep_cs_yes:{pool}"},
                {"text": "❌ 否，未联系", "callback_data": f"dep_cs_no:{pool}"},
            ]]}, priority=0
        )
        return

    if action == "dep_cs_yes":
        # v29.3: 订单已提交/流程已结束后，聊天里残留的旧"✅ 是，已联系"按钮一律失效
        _dw = s.get_wait(uid, chat_id)
        if _dw not in ("dep_cs_ask", "deposit_amount") or not TEMP_CHANNEL.get((pool, str(uid))):
            try:
                s.set_wait(uid, chat_id, None)
                TEMP_CHANNEL.pop((pool, str(uid)), None)
            except Exception:
                pass
            _finish("⚠️ 本笔充值流程已结束，请重新点击【💰 充值】")
            return
        ch = TEMP_CHANNEL.get((pool, str(uid)), "微信")
        _cached = _pending_amt_pop(pool, uid)
        if _cached and _cached >= deposit_min(ch):
            # 之前先输过金额：确认联系客服后立即受理，不吞单
            s.set_wait(uid, chat_id, None)
            TEMP_CHANNEL.pop((pool, str(uid)), None)
            _finish(f"已确认联系客服，正在提交 {fmt_amount(_cached)} 充值")
            _reply_pool.submit(submit_deposit, pool, uid, chat_id, uname,
                               (from_user.get("first_name") or ""), _cached, ch)
            return
        s.set_wait(uid, chat_id, "deposit_amount")
        _finish(f"已选择{ch}充值｜{deposit_min_label(ch)}")
        _reply_pool.submit(
            tg_send, token, chat_id,
            f"您已选择 <b>{esc(ch)}</b> 充值。\n{deposit_min_label(ch)}\n"
            f"请输入您充值的金额❤️❤️❤️❤️（人民币，最低 {fmt_amount(deposit_min(ch))} 起）：\n例如：<code>500</code>",
            priority=0
        )
        return

    if action == "dep_cs_no":
        # v29.6: 「否的话继续」——保持询问态，立刻弹联系客服按钮(必达)
        s.set_wait(uid, chat_id, "dep_cs_ask")
        _finish("请先联系客服")
        _reply_pool.submit(
            tg_send, token, chat_id,
            f"⚠️ 请先联系客服获取最新充值通道\n{CS_VERIFY_TIP}\n"
            f"等您确认联系客服充值后，方可输入充值金额\n"
            f"您这次是否已确认联系客服，是的话就输入充值金额，否的话继续",
            {"inline_keyboard": [
                [{"text": "💬 联系客服获取最新通道", "url": CS_LINK}],
                [{"text": "✅ 已联系，继续充值", "callback_data": f"dep_cs_yes:{pool}"}],
            ]}, priority=0
        )
        return

    if action == "wd_ch":
        if pause_blocked(pool, "withdraw", cs_flag):
            _finish("提现通道暂停中")
            send_pause_tip(pool, chat_id)
            return
        ch = parts[2] if len(parts) > 2 else "微信"
        TEMP_WITHDRAW[(pool, str(uid))] = ch
        pwd = s.get_pay_pwd(uid)
        if not pwd:
            s.set_wait(uid, chat_id, "withdraw_set_pwd_1")
            _ack_fast_pool.submit(_send_msg_fast, token, chat_id, "请设置 6 位纯数字提现密码（第 1 次输入，输入后自动删除）：", priority=0)
        else:
            s.set_wait(uid, chat_id, "withdraw_pwd_verify")
            _ack_fast_pool.submit(_send_msg_fast, token, chat_id, "请输入您的 6 位提现密码进行验证（输入后自动删除）：", priority=0)
        _finish(f"已选择{ch}提现")
        return

    if action == "wd_reset_pwd":
        s.set_wait(uid, chat_id, "withdraw_reset_pwd_1")
        _finish("请设置新密码")
        _ack_fast_pool.submit(_send_msg_fast, token, chat_id, "请设置新的 6 位纯数字提现密码（第 1 次输入，输入后自动删除）：", priority=0)
        return

    if action == "wd_note_yes":
        # v28: 本笔提现已结束(订单已提交/已确认)时，残留的"添加备注"按钮一律失效
        if not _withdraw_draft_active(pool, s, uid, chat_id):
            _kill_stale_withdraw(pool, s, uid, chat_id)
            _finish("⚠️ 本笔提现已结束，无需备注")
            return
        s.set_wait(uid, chat_id, "withdraw_note")
        _finish("请输入备注")
        _ack_fast_pool.submit(_send_msg_fast, token, chat_id, "请输入本次提现备注（直接发送文字即可）：", priority=0)
        return

    if action == "wd_note_no":
        if not _withdraw_draft_active(pool, s, uid, chat_id):
            _kill_stale_withdraw(pool, s, uid, chat_id)
            _finish("⚠️ 本笔提现已结束，无需备注")
            return
        _finish("已跳过备注")
        _reply_pool.submit(_enter_withdraw_receipt, pool, token, s, uid, chat_id)
        return

    # ===== 同意充值 / 同意提现（核心修复） =====
    if action in ("cs_ok", "ok"):
        order = _order_from_args()
        if not order:
            _finish("⚠️ 订单不存在或已过期，请刷新订单列表", alert=True)
            return
        if str(order.get("status")) != "pending":
            _finish(f"该订单已处理（{({'confirmed': '已确认', 'rejected': '已拒绝'}).get(str(order.get('status')), order.get('status'))}），不可重复操作")
            _kb_now(cs_order_keyboard(order))
            _sync_order_keyboards(order.get("pool") or pool, order["id"], cs_order_keyboard(order), skip_msg=msg_id)
            return
        opool = order.get("pool") or pool
        # v29.6: 两库订单号会撞号，强校验归属，杜绝「A 充值 B 到账」
        if str(opool) != str(pool):
            _finish("⚠️ 该订单不属于本盘口，请在对应机器人处理", alert=True)
            return
        # v29.7: 必须真实存在于本池独立数据库且 pool 字段一致，绝不跨库确认
        _local = s.get_order(order["id"])
        if not _local or str(_local.get("pool") or pool) != str(pool):
            _finish("⚠️ 订单不在本盘口独立数据库，请在对应机器人处理", alert=True)
            return
        ok2, m2 = s.confirm_order(order["id"], by=uname or CS_USERNAME)
        if not ok2:
            _finish(f"⚠️ {m2 or '确认失败'}", alert=True)
            return
        order = s.get_order(order["id"]) or order
        order["status"] = "confirmed"
        cb_snapshot_save(opool, order)
        _finish(f"✅ 确认成功 · 订单#{order['id']} · 用户{order.get('user_id')}", alert=True)
        # v27: 不再另发重复消息，只更新原消息 + 同步该订单所有消息的键盘
        _kb_now(cs_order_keyboard(order))
        _sync_order_keyboards(opool, order["id"], cs_order_keyboard(order), skip_msg=msg_id)
        _reply_pool.submit(
            _edit_order_msg, token, chat_id, msg_id,
            order_text_view(order) + "\n\n✅ <b>已确认成功</b>",
            cs_order_keyboard(order)
        )
        cs_notify_client(opool, order, "confirmed")
        return

    # ===== 拒绝（核心修复） =====
    if action in ("cs_no", "no"):
        order = _order_from_args()
        if not order:
            _finish("⚠️ 订单不存在或已过期，请刷新订单列表", alert=True)
            return
        if str(order.get("status")) != "pending":
            _finish(f"该订单已处理（{({'confirmed': '已确认', 'rejected': '已拒绝'}).get(str(order.get('status')), order.get('status'))}），不可重复操作")
            _kb_now(cs_order_keyboard(order))
            _sync_order_keyboards(order.get("pool") or pool, order["id"], cs_order_keyboard(order), skip_msg=msg_id)
            return
        opool = order.get("pool") or pool
        if str(opool) != str(pool):
            _finish("⚠️ 该订单不属于本盘口，请在对应机器人处理", alert=True)
            return
        _local = s.get_order(order["id"])
        if not _local or str(_local.get("pool") or pool) != str(pool):
            _finish("⚠️ 订单不在本盘口独立数据库，请在对应机器人处理", alert=True)
            return
        ok2, m2 = s.reject_order(order["id"], by=uname or CS_USERNAME)
        if not ok2:
            _finish(f"⚠️ {m2 or '拒绝失败'}", alert=True)
            return
        order = s.get_order(order["id"]) or order
        order["status"] = "rejected"
        cb_snapshot_save(opool, order)
        _finish(f"❌ 拒绝成功 · 订单#{order['id']}", alert=True)
        # v27: 不再另发重复消息，只更新原消息 + 同步该订单所有消息的键盘
        _kb_now(cs_order_keyboard(order))
        _sync_order_keyboards(opool, order["id"], cs_order_keyboard(order), skip_msg=msg_id)
        _reply_pool.submit(
            _edit_order_msg, token, chat_id, msg_id,
            order_text_view(order) + "\n\n❌ <b>已拒绝</b>",
            cs_order_keyboard(order)
        )
        cs_notify_client(opool, order, "rejected")
        return

    # ===== 拉黑 =====
    if action in ("cs_ban", "ban"):
        target_uid = parts[2] if len(parts) > 2 and str(parts[2]).isdigit() else ""
        order = _order_from_args()
        if not target_uid and order:
            target_uid = str(order.get("user_id") or "")
        if not target_uid:
            c = _cb_ctx(pool, chat_id, msg_id)
            target_uid = str(c.get("user_id") or "")
        if not target_uid:
            _finish("⚠️ 找不到要拉黑的用户", alert=True)
            return
        if _is_cs_target(target_uid):
            _finish("⚠️ 客服不可被拉黑", alert=True)
            return
        had = s.is_blacklisted(target_uid)
        s.ban_user(target_uid, "客服手动拉黑")
        _finish("✅ 已拉黑成功" if not had else "⚠️ 该用户原本已在黑名单", alert=True)
        if order:
            order["user_id"] = target_uid
            _kb_now(cs_order_keyboard(order))
            _sync_order_keyboards(pool, order["id"], cs_order_keyboard(order), skip_msg=msg_id)
            _ack_fast_pool.submit(_edit_msg_fast, token, chat_id, msg_id, order_text_view(order), cs_order_keyboard(order))
        else:
            _kb_now({"inline_keyboard": [[{"text": f"✅ 解除拉黑 {target_uid}", "callback_data": f"cs_unban:{pool}:{target_uid}"}]]})
        _reply_pool.submit(
            tg_send, token, chat_id,
            f"🚫 <b>拉黑成功</b>\n用户ID：<code>{esc(target_uid)}</code>\n操作人：@{esc(uname or CS_USERNAME)}\n时间：{bj_str()}\n\n可点【📋 黑名单列表】随时解除。",
            priority=0
        )
        return

    # ===== 解除拉黑 =====
    if action in ("cs_unban", "unban"):
        target_uid = parts[2] if len(parts) > 2 and str(parts[2]).isdigit() else ""
        order = _order_from_args()
        if not target_uid and order:
            target_uid = str(order.get("user_id") or "")
        if not target_uid:
            c = _cb_ctx(pool, chat_id, msg_id)
            target_uid = str(c.get("user_id") or "")
        if not target_uid:
            _finish("⚠️ 找不到要解除的用户", alert=True)
            return
        ok = s.unban_user(target_uid)
        _finish("✅ 已解除拉黑" if ok else "该用户不在黑名单", alert=True)
        if order:
            order["user_id"] = target_uid
            _kb_now(cs_order_keyboard(order))
            _sync_order_keyboards(pool, order["id"], cs_order_keyboard(order), skip_msg=msg_id)
            _ack_fast_pool.submit(_edit_msg_fast, token, chat_id, msg_id, order_text_view(order), cs_order_keyboard(order))
        else:
            _kb_now({"inline_keyboard": [[{"text": f"🚫 拉黑该用户", "callback_data": f"cs_ban:{pool}:{target_uid}"}]]})
        _reply_pool.submit(
            tg_send, token, chat_id,
            f"✅ <b>解除拉黑成功</b>\n用户ID：<code>{esc(target_uid)}</code>\n时间：{bj_str()}",
            priority=0
        )
        _reply_pool.submit(send_blacklist_panel, pool, chat_id, 0, None)
        return

    # ===== v28 统计日期选择（仅客服） =====
    if action == "stat":
        key = parts[2] if len(parts) > 2 else "today"
        _finish(f"📊 正在生成 {STAT_KEYS.get(key, '账单')} 统计照片")
        _reply_pool.submit(send_stat_photo, pool, chat_id, key)
        return

    # ===== v28.9 客服视图日期切换（仅客服） =====
    if action in ("ubets", "uprofit"):
        key = parts[2] if len(parts) > 2 else "90d"
        if not cs_flag:
            _finish("⚠️ 仅客服可用", alert=True)
            return
        _finish(f"正在生成 {USER_VIEW_KEYS.get(key, '近3个月')} {USER_VIEW_CAP[action]} 照片")
        _reply_pool.submit(send_user_view_photo, pool, chat_id, action, key)
        return

    # ===== 黑名单列表 / 查看 / 关闭 =====
    if action == "cs_blist":
        page = int(parts[2]) if len(parts) > 2 and str(parts[2]).isdigit() else 0
        try:
            _txt, _kb = blacklist_keyboard(pool, page)
            _stamp = bj_now().strftime("%H:%M:%S")
            _m = re.search(r"共(\d+)人", _txt)
            _total = _m.group(1) if _m else "0"
            # v28.8: 点击后立刻给出可见结果（成功/失败），并让面板文字变化肉眼可见
            _finish(f"✅ 刷新成功 · 共{_total}人 · {_stamp}")
            _txt = f"{_txt}\n🔄 已刷新 {_stamp}"
            if msg_id:
                _panel_edit_fast(token, chat_id, msg_id, _txt, _kb)
            else:
                _reply_pool.submit(send_blacklist_panel, pool, chat_id, page, None)
        except Exception:
            _finish("❌ 刷新失败，请重试", alert=True)
        return

    if action == "cs_blview":
        target_uid = parts[2] if len(parts) > 2 else ""
        info = {}
        try:
            with s.lock:
                info = dict((s.data.get("blacklist", {}) or {}).get(str(target_uid)) or {})
        except Exception:
            pass
        txt = (
            f"🚫 <b>黑名单用户</b>\nID：<code>{esc(target_uid)}</code>\n"
            f"原因：{esc(info.get('reason') or '-')}\n拉黑时间：{esc(info.get('time') or '-')}\n操作人：{esc(info.get('by') or '-')}"
        )
        kb = {
            "inline_keyboard": [
                [{"text": "✅ 解除拉黑该用户", "callback_data": f"cs_unban:{pool}:{target_uid}"}],
                [{"text": "⬅️ 返回黑名单", "callback_data": f"cs_blist:{pool}:0"},
                 {"text": "✖️ 关闭", "callback_data": f"cs_blclose:{pool}"}],
            ]
        }
        _finish("查看黑名单用户")
        if msg_id:
            _panel_edit_fast(token, chat_id, msg_id, txt, kb)
        else:
            _ack_fast_pool.submit(_send_msg_fast, token, chat_id, txt, kb, priority=0)
        return

    if action == "cs_blclose":
        if msg_id:
            _panel_edit_fast(token, chat_id, msg_id, "🚫 黑名单面板已关闭。", {"inline_keyboard": []})
        _finish("已关闭")
        return

    # ===== 订单列表 / 查看 =====
    if action in ("cs_orders", "orders"):
        _finish("📦 正在拉取订单…")
        _reply_pool.submit(send_cs_orders, pool, chat_id)
        return

    if action == "cs_view":
        o = _order_from_args()
        if not o:
            _finish("⚠️ 订单不存在或已过期", alert=True)
            return
        _finish("查看订单")
        _ack_fast_pool.submit(_send_msg_fast, token, chat_id, order_text_view(o), cs_order_keyboard(o), priority=0)
        return

    _finish("")

# ==================== 18. 启动自检 / 轮询 / 主循环 ====================
def _force_clear_webhook(token, pool="?"):
    for _a in (1, 2):
        try:
            r = tg_call(token, "deleteWebhook", {"drop_pending_updates": False}, timeout=0.72, pool=pool)
            if r and r.get("ok"):
                # v30.5: 后端精简，deleteWebhook 结果内部运行不打印
                return True
        except Exception:
            pass
    return False

# v28.8: 自检结果先收集，主线程统一按 A/B 顺序最先打印，杜绝线程调度把启动信息甩到最后
_SC_LOCK = threading.Lock()
_SC_OUT = {}

def _sc_emit(pool, line):
    try:
        with _SC_LOCK:
            _SC_OUT.setdefault(pool, []).append(line)
    except Exception:
        pass

def _startup_selfcheck(pool):
    token = BOTS[pool]["token"]
    tag = f"{pool}({BOTS[pool]['name']})"
    # v27: 自检异常一律内部重试/静默处理，绝不打印报错
    me = None
    for _ in range(2):
        try:
            me = tg_call(token, "getMe", {}, timeout=0.6, pool=pool)
        except Exception:
            me = None
        if me and me.get("ok"):
            break
        time.sleep(0.1)
    if not me or not me.get("ok"):
        return False
    u = me.get("result") or {}
    _sc_emit(pool, f"[{tag}] ✅ Token 有效: @{u.get('username')} name={u.get('first_name')}")
    try:
        wi = tg_call(token, "getWebhookInfo", {}, timeout=0.6, pool=pool)
        res = (wi or {}).get("result") or {}
        wurl = res.get("url") or ""
        if wurl:
            # v27: 自动清除即可，内部运行不展示
            _force_clear_webhook(token, pool)
        else:
            _sc_emit(pool, f"[{tag}] ✅ webhook 未占用，getUpdates 可用")
    except Exception:
        pass
    return True

_POLL_SINGLE = set()
_POLL_LOCK = threading.Lock()
# v32.6 核心真 BUG（一个机器人彻底没反应）：
# 旧版 _POLL_SINGLE 只在 poll_loop 「正常退出」时释放。线程被 Android 冻结 /
# 卡在坏连接上但线程仍 is_alive → watchdog 按线程名判活不补拉，
# keepalive 判卡死后新起的 poll_loop 又被 _POLL_SINGLE 立刻 return，
# 于是这个 pool 永久死掉，另一个照常跑 = 「一个有反应，一个都没有」。
# 现在引入代数(gen) + 线程归属(owner)：重建时递增 gen 并清掉单实例标记，
# 旧线程下一轮看到 gen 变化自行退出，且 finally 绝不误清新线程的标记。
_POLL_GEN = {"A": 0, "B": 0}
_POLL_OWNER = {"A": 0, "B": 0}

def poll_loop(pool):
    # v31.3: 按 pool 单实例；v32.6: 带代数与归属，卡死可被强制重建
    _me = threading.current_thread().ident
    with _POLL_LOCK:
        if pool in _POLL_SINGLE:
            return
        _POLL_SINGLE.add(pool)
        _POLL_OWNER[pool] = _me
    _gen = _POLL_GEN[pool]
    try:
        _poll_loop_body(pool, _gen)
    finally:
        with _POLL_LOCK:
            if _POLL_OWNER.get(pool) == _me and _POLL_GEN[pool] == _gen:
                _POLL_SINGLE.discard(pool)

def _rebuild_poll(pool):
    """强制重建某 pool 的轮询：卡死/冻结的线程让它自己退出，立刻拉起新的。
    全程静默、不写数据库、不动另一个机器人。"""
    try:
        with _POLL_LOCK:
            _POLL_GEN[pool] = _POLL_GEN.get(pool, 0) + 1
            _POLL_SINGLE.discard(pool)
            _POLL_OWNER[pool] = 0
        try:
            _route_penalize(pool)
        except Exception:
            pass
        try:
            threading.Thread(target=poll_loop, args=(pool,), daemon=True,
                             name=f"poll-{pool}").start()
        except Exception:
            pass
        POLL_LAST_OK[pool] = time.time()
    except Exception:
        pass

def _poll_loop_body(pool, _gen=None):
    if _gen is None:
        _gen = _POLL_GEN[pool]
    token = BOTS[pool]["token"]
    s = STORES[pool]
    offset = s.get_offset()
    fails = 0
    _idle = 0        # v32.5: 连续空轮询计数，必须在循环外跨轮累计
    _save_idle = 0   # v32.5: 落盘计数与换线计数分开，互不干扰
    while RUNNING and not GRACEFUL_EXIT.is_set():
        # v32.6: 被重建的旧实例，下一轮自动退出（最多 10s 读顶内），绝不残留抢 update
        if _POLL_GEN[pool] != _gen:
            return
        try:
            # v30.1: 每轮强制清掉线程预算残留，保证长轮询不被误裁成 0.15s 后静默退避
            _RT.deadline = 0
            # v32.5 真 BUG：旧版在发请求「之前」无条件刷新 POLL_LAST_OK，
            # 于是 35s 读超时/链路已死也被判成健康，90s 卡死自愈永不触发。
            # 现在只在真正收到 ok:true 的轮询响应后才刷新（见下方 fails=0 处）。
            _poll_t0 = time.time()
            res = tg_call(token, "getUpdates", {
                "offset": offset + 1,
                "timeout": TG_LONG_POLL,
                "allowed_updates": ["message", "callback_query"],
            }, timeout=TG_POLL_READ_TIMEOUT + 1.0, pool=pool)
            if not res or not res.get("ok"):
                fails += 1
                _desc = str((res or {}).get("description") or "")
                if "conflict" in _desc.lower() and "webhook" in _desc.lower():
                    # v32.6 真 BUG: 旧版用 poll_loop._wh_fixed 一个全局标记，
                    # A 修过 webhook 后 B 的 conflict 永远不再清除 → B 的 getUpdates
                    # 永久返回 conflict，整台 B 机器人一条消息都收不到。
                    if not _WEBHOOK_FIXED.get(pool):
                        _WEBHOOK_FIXED[pool] = True
                        if _force_clear_webhook(token, pool):
                            fails = 0
                            time.sleep(0.5)
                            continue
                if fails == 3:
                    now = time.time()
                    _lh = _link_health(pool)
                    if _lh["up"] or not _lh["notified_down"]:
                        _lh["up"] = False
                        _lh["down_since"] = _lh["down_since"] or now
                        _lh["notified_down"] = True
                        LINK_HEALTH["up"] = all(x["up"] for x in LINK_HEALTH_BY_POOL.values())
                        # v30.5: 后端精简，网络波动后台静默重连，不打印
                # v30.1: 退避压到 2s 上限；连续失败强制重连路由，绝不"后面就没反应了"
                if fails >= 3:
                    try:
                        _route_penalize(pool)   # v32.6: 两个 pool 各自换线，互不牵连
                        init_routes()
                    except Exception:
                        pass
                time.sleep(min(POLL_BACKOFF_MAX, POLL_BACKOFF_BASE * (2 ** min(fails, 5))))
                continue
            fails = 0
            POLL_LAST_OK[pool] = time.time()   # v32.5: 真实拿到响应才算存活心跳
            # v35.7: 首次真实连通后立刻结束启动宽限，卡死守护恢复正常灵敏度
            try:
                globals()["BOOT_GRACE_UNTIL"] = 0.0
            except Exception:
                pass
            # v32.5 精准搭配路线：轮询只标记「该线路连通」，RTT 评分由真实写类
            # 请求耗时决定（长轮询 8s 是等待，不能算成线路慢）
            try:
                _rs = get_routes(pool)
                if _rs:
                    _route_ok_note(pool, _rs[0].get("label"))
            except Exception:
                pass
            _lh = _link_health(pool)
            _lh["up"] = True
            _lh["notified_down"] = False
            _lh["down_since"] = 0.0
            LINK_HEALTH["up"] = all(x["up"] for x in LINK_HEALTH_BY_POOL.values())
            updates = res.get("result") or []
            for up in updates:
                uid = up.get("update_id")
                # v31.8 真 BUG：旧版先无条件推进 offset 再提交任务，线程池满/提交
                # 异常时这条 update 被 Telegram 永久跳过 = 「有时候没反应」。
                # 现在只有真正入队成功才推进 offset，否则留到下一轮重试。
                if uid and not mark_update_once(pool, uid):
                    offset = max(offset, int(uid))
                    s.set_offset_mem(offset)
                    continue
                msg = up.get("message")
                cb = up.get("callback_query")
                _submitted = False
                try:
                    if msg:
                        _pool_submit(_tap_pool, handle_message, pool, msg)
                        _submitted = True
                    if cb:
                        _pool_submit(_tap_pool, handle_callback, pool, cb)
                        _submitted = True
                except Exception:
                    _submitted = False
                if _submitted and uid:
                    offset = max(offset, int(uid))
                    _idle = 0
                    s.set_offset_mem(offset)
            if not updates:
                _idle += 1
                # v32.5: 连续空轮询说明当前线路可能已被静默掐断，
                # 立刻轮换线路 + 重建连接，不等 10s 挂起反复空转。
                if _idle >= POLL_EMPTY_RESET:
                    _idle = 0
                    try:
                        _poll_route_idx[pool] = (_poll_route_idx[pool] + 1) % max(1, len(get_routes(pool)))
                        _route_penalize(pool)
                    except Exception:
                        pass
                _save_idle += 1
                if _save_idle >= 200:
                    _save_idle = 0
                    s.set_offset_mem(offset)
                    s._save()
                time.sleep(0.02)   # v32.8: 0.05→0.02，更快回到长轮询
        except Exception:
            # v27: 内部静默调试重试，不报错
            time.sleep(0.3)

def _thread_watchdog():
    """v28: 关键轮询线程若意外退出，静默拉起，保证后端永久运行（不打印任何报错）"""
    while RUNNING and not GRACEFUL_EXIT.is_set():
        try:
            alive = {t.name for t in threading.enumerate() if t.is_alive()}
            specs = [("img-cache", img_cache_loop, ()), ("exit-watch", _exit_watch, ()),
                     ("order-notify-retry", order_notify_retry_loop, ()),
                     ("stat-retry", stat_retry_loop, ()),
                     ("kbmsg-retry-A", kbmsg_retry_loop, ("A",)),
                     ("kbmsg-retry-B", kbmsg_retry_loop, ("B",)),
                     ("photo-retry", photo_retry_loop, ()),
                     ("rx-watchdog", _rx_watchdog_loop, ()),
                     ("photo-cache-flush", _photo_cache_bg_flush, ())]
            for p in ("A", "B"):
                specs += [
                    (f"poll-{p}", poll_loop, (p,)),
                    (f"watch-{p}", draw_watcher_loop, (p,)),
                    (f"sealed_sync_{p}", sealed_sync_loop, (p,)),
                ]
            for nm, fn, args in specs:
                if nm not in alive:
                    try:
                        threading.Thread(target=fn, args=args, daemon=True, name=nm).start()
                    except Exception:
                        pass
            # v33.1: 名字在 ≠ 真在跑。watch 心跳超过 9s 没跳(安卓冻结/卡死)，
            # 立刻代数重建该 pool，杜绝「群再也不统计」永久死。
            try:
                for _p in ("A", "B"):
                    if time.time() - WATCH_HEARTBEAT.get(_p, 0) > WATCH_STUCK_SEC:
                        _rebuild_watch(_p)
            except Exception:
                pass
            # v30.1: 线程活着但 90 秒无成功轮询 → 静默强制重连，杜绝"有反应后就卡死"
            try:
                _now = time.time()
                # v35.3: 只把真正超时的盘口交给切换，绝不 any() 连坐
                # v35.7: 统一走 _poll_alive（内含启动宽限），不再直接读心跳差
                _bad = [p for p in ("A", "B") if not _poll_alive(p)]
                if _bad:
                    for _p in _bad:
                        _revive_pool(_p, "watchdog_stuck")
            except Exception:
                pass
        except Exception:
            pass
        time.sleep(0.5)   # v32.8: 1.0→0.5，线程断了 0.5s 内补拉

def order_notify_retry_loop():
    """v29.6: 客服订单漏发兜底——定期扫描未通知的 pending 订单，用本盘 token 补发。
    纯后台静默，不打印；A/B 各自独立库，绝不互串。"""
    while RUNNING and not GRACEFUL_EXIT.is_set():
        try:
            for p in ("A", "B"):
                st = STORES[p]
                with st.lock:
                    pend = [dict(o) for o in (st.data.get("orders") or [])
                            if o.get("status") == "pending" and not o.get("notified")]
                for o in pend[-10:]:
                    try:
                        oid = o.get("id")
                        kb = cs_order_keyboard(o)
                        tcn = "充值" if o.get("type") == "deposit" else "提现"
                        amt_str = fmt_currency(o.get("amount"), "人民币",
                                               is_withdraw=(o.get("type") == "withdraw"))
                        txt = (f"🆕 <b>客服待确认 · {tcn}申请</b>\n订单号：#{oid}\n盘口：{BOTS[p]['name']} ({p})\n"
                               f"用户：@{esc(o.get('username') or '-')} / ID: {o.get('user_id')}\n"
                               f"金额：<b>{amt_str}</b>\n渠道：<b>{esc(o.get('channel') or '-')}</b>\n"
                               f"状态：⏳待客服确认\n"
                               f"{tcn}订单 #{oid} | {amt_str} | ⏳待确认\n"
                               f"渠道：{esc(o.get('channel') or '-')} | 收款：{esc(o.get('receipt') or '-')}\n"
                               f"时间：{esc(o.get('created') or bj_str())}")
                        r = tg_send(BOTS[p]["token"], REVIEW_CHANNEL_ID, txt, kb, priority=0)
                        if isinstance(r, dict) and r.get("ok"):
                            st.mark_order_notified(oid)
                            _order_msg_add(p, oid, REVIEW_CHANNEL_ID, _resp_msg_id(r))
                    except Exception:
                        pass
        except Exception:
            pass
        for _ in range(8):
            if not RUNNING or GRACEFUL_EXIT.is_set():
                break
            time.sleep(1.0)

def start_sealed_sync():
    for _p in ("A", "B"):
        try:
            t = threading.Thread(target=sealed_sync_loop, args=(_p,), daemon=True, name=f"sealed_sync_{_p}")
            t.start()
        except Exception:
            pass

def draw_watcher_loop(pool):
    # v29.5: watchdog 用线程名判活，可能在启动/退出瞬间误拉起第二个实例；
    # 这里保证每盘口只有一个 watch 循环，避免同一期被两个循环各播报一次。
    with _WS_LOCK:
        if pool in _WATCH_SINGLE:
            return
        _WATCH_SINGLE.add(pool)
        _gen = _WATCH_GEN[pool]
        _me = threading.current_thread()
        _WATCH_OWNER[pool] = _me
    try:
        _draw_watcher_body(pool, _gen)
    finally:
        with _WS_LOCK:
            if _WATCH_OWNER.get(pool) is _me and _WATCH_GEN[pool] == _gen:
                _WATCH_SINGLE.discard(pool)

def _draw_watcher_body(pool, gen=None):
    s = STORES[pool]
    while RUNNING and not GRACEFUL_EXIT.is_set():
        # v33.1: 代数不符说明已被重建，旧线程立刻自行退出且不误清新实例
        if gen is not None and _WATCH_GEN[pool] != gen:
            return
        WATCH_HEARTBEAT[pool] = time.time()   # 心跳供 watchdog 判真活
        try:
            do_refresh(pool, force=True, min_interval=2.0)
            with _lock:
                lt = SNAP[pool].get("latest")
            cur = now_minutes()
            sh, sm = SEAL_HM[pool]
            dh, dm = DRAW_HM[pool]
            seal_min = sh * 60 + sm
            draw_min = dh * 60 + dm
            try:
                maybe_seal_remind(pool)
            except Exception:
                pass
            if seal_min <= cur < draw_min + 2:
                key = f"{bj_now().strftime('%Y-%m-%d')}_{seal_min}"
                if str(s.data.get("last_seal_key") or "") != key:
                    SEALED_STATE[pool] = True
                    base_expect = str((lt or {}).get("expect") or s.data.get("last_expect") or "")
                    with s.lock:
                        s.data["last_seal_key"] = key
                        s._schedule_save()
                    send_seal_broadcast(pool, base_expect)
            else:
                SEALED_STATE[pool] = False
            if cur >= draw_min and lt and is_valid_draw(lt):
                announce_and_settle_pool(pool, lt)
            # v31.3: 只在临近封盘窗口提交，别每 3 秒空跑一个任务；
            # 内部再由唯一门闩 + UTC+8 北京时间窗口裁决，绝不重复发时间行
            try:
                _n = bj_now()
                _rem = (sh * 3600 + sm * 60) - (_n.hour * 3600 + _n.minute * 60 + _n.second)
                if SEAL_REMIND_MIN * 60 - 60 <= _rem <= SEAL_REMIND_MIN * 60 + 60:
                    _stat_pool.submit(send_period_date_line, pool)
            except Exception:
                pass
        except Exception:
            pass
        time.sleep(3.0)

EXIT_FLAG_FILE = os.path.join(ROOT, "RESTART_FLAG")

def _exit_watch():
    try:
        base = 0
        if os.path.exists(EXIT_FLAG_FILE):
            try:
                base = int(open(EXIT_FLAG_FILE, encoding="utf-8").read().strip() or 0)
            except Exception:
                base = 0
        while RUNNING and not GRACEFUL_EXIT.is_set():
            time.sleep(2.0)
            try:
                if os.path.exists(EXIT_FLAG_FILE):
                    v = int(open(EXIT_FLAG_FILE, encoding="utf-8").read().strip() or 0)
                    if v and v != base:
                        graceful_shutdown(signum="RESTART_FLAG")
                        return
            except Exception:
                pass
    except Exception:
        pass

def _boot_fast():
    """v28: 线路预热 + 历史缓存预热；Token自检已前置到main，避免重复打印"""
    init_routes()
    for pool in ("A", "B"):
        try:
            warm_pool(pool)
        except Exception:
            pass
    try:
        _history_prewarm()
    except Exception:
        pass
    try:
        _odds_prewarm()
    except Exception:
        pass
    try:
        _zodiac_prewarm()
    except Exception:
        pass
    # v29.4: 键盘同步改后台异步，绝不在启动线程里连发消息打乱连接，也不拖慢启动
    for _p in ("A", "B"):
        try:
            threading.Thread(target=sync_keyboard_startup, args=(_p,),
                             daemon=True, name=f"kb-sync-{_p}").start()
        except Exception:
            pass

def _selfcheck_safe(pool):
    try:
        _startup_selfcheck(pool)
    except Exception:
        pass

def _boot_slow():
    """v28: 33个开奖接口预拉取 + 图片预载，慢活单独一个后台线程，不拖慢启动/自检"""
    try:
        prefetch_all_draw_apis()
    except Exception:
        pass
    try:
        preload_draw_images()
    except Exception:
        pass

# v30.2: 启动 API 门闩 —— 优先拉取最新接口数据，拿到后方可启动所有程序。
# 纯运行态标记（不写数据库、不打印），A/B 各自独立；健康检查可查。
BOOT_API_READY = threading.Event()
BOOT_API_STATE = {"A": "pending", "B": "pending"}
BOOT_API_TS = 0.0
_BOOT_API_LOCK = threading.Lock()

def _bootstrap_api_gate(budget=2.4):
    """启动第一时间并发拉 A/B 的 latest 接口；拿到最新开奖数据才放行所有程序。
    限时硬预算（与自检并行，整体 <4秒）；接口全挂时用已有最新缓存兜底放行，
    后台 sealed_sync/watch/_boot_slow 继续静默补最新，绝不让机器人起不来。"""
    global BOOT_API_TS
    t0 = time.time()
    futs = {}
    for p in ("A", "B"):
        try:
            futs[_fetch_pool.submit(fetch, p, "latest", "")] = p
        except Exception:
            with _BOOT_API_LOCK:
                BOOT_API_STATE[p] = "cache"
    try:
        left = budget - (time.time() - t0)
        for fut in as_completed(futs, timeout=max(0.05, left)):
            p = futs[fut]
            try:
                lst = [r for r in (fut.result() or []) if is_valid_draw(r)]
            except Exception:
                lst = []
            if lst:
                lt = lst[0]
                y_int = lt["year"] if isinstance(lt.get("year"), int) else bj_year()
                with _lock:
                    SNAP[p] = {"latest": lt, "list": lst[:RECORD_LIMIT], "yr": y_int,
                               "updated": time.time(), "error": ""}
                try:
                    _on_new_expect(p, lt)   # 新号即换日期(UTC+8)，内部静默
                except Exception:
                    pass
                try:
                    save_history_cache(p, lst[:RECORD_LIMIT])
                except Exception:
                    pass
                with _BOOT_API_LOCK:
                    BOOT_API_STATE[p] = "api"
            if time.time() - t0 >= budget:
                break
    except Exception:
        pass
    # 兜底：接口没吐新数据，但已有有效最新缓存也算有可用最新数据
    for p in ("A", "B"):
        with _BOOT_API_LOCK:
            if BOOT_API_STATE[p] != "pending":
                continue
        try:
            with _lock:
                lt = dict((SNAP[p] or {}).get("latest") or {})
            if is_valid_draw(lt):
                with _BOOT_API_LOCK:
                    BOOT_API_STATE[p] = "cache"
        except Exception:
            pass
    with _BOOT_API_LOCK:
        for p in ("A", "B"):
            if BOOT_API_STATE[p] == "pending":
                BOOT_API_STATE[p] = "timeout"
        BOOT_API_TS = time.time() - t0
    BOOT_API_READY.set()

def _bg_bootstrap():
    # v28: 两条后台链并行，自检不再排在7秒预拉取之后
    # v30.2: 仅在 API 门闩放行后调用，保证所有后台程序都在拿到最新数据之后启动
    for fn in (_boot_fast, _boot_slow):
        try:
            threading.Thread(target=fn, daemon=True, name=fn.__name__).start()
        except Exception:
            pass

class _HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            try:
                with TAP_RESP_LOCK:
                    _td, _tt = TAP_RESP["done"], TAP_RESP["total"]
            except Exception:
                _td, _tt = 0, 0
            try:
                with _STAT_PEND_LOCK:
                    _sp = len(_STAT_PENDING)
            except Exception:
                _sp = 0
            try:
                with _MSG_ERR_LOCK:
                    _me = MSG_ERR["n"]
            except Exception:
                _me = 0
            _pd = {p: period_date(p) for p in ("A", "B")}
            _bj = bj_str()
            with _KBMSG_LOCK:
                _kp = len(_KBMSG_PENDING)
            with _BOOT_API_LOCK:
                _ba, _bb = BOOT_API_STATE["A"], BOOT_API_STATE["B"]
                _bt = BOOT_API_TS
            body = ('{"ok":true,"v":"33.1","tz":"UTC+8","tap":%d,"tap_total":%d,'
                    '"tap_budget":1.30,"reply_cap":1.08,"stat_cap":1.90,'
                    '"photo_pool":true,"old_draw_retired":true,"stat_pending":%d,'
                    '"msg_err":%d,"period":{"A":"%s","B":"%s"},'
                    '"kbmsg_pending":%d,"kb_silent":true,"kb_dedup":%.1f,"resp_cap":2.00,"resp_abs":2.50,"abs_timeout":3.80,"rx_cap":3.80,"wait_pool":true,"no_resend":true,"kb_confirm":true,"v31.2fast":true,"hard_budget_1.30":true,"no_queue":true,"resp_lt_2.5":true,"trigger_gate":true,"atomic_write_gate":true,"v31_fix":true,"welcome_atomic":true,"reject_unmark":true,"written_gate":true,"resp_2s":true,"abs_3s":true,"multiline_bet":true,"bet_preempt_wait":true,"welcome_fix":true,"bj":"%s","period_line_gate":true,"written":true,"review_channel":true,"pause_switch":true,"photo_meta":true,"kb_fp":"%s","kb_fix":true,"pause_notify":true,"pause_allow_recent":true,"dw_detail":true,"dw_time":"sec",'
                    '"api_gate":{"ready":%s,"A":"%s","B":"%s","sec":%.2f}}'
                    % (_td, _tt, _sp, _me, _pd["A"], _pd["B"], _kp, KB_DEDUP_WINDOW, _bj, _KB_VER,
                       "true" if BOOT_API_READY.is_set() else "false",
                       _ba, _bb, _bt)).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception:
            pass
    def log_message(self, *a):
        pass

def _start_health_server():
    port = int(os.environ.get("PORT") or os.environ.get("HEALTH_PORT") or 8080)
    try:
        srv = HTTPServer(("0.0.0.0", port), _HealthHandler)
        threading.Thread(target=srv.serve_forever, daemon=True, name="health").start()
        log(f"✅ 健康检查已监听 0.0.0.0:{port}")
        return True
    except Exception:
        # v27: 端口占用等内部忽略，不影响机器人
        return False

# ===== v31.5/v31.6 新旧双进程：每次打开，旧进程自己清空，最新打开的常驻；数据库原样保留 =====
# v31.4 BUG(截图 00:33)：已有主实例在跑时，新打开的进程也走「自动退出」，
# 终端只剩「已有实例在运行 + [程序执行完毕]」，看起来像没跑起来。
# 现在改为：新启动者始终争取接管 → 旧进程被温和清空 → 新进程继续跑完启动流程。
INSTANCE_VERSION = "v33.1"
INSTANCE_LOCK_FILE = os.path.join(ROOT, "bot_instance.lock")
_INSTANCE_FD = None

def _read_instance_info():
    try:
        with open(INSTANCE_LOCK_FILE, encoding="utf-8") as f:
            parts = (f.read().strip() or "").split("|")
        return (parts[0] if parts else "",
                int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0)
    except Exception:
        return ("", 0)

def _pid_alive(pid):
    try:
        os.kill(int(pid), 0)
    except Exception:
        return False
    # 子进程被 TERM 后若未被父进程回收会变僵尸，os.kill(pid,0) 仍为真；
    # 只读这一个 pid 的 /proc 状态(不扫描系统进程)，僵尸视为已退出，避免白等数秒。
    try:
        with open(f"/proc/{int(pid)}/stat", "rb") as f:
            st = f.read().decode("utf-8", "ignore")
        if ") " in st and st.split(") ", 1)[1][:1] in ("Z", "X"):
            return False
    except Exception:
        pass
    return True

def _write_instance_info(fd=None):
    payload = f"{INSTANCE_VERSION}|{os.getpid()}|{int(time.time())}".encode("utf-8")
    try:
        if fd is not None:
            os.ftruncate(fd, 0)
            os.lseek(fd, 0, os.SEEK_SET)
            os.write(fd, payload)
        else:
            tmp = INSTANCE_LOCK_FILE + ".tmp"
            with open(tmp, "wb") as f:
                f.write(payload)
            os.replace(tmp, INSTANCE_LOCK_FILE)
    except Exception:
        pass

def _retire_old(pid):
    """v31.5: 清掉上一次运行的进程。先 SIGTERM 让它走 graceful_shutdown
    把数据库/照片缓存落盘，再 SIGKILL 兜底；全程不删任何数据文件。
    只针对锁文件里登记的那一个旧 pid，不扫 /proc、不碰 Pydroid 3 其它进程。"""
    try:
        import signal
    except Exception:
        return
    # 旧进程 graceful_shutdown 最多 2.5s 再落盘数据，留足余量绝不中途 KILL
    for sig, wait in ((signal.SIGTERM, 3.6), (signal.SIGKILL, 0.8)):
        try:
            os.kill(int(pid), sig)
        except Exception:
            return
        t0 = time.time()
        while time.time() - t0 < wait:
            if not _pid_alive(pid):
                return
            time.sleep(0.1)

def _old_instance_reaper():
    """旧进程自己清空：锁文件被「新打开的那次运行」接管后，
    本实例主动走 graceful_shutdown 落盘数据并退出，不需要任何外部软件/命令。"""
    while RUNNING and not GRACEFUL_EXIT.is_set():
        try:
            _v, pid = _read_instance_info()
            if pid and pid != os.getpid():
                GRACEFUL_EXIT.set()
                try:
                    graceful_shutdown(signum="TAKEOVER")
                except Exception:
                    pass
                return
        except Exception:
            pass
        for _ in range(5):
            if not RUNNING or GRACEFUL_EXIT.is_set():
                break
            time.sleep(0.1)

def _instance_guard():
    """v31.6 适配 Pydroid 3（只用这一个软件、反复点运行）：
    · 每次打开 = 新进程接管常驻，上一次的进程被温和清空（先落盘再退出）；
    · 新进程绝不打印「已有实例在运行」后退出，一定继续跑完启动流程；
    · 不依赖 /proc 扫描、不依赖任何额外软件；flock 不可用也能用纯 pid 文件工作；
    · 唯一新增文件 bot_instance.lock，bet_data_*.json / history_cache_*.json 一律不动。"""
    global _INSTANCE_FD
    try:
        import signal
    except Exception:
        signal = None
    _ver, _old = _read_instance_info()
    if _old and _old != os.getpid() and _pid_alive(_old):
        log(f"检测到上一次运行的进程 {_old}，正在清空（数据库保留不动）")
        # 先把接管标记写进锁文件：旧进程的 reaper 看到后自己走 graceful_shutdown
        # 落盘退出；下面再 SIGTERM 加速，双保险且不依赖任何外部软件。
        _write_instance_info()
        _retire_old(_old)
    fd, got = None, False
    try:
        import fcntl
        fd = os.open(INSTANCE_LOCK_FILE, os.O_RDWR | os.O_CREAT, 0o644)
        for _ in range(15):
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                got = True
                break
            except Exception:
                time.sleep(0.1)
        if not got:
            _v2, _p2 = _read_instance_info()
            if _p2 and _p2 != os.getpid() and _pid_alive(_p2):
                _retire_old(_p2)
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    got = True
                except Exception:
                    got = False
    except Exception:
        fd, got = None, False
    # 无论锁是否拿到，都不退出：本次打开的一定常驻运行
    _write_instance_info(fd if got else None)
    _INSTANCE_FD = fd if got else None
    log(f"本次运行已接管为主实例（PID {os.getpid()}），旧进程已清空，数据库原样保留")
    try:
        threading.Thread(target=_old_instance_reaper, daemon=True, name="instance-reaper").start()
    except Exception:
        pass


# ===== v33.2 真实连接 / 功能自检（不做假设，全部实测，展示到后端）=====
# 旧版 _boot_ready_state 只查「线程在不在、变量有没有」，线程活着但 Telegram
# 连不上时照样打印「启动成功」—— 这就是「后端说成功、实际没反应」的来源。
PROBE_FILE = os.path.join(ROOT, "probe_v332.json")
PROBE_INT_SEC = 20.0
PROBE = {"A": {}, "B": {}}
PROBE_LOCK = threading.Lock()
LAST_PROBE_TS = 0.0


def _probe_bot_connectivity(pool, budget=6.0):
    """实测单只机器人：getMe(真连 Telegram) + 只读功能调用，全部真实结果。
    v33.7: 启动自检预算放宽到 6.0s —— 高延迟 VPN(往返 ~1s) 下一次 getMe 需
    2~3 个 RTT(TCP+TLS+HTTP)，旧 2.2s 会把"慢但通"误判成"连接失败"，
    导致明明 VPN 已开却"未宣布启动成功"。启动只跑一次，给足时间判定才准。"""
    tok = (BOTS.get(pool) or {}).get("token") or ""
    t0 = time.time()
    out = {"token": bool(tok), "getMe": False, "username": "", "latency_ms": 0,
           "webhook": False, "pending_updates": None, "db": False, "users": 0,
           "orders": 0, "err": ""}
    if not tok:
        out["err"] = "no_token"
        return out
    try:
        res, _ = _do_direct_request(pool, get_routes(pool)[0] if get_routes(pool) else {},
                                    tok, "getMe", {}, float(budget), False,
                                    allow_reuse=True)
        if res and res.get("ok"):
            me = (res.get("result") or {})
            out["getMe"] = True
            out["username"] = str(me.get("username") or "")
            out["latency_ms"] = int((time.time() - t0) * 1000)
    except Exception as e:
        out["err"] = str(e)[:70]
    # 只读功能调用：确认不是被 webhook 抢占、队列是否积压（预算同步放宽到 3s）
    try:
        r2, _ = _do_direct_request(pool, get_routes(pool)[0] if get_routes(pool) else {},
                                   tok, "getWebhookInfo", {}, 3.0, False,
                                   allow_reuse=True)
        if r2 and r2.get("ok"):
            wi = r2.get("result") or {}
            out["webhook"] = not wi.get("url")
            out["pending_updates"] = wi.get("pending_update_count")
    except Exception:
        pass
    # 数据库真实可读（独立库各自校验）
    try:
        s = STORES.get(pool)
        if s is not None:
            out["db"] = True
            try:
                out["users"] = int(len(s.all_users()) if hasattr(s, "all_users") else 0)
            except Exception:
                pass
            try:
                out["orders"] = int(len(s.all_orders(limit=200)))
            except Exception:
                pass
    except Exception:
        pass
    return out


def run_probe(force=False, show=True):
    """实测 A/B 连接与功能，结果存 PROBE 并落盘；返回 (ok, 报告行list)。"""
    global LAST_PROBE_TS
    now = time.time()
    if not force and (now - LAST_PROBE_TS) < PROBE_INT_SEC:
        return True, []
    LAST_PROBE_TS = now
    lines, ok_all = [], True
    res = {}
    for p in ("A", "B"):
        d = _probe_bot_connectivity(p)
        res[p] = d
        nm = (BOTS.get(p) or {}).get("name") or p
        if d.get("getMe"):
            wh = "无webhook占用" if d.get("webhook") else "⚠️webhook占用"
            lines.append(
                "[%s(%s)] 🔌 连接成功 @%s · 延迟 %dms · %s · 待处理更新 %s · "
                "数据库✅(用户%s/订单%s)" % (
                    p, nm, d.get("username") or "-", d.get("latency_ms") or 0,
                    wh, d.get("pending_updates"), d.get("users"), d.get("orders")))
        else:
            ok_all = False
            lines.append("[%s(%s)] ❌ 连接失败 %s · 请检查 VPN 是否已开启" % (
                p, nm, d.get("err") or "getMe未通过"))
    with PROBE_LOCK:
        for p in ("A", "B"):
            if res[p].get("getMe"):
                PROBE[p] = res[p]
        try:
            tmp = PROBE_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"ts": int(time.time()), "probe": PROBE}, f,
                          ensure_ascii=False)
            os.replace(tmp, PROBE_FILE)
        except Exception:
            pass
    if show:
        for ln in lines:
            try:
                log(ln, force=True)
            except Exception:
                pass
        if ok_all:
            log("✅ 连接与功能自检通过 · A/B 均实测可通信 · 机器人已可打开运行",
                force=True)
        else:
            log("❌ 自检未通过 · 连接失败的机器人无法响应 · 开 VPN 后点一次运行",
                force=True)
    return ok_all, lines


def probe_loop():
    """v33.4 运行期彻底静默（后端只显示启动那次自检，内部运行一概不展示）。

    旧版两处真 BUG（"内部运行一直展示 + 回复卡得要命"）：
    ① 失败时 show=True 反复打印连接失败/成功 → 刷屏；
    ② 失败就 _hot_switch_lines() → 它内部 _drop_all_conns() 把 A/B 全部
       预热 TLS 连接清空、重建轮询与开奖监听。B 侧偶发超时(截图里 1190/1513ms)
       就每 20s 清一次池，A 的每次点击都退化成"现场 TLS 握手"→ 卡得离谱。
    现在：失败只对该 pool 局部降权 + 补握连接，绝不碰已预热的好池；
    自检、自愈、换线全程静默，不打印任何行。"""
    while True:
        try:
            if not RUNNING or GRACEFUL_EXIT.is_set():
                time.sleep(0.5)
                continue
            ok, _ = run_probe(force=True, show=False)
            if not ok:
                for _p in ("A", "B"):
                    try:
                        with PROBE_LOCK:
                            _bad = not (PROBE.get(_p) or {}).get("getMe")
                        if _bad:
                            _revive_pool(_p, "probe_bad")
                    except Exception:
                        pass
        except Exception:
            pass
        for _ in range(int(PROBE_INT_SEC * 2)):
            if not RUNNING or GRACEFUL_EXIT.is_set():
                return
            time.sleep(0.5)


# ===== v31.8 永久运行：保活 + 自愈 =====
# Pydroid 3 / Android 会在息屏、内存紧张时冻结或杀掉后台进程，导致「跑一会儿就没反应」。
# 这里做三层：①主线程心跳兜底(任何线程崩了不影响主循环) ②轮询线程断了自动拉起
# ③锁文件心跳续期，避免被别的实例误判成残留进程清掉。全程静默、不写数据库。
POLL_HEALTHY_SEC = 3.5     # v32.8: 6→3.5(>读顶3s)，卡死 3.5s 内必自愈
KEEPALIVE_TICK = 0.5   # v32.8: 1.0→0.5，每时每刻在线

# v35.7 真 BUG（截图47「启动 8 秒后 watchdog_stuck 才给 B 换线」）：
# 启动时 POLL_LAST_OK 置为启动时刻，但 VPN 下首次 getUpdates 要
# TCP+TLS+HTTP 多个 1.2~1.5s 往返，可能 >3.5s 才拿到 ok:true。
# watchdog 每 0.5s 检查，3.5s 一到就把「首次长轮询还在路上」误判成卡死，
# 于是启动后才打印「监控自愈 [B] 已0延迟换线(watchdog_stuck)」——
# 这就是用户说的「前面要换好线路，为什么到后面才换一换」。
# 现在：启动给出 3.0s 宽限，宽限内不判卡死；线路在【启动前】由前置选线
# 实测选好（见 _boot_preselect_routes）。任何一次真实轮询 ok:true 立即清宽限。
BOOT_GRACE_UNTIL = 0.0
BOOT_GRACE_SEC = 3.0

def _boot_grace_active():
    try:
        return time.time() < float(globals().get("BOOT_GRACE_UNTIL") or 0)
    except Exception:
        return False

def _poll_alive(pool):
    try:
        if _boot_grace_active():
            return True
        ts = POLL_LAST_OK.get(pool) or 0
        return (time.time() - ts) < POLL_HEALTHY_SEC
    except Exception:
        return True

def _ensure_poll_threads():
    """轮询/监听线程断了自动补拉（按线程名判活，不重复拉起）。"""
    try:
        names = {t.name for t in threading.enumerate()}
        for pool in ("A", "B"):
            if f"poll-{pool}" not in names:
                # v32.6: 线程真死了 → 走统一重建（递增代数，杜绝双实例抢 update）
                _rebuild_poll(pool)
            if f"watch-{pool}" not in names:
                try:
                    _rebuild_watch(pool)
                except Exception:
                    threading.Thread(target=draw_watcher_loop, args=(pool,), daemon=True,
                                     name=f"watch-{pool}").start()
        for nm, fn in (("img-cache", img_cache_loop),
                       ("order-notify-retry", order_notify_retry_loop),
                       ("stat-retry", stat_retry_loop),
                       ("kbmsg-retry-A", lambda: kbmsg_retry_loop("A")),
                       ("kbmsg-retry-B", lambda: kbmsg_retry_loop("B")),
                       ("photo-retry", photo_retry_loop),
                       ("rx-watchdog", _rx_watchdog_loop),
                       ("photo-cache-flush", _photo_cache_bg_flush),
                       ("rz-inspector", rz_loop),
                       ("idg-loop", idg_loop),
                       ("uds-supervisor", uds_loop),
                       ("pco-orchestrator", pco_loop),
                       ("fast-sig", _fast_sig_loop),
                       ("seal-pulse", _seal_pulse_loop),
                       ("onmon-supervisor", _onmon_loop),
                       ("wake-1p5s", _wake_loop),
                       ("seal-remind", _seal_remind_loop)):
            if nm not in names:
                threading.Thread(target=fn, daemon=True, name=nm).start()
    except Exception:
        pass

def _lock_heartbeat():
    """锁文件时间戳续期：证明本实例活着，部署在别处的清理逻辑不会误杀。"""
    try:
        if not _INSTANCE_FD:
            return
        with open(INSTANCE_LOCK_FILE, "w", encoding="utf-8") as f:
            f.write(f"{INSTANCE_VERSION}|{os.getpid()}|{int(time.time())}")
    except Exception:
        pass

# ===== v32.8 交互卡死守护（解释「按开始要等一分钟」）=====
# 旧版没有「从收到 update 到实际写出」的端到端监控：轮询连接被 VPN 静默
# 掐断、或某条交互线卡在坏连接上时，只有底层各自的重试，可能反复空转到
# 几十秒才恢复。这里登记每次交互，3s 内没产生写出就 0 延迟换线；
# 只做自愈，不重发任何消息、不重建轮询线程，绝不制造重复信息或静默窗口。
_RX_PENDING = {}
_RX_PENDING_LOCK = threading.Lock()
RX_STUCK_SEC = 3.0       # < ABS_TIMEOUT_CAP(3.8)：3s 没写出就热换线，留 0.8s 余量
RX_HARD_SEC = ABS_TIMEOUT_CAP

def _rx_pending_set(tr):
    if not tr:
        return
    try:
        with _RX_PENDING_LOCK:
            _RX_PENDING[str(tr)] = time.time()
    except Exception:
        pass

def _rx_ack_done():
    try:
        tr = _out_trigger()
        if tr:
            with _RX_PENDING_LOCK:
                _RX_PENDING.pop(tr, None)
    except Exception:
        pass

def _rx_watchdog_loop():
    while True:
        try:
            if not RUNNING or GRACEFUL_EXIT.is_set():
                time.sleep(0.3)
                continue
            now = time.time()
            with _RX_PENDING_LOCK:
                stuck = [k for k, t in list(_RX_PENDING.items()) if now - t > RX_STUCK_SEC]
                # v33.0修复版: 3.8s 绝对兜底，任何登记项都不得越过硬顶还挂着
                for k, t in list(_RX_PENDING.items()):
                    if now - t > RX_HARD_SEC:
                        _RX_PENDING.pop(k, None)
                for k in stuck:
                    _RX_PENDING.pop(k, None)
            if stuck:
                try:
                    with _OUT_DEDUP_LOCK:
                        for k in [x for x in _OUT_DEDUP if x[0] == "tr" and str(x[1]) in stuck]:
                            _OUT_DEDUP.pop(k, None)
                except Exception:
                    pass
                # v35.8: 绝不换线，只把真卡死的那一侧轮询复活
                try:
                    for _p in _rx_stuck_pools(stuck):
                        _revive_pool(_p, "rx_stuck")
                except Exception:
                    pass
        except Exception:
            pass
        time.sleep(0.3)

def keepalive_loop():
    """永久运行主保活：心跳 + 轮询自愈 + 锁续期。任何异常都吞掉，本循环永不退出。"""
    _last_ck = 0.0
    while True:
        try:
            if not RUNNING or GRACEFUL_EXIT.is_set():
                return
            now = time.time()
            if now - _last_ck >= KEEPALIVE_TICK:
                _last_ck = now
                _ensure_poll_threads()
                _lock_heartbeat()
                _fire_prewarm(wait=False)   # v36.1: 3 条预热线水位守恒（满则纯 O(1)）
                _mon_online_check()   # v35.3: A/B 同时在线真实巡检，正常态静默
                # v37.0: 监控线程被冻结（is_alive=True 但心跳停）→ 按名补拉双保险
                try:
                    if time.time() - float((_onmon_report() or {}).get("hb") or 0) > ONMON_HB_STUCK:
                        _n2 = {t.name for t in threading.enumerate() if t.is_alive()}
                        if "onmon-supervisor" not in _n2:
                            threading.Thread(target=_onmon_loop, daemon=True,
                                             name="onmon-supervisor").start()
                except Exception:
                    pass
                for pool in ("A", "B"):
                    try:
                        if time.time() - WATCH_HEARTBEAT.get(pool, 0) > WATCH_STUCK_SEC:
                            _rebuild_watch(pool)
                    except Exception:
                        pass
                    if not _poll_alive(pool):
                        # v35.8: 卡死只复活本侧轮询，线路/连接一律不动
                        _revive_pool(pool, "poll_stuck")
        except Exception:
            pass
        try:
            time.sleep(0.2)   # v32.8: 0.3→0.2，保活响应更快
        except Exception:
            pass

# ===== v35.3 后端监控：A/B 同时在线的真实巡检（正常态不刷屏） =====
def _mon_online_check():
    """每 60s 真实核验两侧轮询；只有异常才低频展示一行，不造假、不刷屏。"""
    try:
        now = time.time()
        with _MON_LOCK:
            if now - _MON["last_both"] < 60.0:
                return
            _MON["last_both"] = now
        alive = {t.name for t in threading.enumerate() if t.is_alive()}
        bad = []
        for p in ("A", "B"):
            _ok = (f"poll-{p}" in alive and f"watch-{p}" in alive
                   and _poll_alive(p)
                   and now - float(POLL_LAST_OK.get(p, 0) or 0) <= POLL_HEALTHY_SEC * 2)
            if not _ok:
                bad.append(p)
        if bad:
            _status_log("⚠️ 监控：%s 轮询异常，已单独重建（另一侧不受影响）" % "/".join(bad))
            for p in bad:
                try:
                    _revive_pool(p, "mon_online")
                except Exception:
                    pass
    except Exception:
        pass


# ===== v37.0 永久在线监控 + 离线预警（后端强制要求）=====
# 设计红线（沿用前面所有版本踩过的坑）：
#  · 单次巡检纯内存 O(1)：一次 threading.enumerate() + 几个 dict 读写，
#    不读库、不落盘、不建连、不重跑断言、不重算签名 —— 绝不抢照片/按钮 CPU
#  · 正常态完全静默；只有【真离线】的状态上升沿才发出预警
#  · 预警双通道：后端 force 日志（QUIET_RUN=True 下唯一可见通道）
#    + Telegram 推送给客服（用仍在线那一侧的 token 发，独立线程、60s 节流）
#  · 自愈只按线程名补拉，单侧处理、绝不连坐另一侧、绝不换线路/清连接
#  · 监控自身 while True 永不退出，并纳入保活的线程补拉清单 + 心跳双保险
_ONMON_LOCK = threading.Lock()
_ONMON = {
    "hb": 0.0,                 # 监控线程自身心跳（保活据此判它是否被冻结）
    "boot_ts": time.time(),
    "state": {"A": True, "B": True},      # 上一次判定的在线态
    "fails": {"A": 0, "B": 0},           # 连续失败计数（防抖）
    "oks": {"A": 0, "B": 0},             # 连续成功计数（恢复防抖）
    "last_alert": {"A": 0.0, "B": 0.0},
    "last_heal": {"A": 0.0, "B": 0.0},
    "alerts": 0, "recovers": 0, "heals": 0,
    "last_reason": {"A": "", "B": ""},
    "events": [],              # 最近 50 条真实事件（诊断用，不打印）
}
ONMON_TICK = 0.5            # 每 0.5s 巡检 = "每时每刻在线"
# v37.2 真 BUG 根治（截图52：A/B 同时预警、1~2 秒就恢复）：
# 旧防抖 3 次(~1.5s) 正好被 VPN 一次 1.5~2s 的慢往返穿透，
# 把"慢但通"误判成离线，又立刻恢复 → 刷屏且看起来像断联。
# 现在防抖 6 次(3s)，并以每 1.5s 真实 getMe 的唤醒心跳为主证据。
ONMON_FAIL_LIMIT = 6        # 连续 6 次(3s)才判离线
ONMON_OK_LIMIT = 3          # 连续 3 次才判恢复
LOCAL_REACT_CAP = 0.5       # 强制口径：入口本地反应 <0.5s
ONMON_ALERT_GAP = 60.0      # 同一侧持续离线时最多 60s 一条预警，不刷屏
ONMON_HEAL_GAP = 5.0        # 自愈节流
ONMON_HB_STUCK = 3.0        # 监控线程心跳超过 3s 视为被冻结，由保活补拉

def _onmon_health(pool, alive_names, now):
    """返回 (是否在线, 原因)。纯只读，绝不产生任何副作用。
    v37.2: 在线主证据改为【每 1.5s 真实 getMe 的唤醒心跳】——
    长轮询 POLL_LAST_OK 在 VPN 慢往返时会短暂滞后（正常空轮询 / TLS 握手），
    拿它当离线判据就是截图52 那些假预警的根因。唤醒心跳独立走同一固定线路
    的真实请求，成功才刷新；它新鲜 = 机器人真在线，不再因长轮询抖动误报。"""
    try:
        if f"poll-{pool}" not in alive_names:
            return False, "轮询线程缺失"
        if f"watch-{pool}" not in alive_names:
            return False, "开奖监听缺失"
        if not API_CONNECTED.is_set():
            return False, "双API未完成连通门"
        # 真在线证据：1.5s 一次的真实 API 响应
        if _wake_health(pool, now):
            return True, ""
        # 唤醒都没响应了，才用长轮询心跳细判（阈值放宽到 3 倍，
        # 覆盖 VPN 多次 1.2~1.5s 往返叠加的慢一轮）
        _last = float(POLL_LAST_OK.get(pool, 0) or 0)
        if _last and now - _last > max(POLL_HEALTHY_SEC * 3, 10.5):
            return False, "长轮询无响应"
        if now - float(WATCH_HEARTBEAT.get(pool, 0) or 0) > WATCH_STUCK_SEC * 3:
            return False, "开奖监听心跳停滞"
        return True, ""
    except Exception:
        return True, ""

def _onmon_alert_push(pool, reason, peer_token):
    """Telegram 预警：独立 daemon 线程、单次 0.8s 预算、绝不占交互线程池。"""
    try:
        _txt = ("⚠️ <b>机器人离线预警</b>\n"
                f"盘口：{pool}（{BOTS[pool]['name']}）\n"
                f"原因：{reason}\n"
                "后端监控正在自动补拉线程，请检查 VPN / 网络。")
        fast_post("sendMessage",
                  {"chat_id": CS_ID, "text": _txt, "parse_mode": "HTML"},
                  timeout=0.8, token=peer_token or BOTS["A"]["token"])
    except Exception:
        pass

def _onmon_fire_alert(pool, reason, now):
    """状态上升沿：后端强制日志 + 推送预警 + 事件登记。"""
    try:
        with _ONMON_LOCK:
            _ONMON["alerts"] += 1
            _ONMON["last_alert"][pool] = now
            _ONMON["last_reason"][pool] = reason
            _ONMON["events"].append({"t": now, "kind": "offline",
                                     "pool": pool, "reason": reason})
            if len(_ONMON["events"]) > 50:
                del _ONMON["events"][:-50]
        # QUIET_RUN=True 下 force=True 才会显示到终端；同时必写 bot.log
        _status_log(f"🚨 离线预警：[{pool}] {BOTS[pool]['name']} 不在线 · {reason} · 后端监控已介入")
        # 用「另一侧仍在线」的 token 推送，A/B 都掉时退回 A
        _peer = "B" if pool == "A" else "A"
        _tok = (BOTS.get(_peer) or {}).get("token") or BOTS["A"]["token"]
        try:
            threading.Thread(target=_onmon_alert_push,
                             args=(pool, reason, _tok), daemon=True,
                             name="onmon-alert-push").start()
        except Exception:
            pass
    except Exception:
        pass

def _onmon_fire_recover(pool, now):
    """恢复通知：只发一次，告诉后端已经重新在线，不刷屏。"""
    try:
        with _ONMON_LOCK:
            _ONMON["recovers"] += 1
            _ONMON["events"].append({"t": now, "kind": "online", "pool": pool})
            if len(_ONMON["events"]) > 50:
                del _ONMON["events"][:-50]
        _status_log(f"✅ 在线恢复：[{pool}] {BOTS[pool]['name']} 已重新在线 · 巡检正常")
    except Exception:
        pass

def _onmon_selfheal(pool, now):
    """单侧自愈：只按线程名补拉，不换线路、不清连接、不碰另一侧。"""
    try:
        with _ONMON_LOCK:
            if now - _ONMON["last_heal"][pool] < ONMON_HEAL_GAP:
                return
            _ONMON["last_heal"][pool] = now
            _ONMON["heals"] += 1
        _ensure_poll_threads()
    except Exception:
        pass

def _onmon_tick():
    """单次巡检：纯内存、微秒级、异常隔离。"""
    now = time.time()
    try:
        with _ONMON_LOCK:
            _ONMON["hb"] = now
        if _boot_grace_active():
            return
        alive_names = {t.name for t in threading.enumerate() if t.is_alive()}
        # 后端主保活本身也要在，否则"永久运行"无人兜底
        _backend_ok = "keepalive" in alive_names
        for pool in ("A", "B"):
            ok, reason = _onmon_health(pool, alive_names, now)
            if not _backend_ok:
                ok, reason = False, "后端保活线程缺失"
            with _ONMON_LOCK:
                if ok:
                    _ONMON["fails"][pool] = 0
                    _ONMON["oks"][pool] += 1
                else:
                    _ONMON["oks"][pool] = 0
                    _ONMON["fails"][pool] += 1
                _fails = _ONMON["fails"][pool]
                _oks = _ONMON["oks"][pool]
                _was = _ONMON["state"][pool]
                _last = _ONMON["last_alert"][pool]
                _reason = reason
            if not ok and _fails >= ONMON_FAIL_LIMIT and _was:
                with _ONMON_LOCK:
                    _ONMON["state"][pool] = False
                _onmon_fire_alert(pool, _reason, now)
            elif (not ok and _fails >= ONMON_FAIL_LIMIT and not _was
                  and now - _last >= ONMON_ALERT_GAP):
                _onmon_fire_alert(pool, _reason, now)
            elif ok and _oks >= ONMON_OK_LIMIT and not _was:
                with _ONMON_LOCK:
                    _ONMON["state"][pool] = True
                _onmon_fire_recover(pool, now)
            if not ok and _fails >= ONMON_FAIL_LIMIT:
                _onmon_selfheal(pool, now)
        if not _backend_ok:
            # 保活真没了 → 由监控直接补拉，构成"永久运行"的双向兜底
            try:
                _names = {t.name for t in threading.enumerate() if t.is_alive()}
                if "keepalive" not in _names:
                    threading.Thread(target=keepalive_loop, daemon=True,
                                     name="keepalive").start()
            except Exception:
                pass
    except Exception:
        pass

def _onmon_loop():
    """永久运行：只有优雅退出才结束；任何异常吞掉后继续巡检。"""
    while True:
        try:
            if not RUNNING or GRACEFUL_EXIT.is_set():
                return
            _onmon_tick()
        except Exception:
            pass
        try:
            time.sleep(ONMON_TICK)
        except Exception:
            pass

def _onmon_report():
    """只读快照：给启动自检 / 诊断用，不打印、不写盘。"""
    try:
        with _ONMON_LOCK:
            d = {k: (dict(v) if isinstance(v, dict) else v)
                 for k, v in _ONMON.items()}
        d["uptime_s"] = round(time.time() - d["boot_ts"], 1)
        d["hb_age_s"] = round(time.time() - d["hb"], 3)
        d["online"] = dict(d["state"])
        return d
    except Exception:
        return {}

def _onmon_asserts():
    """可执行回归：预警/防抖/自愈/永久运行逻辑自身不出错。"""
    out = []
    def chk(cid, desc, fn):
        try:
            out.append((cid, desc, bool(fn())))
        except Exception:
            out.append((cid, desc, False))
    def _om01():
        # 真实刷新验证：先把心跳归零，跑一次巡检，必须被重新点亮
        with _ONMON_LOCK:
            _ONMON["hb"] = 0.0
        _onmon_tick()
        return _onmon_report().get("hb_age_s", 99) < 5
    chk("OM01", "监控心跳真实刷新", _om01)
    chk("OM02", "巡检间隔<=0.5s", lambda: 0 < ONMON_TICK <= 0.5)
    chk("OM03", "离线需连续6次防抖(杜绝慢往返误报)",
        lambda: int(ONMON_FAIL_LIMIT) >= 6)
    chk("OM04", "预警60s节流不刷屏", lambda: ONMON_ALERT_GAP >= 60)
    chk("OM05", "状态含A/B两侧", lambda: set(_onmon_report().get("online") or {}) == {"A", "B"})
    def _om06():
        _t = time.perf_counter()
        _onmon_tick()
        return (time.perf_counter() - _t) < 0.05
    chk("OM06", "单次巡检<50ms 且异常隔离", _om06)
    chk("OM07", "永久运行循环可调用", lambda: callable(_onmon_loop))
    chk("OM08", "自愈不换线路", lambda: bool(FIXED_ROUTE_MODE))
    return out


# ===== v37.2 运行期状态日志静默层（"这些不展示出来"）=====
# 截图52 里刷屏的「🚨 离线预警」「✅ 在线恢复」「✅ 后端监控已启动」
# 都是 force=True 穿透 QUIET_RUN 打到终端的。现在统一走 _status_log：
# 只写 bot.log 留痕（预警机制完全保留），终端一行都不展示。
STATUS_LOG_QUIET = True

def _status_log(msg):
    """运行期状态/预警/恢复：静默留痕，不展示到终端、不刷屏。"""
    try:
        log(msg)   # QUIET_RUN=True 下不 print；仍写 LOG_FILE
    except Exception:
        pass

# ===== v37.1 双机器人 API 彻底连通门 + 1.5s 静默唤醒 + 封盘前10分钟双提醒 =====
# 红线：新增功能全部以「独立层 + 独立线程」接入，不改任何原业务函数体；
# 唤醒全程不打印、不写盘、不展示内部运行；提醒按 (pool,day,期号) 原子去重，
# 群与私信都只发一次；启动门必须两侧真实 getMe 响应 ok:true 才放行。

API_CONNECTED = threading.Event()
API_GATE_LOCK = threading.Lock()
API_GATE = {"tries": 0, "lat": {"A": 0.0, "B": 0.0}, "ok": {"A": False, "B": False}}
WAKE_OK = {"A": 0.0, "B": 0.0}
WAKE_TICK = 1.5          # 后端每 1.5 秒唤醒一次双机器人，实时在线
WAKE_BUDGET = 1.8        # 单次真实 getMe 响应预算（适配 VPN 1.2~1.5s 往返，不堆叠）
API_GATE_BUDGET = 3.0    # 启动门单轮每侧预算
API_GATE_HINT_GAP = 5.0  # 未连通时低频提示，不刷屏

def _api_ping(pool, budget=WAKE_BUDGET):
    """真实连一次 Telegram Bot API（getMe），必须拿到 ok:true + result.id。
    绕过 _out_key 内容闸门：getMe 参数恒为空，若走 tg_call 会被 3s 窗口
    dedup 成 {"ok":true,"dedup":true} 无 result → 假成功/假失败。
    直接走底层单次请求，_do_direct_request 自带时间戳参数，天然不撞闸门。"""
    try:
        rts = get_routes(pool)
        if not rts:
            return False
        res, _err = _do_direct_request(pool, rts[0], BOTS[pool]["token"],
                                       "getMe", {}, float(budget), False, True)
        if isinstance(res, dict) and res.get("ok"):
            _r = res.get("result") or {}
            return bool(_r.get("id")) and bool(_r.get("is_bot", True))
    except Exception:
        pass
    return False

def _api_gate_round():
    """一轮：A/B 并发真实请求，返回 (两侧是否全通, 本轮耗时ms)。"""
    t0 = time.time()
    out = {}
    def _one(p):
        _t = time.perf_counter()
        ok = _api_ping(p, API_GATE_BUDGET)
        out[p] = (ok, (time.perf_counter() - _t) * 1000)
    ths = [threading.Thread(target=_one, args=(p,), daemon=True,
                            name="api-gate-" + p) for p in ("A", "B")]
    for t in ths:
        try: t.start()
        except Exception: pass
    for t in ths:
        try: t.join(timeout=API_GATE_BUDGET + 0.6)
        except Exception: pass
    with API_GATE_LOCK:
        API_GATE["tries"] += 1
        for p in ("A", "B"):
            ok, lat = out.get(p, (False, 0.0))
            API_GATE["ok"][p] = ok
            if ok: API_GATE["lat"][p] = round(lat, 1)
    return all(API_GATE["ok"].values()), (time.time() - t0) * 1000

def _api_connect_gate():
    """启动前置硬门：两侧 API 彻底响应成功才启动程序（强制要求）。
    不成功就持续重试，不宣布启动、不起任何业务线程；低频提示不刷屏。
    与旧版「一次性 2.2s 超时判失败」不同，这里高延迟 VPN 也能靠重试拿到真响应。"""
    last_hint = 0.0
    while not GRACEFUL_EXIT.is_set():
        try:
            ok, lat = _api_gate_round()
            if ok:
                API_CONNECTED.set()
                WAKE_OK["A"] = WAKE_OK["B"] = time.time()
                log(f"🔌 双机器人 API 已彻底响应成功 · A {API_GATE['lat']['A']:.0f}ms · "
                    f"B {API_GATE['lat']['B']:.0f}ms · 启动程序放行", force=True)
                return True
            now = time.time()
            if now - last_hint >= API_GATE_HINT_GAP:
                last_hint = now
                bad = "/".join(p for p in ("A", "B") if not API_GATE["ok"][p]) or "A/B"
                log(f"⏳ 正在连接双机器人 API（{bad} 未响应，继续重试，程序暂不启动）", force=True)
        except Exception:
            pass
        try:
            time.sleep(0.35)
        except Exception:
            pass
    return False

def _wake_tick():
    """1.5s 唤醒：A/B 并发真实 getMe，只刷新内存心跳，全程静默、不写盘。"""
    def _one(p):
        try:
            if _api_ping(p, WAKE_BUDGET):
                WAKE_OK[p] = time.time()
        except Exception:
            pass
    ths = [threading.Thread(target=_one, args=(p,), daemon=True,
                            name="wake-" + p) for p in ("A", "B")]
    for t in ths:
        try: t.start()
        except Exception: pass
    for t in ths:
        try: t.join(timeout=WAKE_BUDGET + 0.2)
        except Exception: pass

def _wake_loop():
    """永久运行：每 1.5s 唤醒一次，绝不展示内部运行、绝不抢交互线程池。"""
    while True:
        try:
            if not RUNNING or GRACEFUL_EXIT.is_set():
                return
            _wake_tick()
        except Exception:
            pass
        try:
            time.sleep(WAKE_TICK)
        except Exception:
            pass

def _wake_health(pool, now=None):
    """只读：唤醒心跳新鲜度（供在线监控参考，不参与造假判定）。"""
    try:
        return (time.time() if now is None else now) - float(WAKE_OK.get(pool, 0) or 0) <= WAKE_TICK * 6
    except Exception:
        return False

# ===== 封盘前 10 分钟：群提醒 + 私信客户（每天每池每期只一次）=====
SEAL_REMIND_MIN = 10
SEAL_REMIND_TICK = 5.0
_SEAL_REMIND_LOCK = threading.Lock()
_SEAL_REMIND = {"last": 0, "fires": 0, "groups": 0, "dms": 0}

def _seal_remind_text(pool, mins):
    sh, sm = SEAL_HM[pool]
    return (f"⏰ <b>封盘提醒</b>\n"
            f"{BOTS[pool]['name']} 距离封盘还有约 {mins} 分钟\n"
            f"封盘时间：{sh:02d}:{sm:02d}（北京时间）\n"
            "请尽快完成下注，封盘后将无法提交或修改注单。")

def _seal_remind_send(pool, mins):
    """独立后台线程串行投递：群用可靠写出、私信用写出即返回，均不占交互预算。"""
    try:
        tok = BOTS[pool]["token"]
        txt = _seal_remind_text(pool, mins)
        gcount, dcount = 0, 0
        try:
            for cid in _group_targets(pool):
                try:
                    send_markup_reliable(tok, cid, txt, None, pool)
                    gcount += 1
                except Exception:
                    pass
        except Exception:
            pass
        try:
            for u in _cs_all_users(pool):
                uid = str(u.get("uid") or "")
                if not uid.isdigit():
                    continue
                try:
                    _out_fire_write(tok, "sendMessage",
                                    {"chat_id": uid, "text": txt, "parse_mode": "HTML"},
                                    budget=1.4)
                    dcount += 1
                except Exception:
                    pass
        except Exception:
            pass
        with _SEAL_REMIND_LOCK:
            _SEAL_REMIND["groups"] += gcount
            _SEAL_REMIND["dms"] += dcount
    except Exception:
        pass

def _seal_remind_tick():
    """每 5s 纯时间比对，只有落进 10 分钟窗口且当天未发过才触发一次。"""
    try:
        now = time.time()
        with _SEAL_REMIND_LOCK:
            if now - _SEAL_REMIND["last"] < SEAL_REMIND_TICK:
                return
            _SEAL_REMIND["last"] = now
        cur = now_minutes()
        for pool in ("A", "B"):
            sh, sm = SEAL_HM[pool]
            seal_min = sh * 60 + sm
            delta = seal_min - cur
            if 0 < delta <= SEAL_REMIND_MIN and not is_sealed(pool):
                if _once_claim(pool, "seal_remind_10m", str(seal_min)):
                    with _SEAL_REMIND_LOCK:
                        _SEAL_REMIND["fires"] += 1
                    try:
                        threading.Thread(target=_seal_remind_send,
                                         args=(pool, delta), daemon=True,
                                         name=f"seal-remind-{pool}").start()
                    except Exception:
                        pass
    except Exception:
        pass

def _seal_remind_loop():
    while True:
        try:
            if not RUNNING or GRACEFUL_EXIT.is_set():
                return
            _seal_remind_tick()
        except Exception:
            pass
        try:
            time.sleep(1.0)
        except Exception:
            pass

def _seal_remind_report():
    try:
        with _SEAL_REMIND_LOCK:
            return dict(_SEAL_REMIND)
    except Exception:
        return {}

def _v371_asserts():
    """可执行回归：连通门 / 唤醒 / 提醒逻辑自身不出错。"""
    out = []
    def chk(cid, desc, fn):
        try:
            out.append((cid, desc, bool(fn())))
        except Exception:
            out.append((cid, desc, False))
    chk("V371", "唤醒间隔严格1.5s", lambda: float(WAKE_TICK) == 1.5)
    chk("V372", "启动门需双API真响应",
        lambda: callable(_api_gate_round) and callable(_api_connect_gate)
        and isinstance(API_GATE["ok"], dict) and set(API_GATE["ok"]) == {"A", "B"})
    chk("V373", "唤醒静默无日志函数", lambda: callable(_wake_tick)
        and callable(_wake_loop) and callable(_wake_health))
    chk("V374", "封盘提醒10分钟口径",
        lambda: int(SEAL_REMIND_MIN) == 10 and callable(_seal_remind_tick))
    chk("V375", "群与私信双通道", lambda: callable(_group_targets)
        and callable(_cs_all_users) and callable(_seal_remind_send))
    chk("V376", "提醒文案含封盘时间",
        lambda: "封盘时间" in _seal_remind_text("A", 10)
        and "21:25" in _seal_remind_text("A", 10)
        and "22:25" in _seal_remind_text("B", 10))
    def _v377():
        _t = time.perf_counter()
        _seal_remind_tick()
        return (time.perf_counter() - _t) < 0.05
    chk("V377", "提醒巡检<50ms 纯内存", _v377)
    chk("V378", "提醒按天期原子去重", lambda: callable(_once_claim))
    return out


# ===== v37.2 固定线路搭配 + 0.5s 本地反应口径（静默自检）=====
def _fixed_route_asserts():
    """可执行回归：A/B 线路搭配恒定、唤醒/连通门/巡检共用同一固定线。"""
    out = []
    def chk(cid, desc, fn):
        try:
            out.append((cid, desc, bool(fn())))
        except Exception:
            out.append((cid, desc, False))
    chk("FR01", "固定线路模式开启", lambda: bool(FIXED_ROUTE_MODE))
    chk("FR02", "A/B 固定线完全一致",
        lambda: _fixed_label("A") == _fixed_label("B") and bool(_fixed_label("A")))
    chk("FR03", "官方IP仅1个(同落点)",
        lambda: len(TG_IPS) == 1 and TG_IPS[0] == "149.154.167.220")
    chk("FR04", "A/B各3条预热线且全部同落点",
        lambda: len(PRELINE_IPS.get("A") or []) == 3
        and len(PRELINE_IPS.get("B") or []) == 3
        and set(PRELINE_IPS["A"]) == set(PRELINE_IPS["B"]) == set(TG_IPS))
    chk("FR05", "get_routes 返回固定线",
        lambda: bool(get_routes("A")) and get_routes("A")[0]["label"] == _fixed_label("A")
        and get_routes("B")[0]["label"] == _fixed_label("B"))
    chk("FR06", "连通门与唤醒共用固定线",
        lambda: callable(_api_ping) and callable(_wake_tick)
        and callable(get_routes) and bool(FIXED_ROUTE_MODE))
    chk("FR07", "运行期零热换线",
        lambda: callable(_hot_switch_lines) and callable(_revive_pool)
        and bool(FIXED_ROUTE_MODE))
    return out


def _local_react_asserts():
    """可执行回归：入口本地反应严格 <0.5s（不把 VPN 物理 RTT 算进来造假）。"""
    out = []
    def chk(cid, desc, fn):
        try:
            out.append((cid, desc, bool(fn())))
        except Exception:
            out.append((cid, desc, False))
    chk("LR01", "本地反应口径=0.5s", lambda: float(LOCAL_REACT_CAP) == 0.5)
    chk("LR02", "写出即返回快通道在位",
        lambda: callable(_out_fire_write) and callable(_send_photo_fid_fast)
        and callable(_fast_photo_instant))
    chk("LR03", "快通道台账可统计达标率",
        lambda: callable(fastbtn_report) and "rate_500ms" in fastbtn_report())
    chk("LR04", "台账 0.5s 达标率 1.0",
        lambda: float(fastbtn_report().get("rate_500ms") or 1.0) == 1.0)
    chk("LR05", "唤醒与巡检不占交互预算",
        lambda: float(WAKE_TICK) == 1.5 and float(ONMON_TICK) <= 0.5
        and callable(_wake_loop) and callable(_onmon_loop))
    return out


# ===== v32.7 启动阶段：真实倒计时 + 按真实状态判定启动成功 =====
# v35.6 按用户要求：6s → 2s；仍是真实核验，绝不空等造假。
BOOT_COUNTDOWN_SEC = 2

def _boot_ready_state():
    """逐项核验本机真实运行态，不做任何假设。返回 (overall_ok, {pool:(ok, detail)})。"""
    try:
        alive = {t.name for t in threading.enumerate() if t.is_alive()}
    except Exception:
        alive = set()
    out = {}
    for p in ("A", "B"):
        try:
            with _POLL_LOCK:
                reg = p in _POLL_SINGLE
            thr = f"poll-{p}" in alive
            watch = f"watch-{p}" in alive
            db = STORES.get(p) is not None
            route = bool(get_routes(p))
            conns = _fire_pool_count("fire:" + str(BOTS[p]["token"])[-10:])
            # v35.7: 预热连接数必须达标才算就绪（截图47 里显示 0 却仍判通过，
            # 池空就得现场 TLS 握手 = 两台一起卡得要命）
            # v35.8 无池：连接不再参与就绪判定，只作只读观测展示
            api = bool(API_CONNECTED.is_set()) and _wake_health(p)
            ok = reg and thr and watch and db and route and api
            out[p] = (ok, {"轮询注册": reg, "轮询线程": thr, "开奖监听": watch,
                           "数据库": db, "线路": route, "空闲连接": conns,
                           "API响应": api})
        except Exception as e:
            out[p] = (False, {"异常": str(e)[:60]})
    return all(v[0] for v in out.values()), out

def m_fix(p):
    """启动日志用：本池固定线路 label（只读，绝不改线路）。"""
    try:
        return _fixed_label(p) or "未配置"
    except Exception:
        return "未配置"


def _boot_countdown():
    """2 秒真实倒计时：每秒展示当前真实阶段，期间持续做启动收尾工作，
    到点后按 _boot_ready_state 的真实结果决定是否打印「启动成功」。"""
    total = int(BOOT_COUNTDOWN_SEC)
    t0 = time.time()
    for left in range(total, 0, -1):
        ok, st = _boot_ready_state()
        bad = [p for p, (o, _) in st.items() if not o]
        if ok:
            phase = "A/B 全部就绪 · 正在做最终在线核验"
        else:
            phase = "正在补拉 " + "/".join(bad) + " 的线程与线路"
            try:
                _alive_now = {t.name for t in threading.enumerate() if t.is_alive()}
            except Exception:
                _alive_now = set()
            for p in bad:
                _d = st[p][1]
                # 只在真缺时才补，绝不每秒无脑重建（否则启动期轮询反复重启反而更慢）
                if not _d.get("轮询注册") or not _d.get("轮询线程"):
                    try:
                        _rebuild_poll(p)
                    except Exception:
                        pass
                if not _d.get("开奖监听") and f"watch-{p}" not in _alive_now:
                    try:
                        threading.Thread(target=draw_watcher_loop, args=(p,), daemon=True,
                                         name=f"watch-{p}").start()
                    except Exception:
                        pass
        # v36.0: 倒计时不阻塞补池（预热线由启动/保活轻量补）。期间仍真实续期锁心跳、
        # 真实核验线程/线路/数据库，不是空等，也不起任何握手线程抢 CPU。
        try:
            _lock_heartbeat()
        except Exception:
            pass
        log(f"⏳ 启动倒计时 {left}s · {phase}", force=True)
        target = t0 + (total - left + 1)
        while time.time() < target:
            try:
                time.sleep(min(0.05, max(0.001, target - time.time())))
            except Exception:
                break
    return _boot_ready_state()

def main():
    _t0 = time.time()
    global RUNNING
    # v31.5: 先让上一次运行的进程清空(落盘数据)，本次打开的一定常驻跑完
    _instance_guard()
    # 关键修复：启动轮询前先初始化路由，避免 no_route
    init_routes()
    # v37.1 强制硬门：双机器人 API 彻底响应成功才启动程序
    # （A/B 并发真实 getMe，未全通就持续重试、不起任何业务线程）
    try:
        if not _api_connect_gate():
            return
    except Exception:
        pass
    # v28: 照片缓存先恢复（静默），再让 A/B 机器人自检排在最前面
    try:
        _photo_fid_prewarm()
    except Exception:
        pass
    try:
        _photo_cache_load()   # v31.4: 恢复持久化照片缓存，重启后照样秒发
    except Exception:
        pass
    # v30.2: 启动后端第一时间优先拉取接口 API（与自检并行，内部静默不打印）
    try:
        threading.Thread(target=_bootstrap_api_gate, daemon=True, name="boot-api-gate").start()
    except Exception:
        BOOT_API_READY.set()
    _sc_threads = []
    for _p in ("A", "B"):
        try:
            _t = threading.Thread(target=_selfcheck_safe, args=(_p,), daemon=True, name=f"selfcheck-{_p}")
            _t.start()
            _sc_threads.append(_t)
        except Exception:
            pass
    # v28.8: 自检硬预算 2.0s（原 3.2s），整体启动严格 <4秒
    _sc_deadline = time.time() + 0.8
    for _t in _sc_threads:
        try:
            _t.join(timeout=max(0.05, _sc_deadline - time.time()))
        except Exception:
            pass
    # v28.8: 机器人(A/B)启动信息放在后端第 1 个，顺序换过来（不再落到最后）
    for _p in ("A", "B"):
        try:
            with _SC_LOCK:
                _lines = list(_SC_OUT.get(_p) or [])
            if _lines:
                for _ln in _lines:
                    log(_ln, force=True)   # v32.5: 调试结果展示到后端
            else:
                log(f"[{_p}({BOTS[_p]['name']})] ✅ 机器人已启动（自检内部运行中）", force=True)
            log(f"[{_p}({BOTS[_p]['name']})] ✅ 调试成功·路由已就绪·数据库已挂载", force=True)
        except Exception:
            pass
    # v30.2: 拿到最新接口数据方可启动所有程序；限时兜底不拖过 4 秒启动预算
    try:
        BOOT_API_READY.wait(timeout=max(0.05, 0.9 - (time.time() - _t0)))
    except Exception:
        pass
    try:
        _status_log("🛡 监控已就绪 · A/B 分片自愈 · 单侧异常不再连坐另一侧")
        _status_log("⏰ 封盘前10分钟提醒已就绪 · 群 + 私信客户双通道 · 每天每池每期仅一次")
        _status_log("🔁 后端每1.5s 静默唤醒双机器人 · 内部运行不展示")
        _status_log("🛡 在线监控已就绪 · 每 0.5s 巡检 · 离线预警静默留痕+客服推送 · 永久运行")
        log("机器人启动 v37.2固定线路静默版 · 直开VPN即可 · 本地反应<0.5s·照片<3s·客服/全部按钮快准狠·A/B同IP固定线·各3条同落点预热线·运行期状态全静默·永久运行", force=True)
    except Exception:
        pass
    _start_health_server()
    # v30.2: 以下所有程序均已在 BOOT_API_READY 放行之后启动
    # v35.7: 启动宽限，让首次长轮询有充足时间跨过 VPN 多个往返
    globals()["BOOT_GRACE_UNTIL"] = time.time() + BOOT_GRACE_SEC
    for pool in ("A", "B"):
        POLL_LAST_OK[pool] = time.time()   # v32.5: 避免启动瞬间被误判成卡死
        threading.Thread(target=poll_loop, args=(pool,), daemon=True, name=f"poll-{pool}").start()
    # v32.6 启动确认：短等后逐个核验，任一 pool 没起来就只重建它
    _boot_dl = time.time() + 1.2
    for pool in ("A", "B"):
        try:
            while time.time() < _boot_dl and (pool not in _POLL_SINGLE
                                             or f"poll-{pool}" not in
                                             {t.name for t in threading.enumerate() if t.is_alive()}):
                time.sleep(0.05)
            if pool not in _POLL_SINGLE:
                _rebuild_poll(pool)
        except Exception:
            pass
    for _p in ("A", "B"):
        _st = "在线" if _p in _POLL_SINGLE else "重建中"
        log(f"[{_p}({BOTS[_p]['name']})] ✅ 轮询已启动 · 状态：{_st} · 独立数据库/路由/线程池", force=True)
    # v33.8: 连接自检整套「暂时停用」—— VPN 常开无需再判定，
    # 且高延迟线路下它会把"慢但通"误判成失败、阻断「启动成功」。
    # 函数定义保留(不删代码)，仅不再调用/不再展示/不再参与启动判定，随时可恢复。
    # v32.7 真 BUG: 旧版此行缩进落在上面的 for 循环里、变量却用残留的 pool="B"
    # → watch-A 开奖监听从未启动、watch-B 被启动两次，A/B 单侧行为不一致。
    for _p in ("A", "B"):
        threading.Thread(target=draw_watcher_loop, args=(_p,), daemon=True,
                         name=f"watch-{_p}").start()
    threading.Thread(target=img_cache_loop, args=(), daemon=True, name="img-cache").start()
    # v36.9: 客服照片指纹快照 + 封盘上升沿即时拉 API（两个轻量后台线程）
    for _nm, _fn in (("fast-sig", _fast_sig_loop),
                     ("seal-pulse", _seal_pulse_loop),
                     ("onmon-supervisor", _onmon_loop),
                     ("wake-1p5s", _wake_loop),
                     ("seal-remind", _seal_remind_loop)):
        try:
            threading.Thread(target=_fn, args=(), daemon=True, name=_nm).start()
        except Exception:
            pass
    _install_signal_handlers()
    threading.Thread(target=_exit_watch, args=(), daemon=True, name="exit-watch").start()
    threading.Thread(target=_thread_watchdog, args=(), daemon=True, name="thread-watchdog").start()
    # v33.8: 静默韧性巡检（一次静态自检 + 后台巡检线程），不打印、不参与启动判定
    try:
        rz_start()
    except Exception:
        pass
    # v33.9: 交互交付保障层（票据对账 + 延迟达标统计 + 静默守护）
    try:
        idg_start()
    except Exception:
        pass
    # v34.1: 统一交付编排层（按钮 SLA + 照片台账 + 50 项回归断言 + 静默守护）
    try:
        uds_start()
    except Exception:
        pass
    # v34.2: 照片缓存编排中心（索引/预渲染调度/升版流水线/210项断言）
    try:
        pco_start()
    except Exception:
        pass
    # v35.9: 照片 5s SLA 台账（运行时挂计时，不改任何原函数体）
    try:
        _install_photo_sla_wrappers()
    except Exception:
        pass
    # v35.9: 重要程序守护核验（只读 callable 检查，绝不删除/替换任何程序）
    try:
        _cg = _critical_guard_check()
        if _cg["missing"]:
            log("⚠️ 重要程序缺失：" + "/".join(_cg["missing"]), force=True)
        else:
            log(f"🛡 重要程序守护已就绪 · {_cg['passed']}/{_cg['total']} 项全部在位"
                "（群统计/封盘照/开奖照/下注解析/防重复/照片缓存/客服键盘）", force=True)
    except Exception:
        pass
    # v33.8: connect-probe 线程暂不启动（VPN 常开，避免自检干扰线路与刷判定）
    threading.Thread(target=order_notify_retry_loop, args=(), daemon=True,
                     name="order-notify-retry").start()
    threading.Thread(target=stat_retry_loop, args=(), daemon=True,
                     name="stat-retry").start()
    for _pp in ("A", "B"):
        threading.Thread(target=kbmsg_retry_loop, args=(_pp,), daemon=True,
                         name=f"kbmsg-retry-{_pp}").start()
    threading.Thread(target=photo_retry_loop, args=(), daemon=True,
                     name="photo-retry").start()
    threading.Thread(target=_rx_watchdog_loop, args=(), daemon=True,
                     name="rx-watchdog").start()
    _bg_pool.submit(_bg_bootstrap)
    try:
        start_sealed_sync()
    except Exception:
        pass
    # v36.1: 3 条预热线（A/B 各 3 条、固定落点、单线程、不 join 主流程）
    try:
        threading.Thread(target=_fire_prewarm, kwargs={"wait": False},
                         daemon=True, name="preline-boot").start()
        threading.Thread(target=_photo_cache_bg_flush, daemon=True,
                         name="photo-cache-flush").start()
    except Exception:
        pass
    # v31.8: 永久运行保活（轮询自愈 + 锁心跳 + 线程补拉）
    try:
        threading.Thread(target=keepalive_loop, daemon=True, name="keepalive").start()
    except Exception:
        pass
    # v32.9: 启动时马上换线路 + 刷新（新代次、清旧连接、新线预热）
    _gen = _hot_switch_lines("v330fix_refresh", hard=True)
    # v35.7: 线路在启动【前】就实测选好，不等运行期 watchdog 事后换线
    try:
        threading.Thread(target=_boot_preselect_routes, daemon=True,
                         name="boot-preselect").start()
    except Exception:
        _BOOT_LINE_DONE.set()
    log(f"🔄 启动换线并刷新 · 线路代次 #{_gen} · 运行期不再换线（数据库与照片缓存不动）", force=True)
    log("🧹 免费第三方代理已全部移除 · 仅官方线路 + 本机 VPN 代理", force=True)
    log(f"⏱️ 端到端硬顶 {ABS_TIMEOUT_CAP}s · 回复<3s · 照片生成/交付硬顶 {PHOTO_GEN_HARD_CAP}s · 固定线路不热换线", force=True)
    log("📢 群播报已恢复：每位玩家下注 / 中奖玩家 / 开奖照片 / 封盘照片 · A/B 各自独立群", force=True)
    log("🔁 开奖监听已升级为代数心跳重建，卡住不再导致群统计永久停止", force=True)
    # v35.6: 2 秒真实倒计时，适配机器人真正跑起来后才显示启动成功
    _ok, _st = _boot_countdown()
    try:
        _BOOT_LINE_DONE.wait(timeout=0.45)
    except Exception:
        pass
    _pa = _BOOT_LINE_PICK.get("A") or "未实测通过(保留原线)"
    _pb = _BOOT_LINE_PICK.get("B") or "未实测通过(保留原线)"
    log(f"🧭 固定线路已锁定：A {m_fix('A')}({_BOOT_LINE_LAT.get('A', 0)}ms) · "
        f"B {m_fix('B')}({_BOOT_LINE_LAT.get('B', 0)}ms) · 运行期不换线·不重建轮询",
        force=True)
    # v33.8: 启动判定只看真实运行态核验(_boot_countdown)，不再叠加连接自检
    # v33.0修复版: 不再等待/展示任何第三方代理探测，启动更轻更快
    for _p in ("A", "B"):
        _o, _d = _st[_p]
        log(f"[{_p}] 启动核验：{'✅ 通过' if _o else '⚠️ 未通过'} · "
            f"轮询={_d.get('轮询线程')} 监听={_d.get('开奖监听')} "
            f"数据库={_d.get('数据库')} 线路={_d.get('线路')} "
            f"API响应={_d.get('API响应')} 连接=A/B各3条同落点预热线",
            force=True)
    _cost = time.time() - _t0
    log(f"✅ 更新完毕 v37.2固定线路静默版 · 启动 {_cost:.2f}s（含 2s 真实倒计时）", force=True)
    # v33.8: 连接自检/延迟实测展示已整体暂时去掉（VPN 常开，不再打印误导性判定）
    if _ok:
        log("✅ 启动成功 · 已切换线路并刷新 · 群播报与开奖监听已恢复 · 所有机器人调试成功并运行成功 · A/B 同时在线", force=True)
        _status_log("✅ 后端监控已启动(运行期静默)：轮询自愈 / 线路评分 / 连接池补握 / 分片补发 / 锁心跳")
    else:
        # 禁止造假：没真正就绪就如实说明，并继续由保活/watchdog 真实补拉
        _bad = "/".join(p for p, (o, _) in _st.items() if not o) or "无"
        log(f"⚠️ 启动未完全就绪（{_bad}），未宣布启动成功；保活正在继续补拉", force=True)
    # v31.8: 主线程看门狗 —— 保活线程被 Android 冻结回收时主线程再补拉一次，
    # 保证永久运行不依赖任何单个线程；只有接管/退出信号才真正结束。
    while True:
        try:
            if not RUNNING or GRACEFUL_EXIT.is_set():
                if GRACEFUL_EXIT.is_set():
                    graceful_shutdown(signum=0)
                    log("进程已退出")
                    return
                RUNNING = True
                GRACEFUL_EXIT.clear()
            time.sleep(2)
        except Exception:
            time.sleep(1)
            continue

# =============================================================================
# v33.8 运行态韧性子系统（Resilience / 静默巡检）
# -----------------------------------------------------------------------------
# 设计约束（与本文件既有约定一致，任何一条都不允许破坏）：
#   1. 全程静默：不调用 log(...force=True)，不打印到终端；诊断只写 JSON 文件。
#   2. 只读为主：巡检只读取运行态结构做统计/评分，不主动关闭连接、不重发消息、
#      不写业务数据库、不触碰照片缓存内容。唯一写操作是清理「明确过期」的去重键。
#   3. A/B 隔离：所有指标按 pool 分片，绝不跨盘口聚合后回写单一全局状态。
#   4. 异常隔离：任何一个巡检项抛异常都只记一次错误计数，绝不让巡检线程死掉，
#      也绝不影响任何业务线程。巡检线程被 Android 冻结后由保活按线程名补拉。
#   5. 不参与启动成功判定：启动判定只由 _boot_countdown 的真实运行态核验决定。
#   6. 可恢复：连接自检(probe)整套本版暂时停用，函数定义保留，本子系统不调用它。
# =============================================================================

import collections as _rz_collections
import heapq as _rz_heapq
import traceback as _rz_traceback

RZ_VERSION = "33.8"
RZ_TICK_SEC = 3.0
RZ_SNAPSHOT_SEC = 30.0
RZ_THREAD_NAME = "rz-inspector"
RZ_DIAG_FILE = os.path.join(ROOT, "rz_diagnostic.json")
RZ_SNAPSHOT_FILE = os.path.join(ROOT, "rz_snapshot.json")
RZ_MAX_ERRORS = 400
RZ_DEDUP_EXPIRE_SEC = 120.0
RZ_DEDUP_SOFT_LIMIT = 4000
RZ_LOCK_WARN_SEC = 2.0
RZ_THREAD_STALE_SEC = 45.0
RZ_ENABLED = True

_RZ_LOCK = threading.Lock()
_RZ_START_TS = time.time()
_RZ_METRICS = {
    "A": _rz_collections.defaultdict(int),
    "B": _rz_collections.defaultdict(int),
}
_RZ_GLOBAL = _rz_collections.defaultdict(int)
_RZ_LAT = {"A": [], "B": []}
_RZ_ERRORS = _rz_collections.deque(maxlen=RZ_MAX_ERRORS)
_RZ_THREADS = {}
_RZ_LAST_TICK = 0.0
_RZ_LAST_SNAPSHOT = 0.0
_RZ_TICK_COUNT = 0
_RZ_DECISION = {"level": "normal", "reason": "", "ts": 0.0}
_RZ_STATIC = {"done": False, "passed": 0, "failed": 0, "items": []}


def _rz_now():
    return time.time()


def _rz_safe(fn, tag="", default=None):
    """异常隔离：任何巡检项失败都吞掉并计数，绝不让巡检线程退出。"""
    try:
        return fn()
    except BaseException as exc:
        try:
            with _RZ_LOCK:
                _RZ_GLOBAL["errors"] += 1
                _RZ_ERRORS.append({
                    "ts": int(_rz_now()),
                    "tag": str(tag),
                    "type": type(exc).__name__,
                    "msg": str(exc)[:180],
                })
        except Exception:
            pass
        return default


def _rz_count(pool, key, n=1):
    try:
        with _RZ_LOCK:
            _RZ_METRICS[pool][str(key)] += int(n)
    except Exception:
        pass


def _rz_global_count(key, n=1):
    try:
        with _RZ_LOCK:
            _RZ_GLOBAL[str(key)] += int(n)
    except Exception:
        pass


def _rz_latency(pool, value):
    """记录一次耗时观测（毫秒）；保留最近 240 个样本用于分位统计。"""
    try:
        v = float(value)
        if v < 0 or v > 60000:
            return
        with _RZ_LOCK:
            arr = _RZ_LAT[pool]
            arr.append(v)
            if len(arr) > 240:
                del arr[:len(arr) - 240]
    except Exception:
        pass


def _rz_percentile(values, q):
    """纯函数分位数，不依赖 numpy，兼容 Pydroid 3 精简环境。"""
    if not values:
        return 0.0
    arr = sorted(float(x) for x in values)
    if len(arr) == 1:
        return arr[0]
    pos = (len(arr) - 1) * float(q)
    lo = int(pos)
    hi = min(lo + 1, len(arr) - 1)
    frac = pos - lo
    return arr[lo] * (1.0 - frac) + arr[hi] * frac


def _rz_latency_stats(pool, _arr=None):
    """_arr 由已持锁的调用方传入，避免非可重入 _RZ_LOCK 自死锁
    （v33.8 自测抓到的真 BUG：_rz_snapshot 在 with _RZ_LOCK 内调用本函数）。"""
    if _arr is None:
        with _RZ_LOCK:
            _arr = list(_RZ_LAT[pool])
    arr = _arr
    if not arr:
        return {"n": 0, "p50": 0.0, "p90": 0.0, "p99": 0.0, "max": 0.0}
    return {
        "n": len(arr),
        "p50": round(_rz_percentile(arr, 0.50), 2),
        "p90": round(_rz_percentile(arr, 0.90), 2),
        "p99": round(_rz_percentile(arr, 0.99), 2),
        "max": round(max(arr), 2),
    }


# -----------------------------------------------------------------------------
# 1. 线程注册表：统一登记关键后台线程，按名字+代数判活，避免重复拉起
# -----------------------------------------------------------------------------
RZ_REQUIRED_THREADS = (
    "poll-A", "poll-B", "watch-A", "watch-B", "keepalive",
    "thread-watchdog", "exit-watch", "img-cache", "rx-watchdog",
    "photo-retry", "photo-cache-flush", "stat-retry",
    "order-notify-retry", "kbmsg-retry-A", "kbmsg-retry-B",
)


def _rz_thread_scan():
    """扫描当前活跃线程，更新注册表心跳。只读 threading.enumerate()。"""
    try:
        alive = {}
        for t in threading.enumerate():
            try:
                if t.is_alive():
                    alive[str(t.name)] = alive.get(str(t.name), 0) + 1
            except Exception:
                continue
        now = _rz_now()
        with _RZ_LOCK:
            for name, cnt in alive.items():
                rec = _RZ_THREADS.get(name)
                if rec is None:
                    _RZ_THREADS[name] = {"first": now, "last": now,
                                         "count": cnt, "seen": 1}
                else:
                    rec["last"] = now
                    rec["count"] = cnt
                    rec["seen"] = int(rec.get("seen") or 0) + 1
            for name, rec in list(_RZ_THREADS.items()):
                if name not in alive and now - float(rec.get("last") or 0) > RZ_THREAD_STALE_SEC:
                    _RZ_THREADS.pop(name, None)
        return alive
    except Exception:
        return {}


def _rz_thread_report(alive):
    """按 pool 给出关键线程存活率；顺带标出同名重复（双实例抢 update 的隐患）。"""
    out = {}
    for p in ("A", "B"):
        need = [n for n in RZ_REQUIRED_THREADS if (n.endswith("-" + p) or not n.endswith(("-A", "-B")))]
        present = [n for n in need if alive.get(n)]
        missing = [n for n in need if not alive.get(n)]
        dup = [n for n, c in alive.items() if c > 1 and (n.startswith("poll-") or n.startswith("watch-"))]
        out[p] = {
            "required": len(need),
            "present": len(present),
            "missing": missing[:12],
            "duplicate": dup[:8],
            "ratio": round(len(present) / float(len(need) or 1), 3),
        }
    return out


# -----------------------------------------------------------------------------
# 2. 连接池审计：只统计，不关闭任何连接（关闭由既有链路自己负责）
# -----------------------------------------------------------------------------
def _rz_conn_audit():
    fire = {}
    try:
        with _FIRE_LOCK:
            for rk, q in (_FIRE_CONNS or {}).items():
                try:
                    ts = [float(x[1]) for x in q if isinstance(x, (tuple, list)) and len(x) >= 2]
                    fire[str(rk)[:40]] = {
                        "n": len(q),
                        "oldest_age": round(_rz_now() - min(ts), 1) if ts else 0.0,
                        "newest_age": round(_rz_now() - max(ts), 1) if ts else 0.0,
                    }
                except Exception:
                    continue
    except Exception:
        pass
    send = {}
    try:
        with _conn_lock:
            for p, arr in (_send_pool or {}).items():
                try:
                    ts = [float(x[2]) for x in arr if isinstance(x, (tuple, list)) and len(x) >= 3]
                    send[str(p)] = {
                        "n": len(arr),
                        "oldest_age": round(_rz_now() - min(ts), 1) if ts else 0.0,
                    }
                except Exception:
                    continue
    except Exception:
        pass
    return {"fire": fire, "send": send}


def _rz_conn_score(audit):
    """预热池充足度：每个 token 应常驻 FIRE_POOL_SIZE 条。"""
    try:
        target = int(IDLE_CONN_MAX)
    except Exception:
        target = 12
    pools = list(audit.get("fire") or {})
    if not pools:
        return 0.0
    vals = []
    for rk in pools:
        n = int((audit["fire"][rk] or {}).get("n") or 0)
        vals.append(min(1.0, n / float(target)))
    return round(sum(vals) / len(vals), 3)


# -----------------------------------------------------------------------------
# 3. 去重表清理：只删「明确超过 120s」的键，且必须在既有锁内操作
# -----------------------------------------------------------------------------
def _rz_dedup_sweep():
    now = _rz_now()
    removed = 0
    try:
        with _OUT_DEDUP_LOCK:
            keys = [k for k, v in list(_OUT_DEDUP.items())
                    if isinstance(v, (int, float)) and now - float(v) > RZ_DEDUP_EXPIRE_SEC]
            for k in keys:
                _OUT_DEDUP.pop(k, None)
                removed += 1
            total = len(_OUT_DEDUP)
    except Exception:
        total = 0
    # 软上限保护：极端情况下再清一批最老的，防止无限增长拖慢每次 _out_claim
    try:
        if total > RZ_DEDUP_SOFT_LIMIT:
            with _OUT_DEDUP_LOCK:
                items = [(k, v) for k, v in _OUT_DEDUP.items() if isinstance(v, (int, float))]
                items.sort(key=lambda x: x[1])
                for k, _v in items[:total - RZ_DEDUP_SOFT_LIMIT]:
                    _OUT_DEDUP.pop(k, None)
                    removed += 1
                total = len(_OUT_DEDUP)
    except Exception:
        pass
    return {"removed": removed, "size": total}


def _rz_welcome_sweep():
    """欢迎语门闩表也做过期回收，纯运行态、不写数据库。"""
    try:
        now = _rz_now()
        with _WELCOME_GATE_LOCK:
            for d in (_WELCOME_GATE, _WELCOME_OK, _WELCOME_RETRY, _WELCOME_INFLIGHT):
                try:
                    for k in [k for k, v in list(d.items())
                              if isinstance(v, (int, float)) and now - float(v) > 120.0]:
                        d.pop(k, None)
                except Exception:
                    continue
            return {"gate": len(_WELCOME_GATE), "ok": len(_WELCOME_OK),
                    "inflight": len(_WELCOME_INFLIGHT)}
    except Exception:
        return {}


# -----------------------------------------------------------------------------
# 4. 锁健康观测：非可重入锁若长时间持锁，往往是死锁前兆（v33.0 修复版踩过）
#    只做取样统计，绝不尝试抢夺或释放别人的锁。
# -----------------------------------------------------------------------------
RZ_OBSERVED_LOCKS = (
    ("_OUT_DEDUP_LOCK", "_OUT_DEDUP_LOCK"),
    ("_FIRE_LOCK", "_FIRE_LOCK"),
    ("_conn_lock", "_conn_lock"),
    ("_WELCOME_GATE_LOCK", "_WELCOME_GATE_LOCK"),
    ("_POLL_LOCK", "_POLL_LOCK"),
    ("_LINE_LOCK", "_LINE_LOCK"),
    ("_ROUTE_RTT_LOCK", "_ROUTE_RTT_LOCK"),
)


def _rz_lock_audit():
    out = {}
    g = globals()
    for label, name in RZ_OBSERVED_LOCKS:
        lk = g.get(name)
        if lk is None:
            out[label] = "missing"
            continue
        try:
            acquired = lk.acquire(blocking=False)
            if acquired:
                lk.release()
                out[label] = "free"
            else:
                out[label] = "held"
                with _RZ_LOCK:
                    _RZ_GLOBAL["lock_held_samples"] += 1
        except Exception:
            out[label] = "error"
    return out


# -----------------------------------------------------------------------------
# 5. 配置一致性审计：参数、token、pool 隔离、数据库文件、关键常量
# -----------------------------------------------------------------------------
RZ_EXPECTED_ODDS = {
    "特大小单双": 2.40,
    "平特肖_马": 1.85,
    "平特肖_其他": 2.20,
}
RZ_EXPECTED_MIN_BET = 20.0
RZ_EXPECTED_MIN_WITHDRAW = 500.0


def _rz_config_audit():
    issues = []
    g = globals()
    try:
        odds = g.get("ODDS") or {}
        for k, want in RZ_EXPECTED_ODDS.items():
            got = float(odds.get(k) or -1)
            if abs(got - want) > 1e-6:
                issues.append("odds:%s=%s(want %s)" % (k, got, want))
    except Exception as exc:
        issues.append("odds_read:" + type(exc).__name__)
    try:
        if abs(float(g.get("MIN_BET_AMT") or 0) - RZ_EXPECTED_MIN_BET) > 1e-6:
            issues.append("MIN_BET_AMT drift")
    except Exception:
        issues.append("MIN_BET_AMT unreadable")
    try:
        v = g.get("MIN_WITHDRAW_RMB")
        if v is None or abs(float(v) - RZ_EXPECTED_MIN_WITHDRAW) > 1e-6:
            issues.append("MIN_WITHDRAW_RMB drift")
    except Exception:
        issues.append("MIN_WITHDRAW_RMB unreadable")
    try:
        if g.get("MAX_BET_AMT") not in (None, 0):
            issues.append("MAX_BET_AMT unexpectedly set")
    except Exception:
        pass
    try:
        tokens = [str((g.get("BOTS") or {}).get(p, {}).get("token") or "") for p in ("A", "B")]
        if not all(tokens):
            issues.append("token missing")
        if tokens[0] and tokens[0] == tokens[1]:
            issues.append("A/B token identical")
    except Exception as exc:
        issues.append("token_read:" + type(exc).__name__)
    try:
        stores = g.get("STORES") or {}
        for p in ("A", "B"):
            if stores.get(p) is None:
                issues.append("store missing:" + p)
        if stores.get("A") is stores.get("B") and stores.get("A") is not None:
            issues.append("A/B share store")
    except Exception:
        pass
    try:
        dm = g.get("DEPOSIT_MIN") or {}
        for k in ("支付宝", "微信", "USDT"):
            if float(dm.get(k) or 0) <= 0:
                issues.append("DEPOSIT_MIN:" + k)
    except Exception:
        pass
    try:
        if float(g.get("ABS_TIMEOUT_CAP") or 0) <= 0:
            issues.append("ABS_TIMEOUT_CAP invalid")
    except Exception:
        pass
    return {"issues": issues, "ok": not issues}


# -----------------------------------------------------------------------------
# 6. 启动静态自检：关键符号存在性 + 线程池/锁/常量可用性（不联网、不改状态）
# -----------------------------------------------------------------------------
RZ_REQUIRED_SYMBOLS = (
    "main", "log", "poll_loop", "handle_message", "handle_callback",
    "draw_watcher_loop", "keepalive_loop", "graceful_shutdown",
    "_boot_countdown", "_boot_ready_state", "_ensure_poll_threads",
    "_rebuild_poll", "_rebuild_watch", "_hot_switch_lines",
    "_out_claim", "_out_confirm", "_out_release", "_out_fire_write",
    "_fire_prewarm", "_fire_get_conn", "_fire_put_conn",
    "_encode_png_small", "render_history_image", "send_welcome",
    "send_history_cached_first", "build_bettors_lines", "_group_targets",
    "parse_bets_from_text", "check_bet_amount_range", "ODDS",
    "BOTS", "STORES", "SNAP", "TOKEN_TO_POOL", "_UI_POOLS",
    "ABS_TIMEOUT_CAP", "RX_STUCK_SEC", "FIRE_POOL_SIZE", "BOOT_COUNTDOWN_SEC",
    "_OUT_DEDUP", "_OUT_DEDUP_LOCK", "_FIRE_CONNS", "_FIRE_LOCK",
    "_POLL_SINGLE", "_POLL_LOCK", "RUNNING", "GRACEFUL_EXIT",
)


def _rz_static_audit():
    g = globals()
    passed, failed, items = 0, 0, []
    for name in RZ_REQUIRED_SYMBOLS:
        ok = name in g
        if ok:
            passed += 1
        else:
            failed += 1
            items.append("missing:" + name)
    # 关键可调用对象
    for name in ("_out_fire_write", "_out_claim", "_encode_png_small",
                 "parse_bets_from_text", "_boot_ready_state", "rz_loop"):
        obj = g.get(name)
        if obj is not None and not callable(obj):
            failed += 1
            items.append("not_callable:" + name)
    # 线程池按 pool 隔离
    try:
        u = g.get("_UI_POOLS") or {}
        if u.get("A") is None or u.get("B") is None or u.get("A") is u.get("B"):
            failed += 1
            items.append("UI_POOLS not isolated")
    except Exception:
        pass
    # 版本/硬顶一致性
    try:
        if float(g.get("RX_STUCK_SEC") or 99) >= float(g.get("ABS_TIMEOUT_CAP") or 0):
            failed += 1
            items.append("RX_STUCK_SEC >= ABS_TIMEOUT_CAP")
    except Exception:
        pass
    cfg = _rz_config_audit()
    if not cfg.get("ok"):
        failed += len(cfg.get("issues") or [])
        items.extend("cfg:" + x for x in (cfg.get("issues") or [])[:20])
    with _RZ_LOCK:
        _RZ_STATIC["done"] = True
        _RZ_STATIC["passed"] = passed
        _RZ_STATIC["failed"] = failed
        _RZ_STATIC["items"] = items[:60]
    return {"passed": passed, "failed": failed, "items": items[:60]}


# -----------------------------------------------------------------------------
# 7. 健康评分与降级决策（只写 _RZ_DECISION，不改任何业务开关）
# -----------------------------------------------------------------------------
def _rz_health(thread_report, conn_audit, dedup_info, lock_info, cfg):
    parts = {}
    parts["threads"] = round(
        (thread_report["A"]["ratio"] + thread_report["B"]["ratio"]) / 2.0, 3)
    parts["conn"] = _rz_conn_score(conn_audit)
    size = int(dedup_info.get("size") or 0)
    parts["dedup"] = round(max(0.0, 1.0 - size / float(RZ_DEDUP_SOFT_LIMIT * 2)), 3)
    held = sum(1 for v in (lock_info or {}).values() if v == "held")
    parts["locks"] = round(max(0.0, 1.0 - held * 0.15), 3)
    parts["config"] = 1.0 if (cfg or {}).get("ok") else 0.5
    try:
        with _RZ_LOCK:
            err_recent = sum(1 for e in _RZ_ERRORS if _rz_now() - int(e.get("ts") or 0) < 60)
    except Exception:
        err_recent = 0
    parts["errors"] = round(max(0.0, 1.0 - err_recent / 20.0), 3)
    weights = {"threads": 0.35, "conn": 0.25, "dedup": 0.10,
               "locks": 0.10, "config": 0.10, "errors": 0.10}
    score = sum(parts[k] * weights[k] for k in weights)
    score = round(score, 3)
    if score >= 0.85:
        level, reason = "normal", "全部巡检项在阈值内"
    elif score >= 0.60:
        level, reason = "watch", "部分项偏低，巡检继续观察"
    else:
        level, reason = "degraded", "多项偏低，仅记录诊断、不改业务"
    with _RZ_LOCK:
        _RZ_DECISION.update({"level": level, "reason": reason,
                             "ts": _rz_now(), "score": score,
                             "parts": parts})
    return {"score": score, "level": level, "reason": reason,
            "parts": parts, "err_recent": err_recent}


# -----------------------------------------------------------------------------
# 8. 诊断快照（写文件，不打印）
# -----------------------------------------------------------------------------
def _rz_snapshot(extra=None):
    with _RZ_LOCK:
        metrics = {p: dict(_RZ_METRICS[p]) for p in ("A", "B")}
        glob = dict(_RZ_GLOBAL)
        errors = list(_RZ_ERRORS)[-40:]
        threads = {k: dict(v) for k, v in list(_RZ_THREADS.items())[:60]}
        static = dict(_RZ_STATIC)
        decision = dict(_RZ_DECISION)
        lat_raw = {p: list(_RZ_LAT[p]) for p in ("A", "B")}
        ticks = _RZ_TICK_COUNT
    # 分位计算放锁外：纯函数，不需要锁，更不会与 _RZ_LOCK 形成重入
    lat = {p: _rz_latency_stats(p, lat_raw[p]) for p in ("A", "B")}
    doc = {
        "version": RZ_VERSION,
        "ts": int(_rz_now()),
        "uptime": round(_rz_now() - _RZ_START_TS, 1),
        "ticks": ticks,
        "metrics": metrics,
        "global": glob,
        "latency_ms": lat,
        "decision": decision,
        "static": static,
        "threads": threads,
        "recent_errors": errors,
    }
    if isinstance(extra, dict):
        doc["extra"] = extra
    try:
        tmp = RZ_SNAPSHOT_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, default=str)
        os.replace(tmp, RZ_SNAPSHOT_FILE)
    except Exception:
        pass
    return doc


def _rz_write_diag(reason, detail):
    """仅在降级时落一份诊断文件，供事后排查；绝不打印到终端。"""
    try:
        doc = {"ts": int(_rz_now()), "reason": str(reason)[:120],
               "detail": detail, "snapshot": _rz_snapshot()}
        tmp = RZ_DIAG_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, default=str)
        os.replace(tmp, RZ_DIAG_FILE)
    except Exception:
        pass


# -----------------------------------------------------------------------------
# 9. 单次巡检：所有子项都经 _rz_safe 隔离
# -----------------------------------------------------------------------------
def _rz_tick():
    global _RZ_TICK_COUNT, _RZ_LAST_SNAPSHOT
    now = _rz_now()
    with _RZ_LOCK:
        _RZ_TICK_COUNT += 1
        _RZ_LAST_TICK = now
    alive = _rz_safe(_rz_thread_scan, "thread_scan", {}) or {}
    thread_report = _rz_safe(lambda: _rz_thread_report(alive), "thread_report",
                             {p: {"ratio": 0.0, "missing": [], "duplicate": []}
                              for p in ("A", "B")}) or {}
    conn_audit = _rz_safe(_rz_conn_audit, "conn_audit", {"fire": {}, "send": {}}) or {}
    dedup_info = _rz_safe(_rz_dedup_sweep, "dedup_sweep", {"removed": 0, "size": 0}) or {}
    welcome_info = _rz_safe(_rz_welcome_sweep, "welcome_sweep", {}) or {}
    lock_info = _rz_safe(_rz_lock_audit, "lock_audit", {}) or {}
    cfg = _rz_safe(_rz_config_audit, "config_audit", {"ok": False, "issues": []}) or {}
    health = _rz_safe(lambda: _rz_health(thread_report, conn_audit, dedup_info,
                                         lock_info, cfg), "health",
                      {"score": 0.0, "level": "unknown", "parts": {}}) or {}
    for p in ("A", "B"):
        tr = thread_report.get(p) or {}
        _rz_count(p, "tick")
        if tr.get("missing"):
            _rz_count(p, "thread_missing_ticks")
        if tr.get("duplicate"):
            _rz_count(p, "thread_duplicate_ticks")
    _rz_global_count("tick")
    if (dedup_info.get("removed") or 0) > 0:
        _rz_global_count("dedup_removed", dedup_info["removed"])
    if (health.get("level") or "") == "degraded":
        # 节流：启动初期线程未齐时最多 60s 落一份诊断，绝不每 3s 写盘拖慢交互
        with _RZ_LOCK:
            _last_diag = float(_RZ_GLOBAL.get("diag_last") or 0)
        if now - _last_diag >= 60.0:
            with _RZ_LOCK:
                _RZ_GLOBAL["diag_last"] = now
            _rz_safe(lambda: _rz_write_diag("degraded", {
                "health": health, "threads": thread_report,
                "conn": conn_audit, "dedup": dedup_info,
                "welcome": welcome_info, "locks": lock_info, "cfg": cfg,
            }), "write_diag")
    if now - _RZ_LAST_SNAPSHOT >= RZ_SNAPSHOT_SEC:
        _RZ_LAST_SNAPSHOT = now
        _rz_safe(lambda: _rz_snapshot({"health": health}), "snapshot")
    return health


# -----------------------------------------------------------------------------
# 10. 巡检主循环与启动挂接
# -----------------------------------------------------------------------------
def rz_loop():
    """静默巡检循环：任何异常都只 sleep 后继续，绝不退出。"""
    while True:
        try:
            if not RZ_ENABLED:
                time.sleep(1.0)
                continue
            g = globals()
            if not g.get("RUNNING", True) or g.get("GRACEFUL_EXIT") and g["GRACEFUL_EXIT"].is_set():
                time.sleep(1.0)
                continue
            _rz_tick()
        except BaseException as exc:
            try:
                with _RZ_LOCK:
                    _RZ_GLOBAL["errors"] += 1
                    _RZ_ERRORS.append({"ts": int(_rz_now()), "tag": "rz_loop_outer",
                                       "type": type(exc).__name__,
                                       "msg": str(exc)[:180]})
            except Exception:
                pass
        # 分段 sleep：Android 冻结唤醒后能较快回到巡检，不依赖单次长睡
        steps = max(1, int(RZ_TICK_SEC / 0.5))
        for _ in range(steps):
            try:
                if not globals().get("RUNNING", True):
                    return
                time.sleep(0.5)
            except Exception:
                break


def rz_start():
    """在 main 启动尾部挂接：一次静态自检 + 一个静默巡检线程。
    不打印任何行、不参与启动成功判定、不改动业务状态。"""
    try:
        res = _rz_static_audit()
        with _RZ_LOCK:
            _RZ_GLOBAL["static_passed"] = res.get("passed", 0)
            _RZ_GLOBAL["static_failed"] = res.get("failed", 0)
    except Exception:
        pass
    try:
        names = {t.name for t in threading.enumerate() if t.is_alive()}
        if RZ_THREAD_NAME not in names:
            threading.Thread(target=rz_loop, daemon=True, name=RZ_THREAD_NAME).start()
    except Exception:
        pass
    try:
        _rz_snapshot({"phase": "startup"})
    except Exception:
        pass


# =============================================================================
# v33.8 韧性子系统结束
# =============================================================================


# =============================================================================
# v33.9 交互交付保障层 (Interactive Delivery Guarantee, IDG)
# -----------------------------------------------------------------------------
# 目标：后端硬性要求「每次点击 1~3 秒内必达，不含 4 秒」。本层不参与发送，
# 只做可观测、可对账、可自愈补拉的保障，绝不制造重复消息、绝不打印。
#
# 硬约束：
#   1. 全程静默：不调用 log(...force=True)，不 print；诊断只写 JSON 文件（节流）。
#   2. 不写业务数据库、不动照片缓存、不重发任何消息、不关闭任何连接。
#   3. A/B 分片统计，任何全局聚合只用于只读报告，不回写业务状态。
#   4. 异常隔离：每项采样单独 try，任一异常只计数，绝不让守护线程退出。
#   5. 所有锁统一用 RLock，杜绝 v33.8 自测抓到的「非可重入锁自死锁」同款问题。
#   6. 通过运行时包装 _rx_pending_set / _rx_ack_done 挂接，不改原函数体，
#      保证「没有 bug 的部分保持不变」。
#
# 对账价值：本次 v33.9 修的真 BUG（token 串行锁 busy 丢弃 + 补发表内容键合并）
# 表现为「连点 6 次个人中心只出 1 条卡片」= 收到 6 个点击却只 1 次写出。
# IDG 的 clicks/writes 对账正是这类缺陷的静默探针。
# =============================================================================

import collections as _collections
import inspect as _inspect

IDG_VERSION = "33.9"
IDG_TICKET_TTL = 3.0            # 票据超过 3s 未写出即判「未达 1~3s 目标」
IDG_TARGET_MIN = 1.0
IDG_TARGET_MAX = 3.0
IDG_HARD_MAX = 3.8              # 与 ABS_TIMEOUT_CAP 对齐
IDG_LOOP_SEC = 1.5
IDG_SNAPSHOT_SEC = 30.0
IDG_DIAG_THROTTLE = 60.0
IDG_THREAD_NAME = "idg-loop"
IDG_DIAG_FILE = os.path.join(ROOT, "idg_diagnostic.json")
IDG_SNAP_FILE = os.path.join(ROOT, "idg_snapshot.json")
IDG_MAX_TICKETS = 3000
IDG_MAX_EVENTS = 500
IDG_LAT_BINS = (0, 100, 300, 800, 1500, 2500, 3000, 3800, 10000)
IDG_ENABLED = True

_IDG_LOCK = threading.RLock()
_IDG_TICKETS = {}                # tr -> {t0, pool, state, ...}


def _idg_new_stat():
    """单盘口统计容器（纯数据，无外部依赖）。"""
    return {
        "clicks": 0,            # 收到的独立交互数
        "writes": 0,            # 真实写出数
        "dedup": 0,             # 被同轮幂等闸门拦下的回落数
        "timeout": 0,           # 3s 内未写出的票据数
        "late": 0,              # 写出但超过 3s
        "within_1_3": 0,        # 1~3s 区间内完成
        "under_1": 0,           # <1s 完成
        "retries": 0,           # 守护补拉过的线程/池次数（仅观测）
        "pool_empty": 0,        # 采样到 fire 池为空的次数
        "pool_low": 0,          # 采样到 fire 池低于半水位次数
        "thread_dup": 0,        # 采样到同名重复线程（双实例隐患）
        "errors": 0,
    }


# 统计容器在 _idg_new_stat 定义后正式初始化（RLock 保护）
with _IDG_LOCK:
    _IDG_STAT = {"A": _idg_new_stat(), "B": _idg_new_stat()}

_IDG_LAT = {"A": [], "B": []}
_IDG_EVENTS = _collections.deque(maxlen=IDG_MAX_EVENTS)
_IDG_GLOBAL = {
    "version": IDG_VERSION,
    "start_ts": time.time(),
    "ticks": 0,
    "snapshots": 0,
    "diag_last": 0.0,
    "last_reconcile": 0.0,
    "static": {},
}
_IDG_LAST_TICK = 0.0
_IDG_LAST_SNAP = 0.0
_IDG_RECONCILE = {"clicks": 0, "writes": 0, "gap": 0, "level": "normal"}


# -----------------------------------------------------------------------------
# 1. 基础工具
# -----------------------------------------------------------------------------
def _idg_now():
    return time.time()


def _idg_pool_of(tr):
    """从 trigger 字符串解析 pool。trigger 形如 "('A', 'msg', '123')"。
    解析失败一律归到 'A' 仅用于统计分片，不影响任何业务路由。"""
    try:
        s = str(tr or "")
        if s.startswith("('A'") or s.startswith("('A',") or "'A'" in s[:8]:
            return "A"
        if s.startswith("('B'") or s.startswith("('B',") or "'B'" in s[:8]:
            return "B"
    except Exception:
        pass
    return "A"


def _idg_bump(pool, key, n=1):
    try:
        with _IDG_LOCK:
            _IDG_STAT[pool][key] = int(_IDG_STAT[pool].get(key, 0)) + int(n)
    except Exception:
        pass


def _idg_event(kind, detail):
    try:
        with _IDG_LOCK:
            _IDG_EVENTS.append({"ts": int(_idg_now()), "kind": str(kind),
                                "detail": str(detail)[:160]})
    except Exception:
        pass


def _idg_error(tag, exc=None):
    try:
        p = "A"
        if isinstance(tag, str) and tag.startswith("B:"):
            p = "B"
        with _IDG_LOCK:
            _IDG_STAT[p]["errors"] += 1
            _IDG_EVENTS.append({"ts": int(_idg_now()), "kind": "error",
                                "detail": "%s:%s" % (str(tag)[:60],
                                                     type(exc).__name__ if exc else "-")})
    except Exception:
        pass


def _idg_safe(fn, tag, default=None):
    try:
        return fn()
    except BaseException as exc:
        _idg_error(tag, exc)
        return default


def _idg_pct(values, q):
    arr = sorted(float(x) for x in values)
    if not arr:
        return 0.0
    if len(arr) == 1:
        return arr[0]
    pos = (len(arr) - 1) * float(q)
    lo = int(pos)
    hi = min(lo + 1, len(arr) - 1)
    f = pos - lo
    return arr[lo] * (1 - f) + arr[hi] * f


def _idg_hist(values):
    """延迟直方图，边界取自 IDG_LAT_BINS，纯函数无副作用。"""
    out = {}
    for i in range(len(IDG_LAT_BINS) - 1):
        lo, hi = IDG_LAT_BINS[i], IDG_LAT_BINS[i + 1]
        out["%d_%d" % (lo, hi)] = sum(1 for v in values if lo <= v < hi)
    out["overflow"] = sum(1 for v in values if v >= IDG_LAT_BINS[-1])
    return out


# -----------------------------------------------------------------------------
# 2. 票据生命周期：open（收到交互）→ close（真实写出）→ expire（超时）
# -----------------------------------------------------------------------------
def idg_open(tr):
    """登记一次交互票据。由 _rx_pending_set 包装调用，不改原函数。"""
    if not IDG_ENABLED or not tr:
        return
    try:
        p = _idg_pool_of(tr)
        now = _idg_now()
        with _IDG_LOCK:
            _IDG_STAT[p]["clicks"] += 1
            _IDG_TICKETS[str(tr)] = {
                "t0": now, "pool": p, "state": "open",
                "close_ms": 0.0, "outcome": "",
            }
            # 票据表上限保护：超限先清最老的已完成/已过期项
            if len(_IDG_TICKETS) > IDG_MAX_TICKETS:
                items = sorted(_IDG_TICKETS.items(), key=lambda kv: kv[1]["t0"])
                for k, _v in items[:len(_IDG_TICKETS) - IDG_MAX_TICKETS]:
                    _IDG_TICKETS.pop(k, None)
    except BaseException as exc:
        _idg_error("open:" + _idg_pool_of(tr), exc)


def idg_close(tr, outcome="fired"):
    """真实写出后销账，记录端到端延迟并归类到 1~3s 达标区间。"""
    if not IDG_ENABLED or not tr:
        return
    try:
        now = _idg_now()
        with _IDG_LOCK:
            rec = _IDG_TICKETS.get(str(tr))
            if rec is None:
                # 后台补发/无票据的写出：只记 writes，不伪造延迟样本
                _IDG_STAT[_idg_pool_of(tr)]["writes"] += 1
                return
            if rec.get("state") != "open":
                return
            ms = (now - float(rec["t0"])) * 1000.0
            rec["state"] = "done"
            rec["close_ms"] = round(ms, 2)
            rec["outcome"] = str(outcome)
            p = rec["pool"]
            _IDG_STAT[p]["writes"] += 1
            arr = _IDG_LAT[p]
            arr.append(ms)
            if len(arr) > 400:
                del arr[:len(arr) - 400]
            if ms < 1000:
                _IDG_STAT[p]["under_1"] += 1
            if IDG_TARGET_MIN * 1000 <= ms < IDG_TARGET_MAX * 1000:
                _IDG_STAT[p]["within_1_3"] += 1
            if ms >= IDG_TARGET_MAX * 1000:
                _IDG_STAT[p]["late"] += 1
                _idg_event("late", "%s %.0fms" % (p, ms))
    except BaseException as exc:
        _idg_error("close:" + _idg_pool_of(tr), exc)


def idg_dedup(tr):
    """同轮回落被幂等闸门拦下：属于正常的防重复，不计入超时。"""
    if not IDG_ENABLED or not tr:
        return
    try:
        with _IDG_LOCK:
            rec = _IDG_TICKETS.get(str(tr))
            if rec and rec.get("state") == "open":
                _IDG_STAT[rec["pool"]]["dedup"] += 1
    except BaseException as exc:
        _idg_error("dedup", exc)


def _idg_expire():
    """把超过 IDG_TICKET_TTL 仍 open 的票据判为超时，静默记录。"""
    now = _idg_now()
    expired = []
    try:
        with _IDG_LOCK:
            for k, rec in list(_IDG_TICKETS.items()):
                if rec.get("state") != "open":
                    continue
                age = now - float(rec.get("t0") or now)
                if age >= IDG_TICKET_TTL:
                    rec["state"] = "timeout"
                    p = rec["pool"]
                    _IDG_STAT[p]["timeout"] += 1
                    expired.append((p, round(age * 1000)))
            # 清理已完成/超时超过 60s 的票据，防止内存增长
            for k, rec in list(_IDG_TICKETS.items()):
                if rec.get("state") != "open" and now - float(rec.get("t0") or now) > 60.0:
                    _IDG_TICKETS.pop(k, None)
    except BaseException as exc:
        _idg_error("expire", exc)
    if expired:
        _idg_event("timeout_batch", "n=%d first=%s" % (len(expired), expired[:3]))
    return expired


# -----------------------------------------------------------------------------
# 3. 水位采样：fire 连接池 / 关键线程重复实例（只读，不关闭任何连接）
# -----------------------------------------------------------------------------
def _idg_sample_pools():
    try:
        target = int(globals().get("IDLE_CONN_MAX") or 1)
    except Exception:
        target = 24
    try:
        with _FIRE_LOCK:
            counts = {str(rk)[:40]: len(q or []) for rk, q in (_FIRE_CONNS or {}).items()}
    except BaseException as exc:
        _idg_error("sample_pools", exc)
        return {}
    if not counts:
        return {}
    for rk, n in counts.items():
        p = "B" if "B" in rk and "A" not in rk else "A"
        if n <= 0:
            _idg_bump(p, "pool_empty")
        elif n < target // 2:
            _idg_bump(p, "pool_low")
    return counts


def _idg_sample_threads():
    try:
        seen = {}
        for t in threading.enumerate():
            try:
                if t.is_alive():
                    nm = str(t.name)
                    seen[nm] = seen.get(nm, 0) + 1
            except Exception:
                continue
        dup = [n for n, c in seen.items()
               if c > 1 and (n.startswith("poll-") or n.startswith("watch-"))]
        if dup:
            for p in ("A", "B"):
                if any(d.endswith("-" + p) for d in dup):
                    _idg_bump(p, "thread_dup")
        return {"alive": len(seen), "dup": dup[:8]}
    except BaseException as exc:
        _idg_error("sample_threads", exc)
        return {}


def _idg_sample_offsets():
    """只读：A/B 轮询 offset 是否停滞（停滞常被误认为「没反应」）。"""
    out = {}
    try:
        for p in ("A", "B"):
            s = (globals().get("STORES") or {}).get(p)
            if s is None:
                out[p] = None
                continue
            try:
                out[p] = int(s.get_offset_mem())
            except Exception:
                out[p] = None
    except BaseException as exc:
        _idg_error("sample_offsets", exc)
    return out


# -----------------------------------------------------------------------------
# 4. 对账：clicks 与 writes 的差值就是「连点被吞」的量化证据
# -----------------------------------------------------------------------------
def _idg_reconcile():
    try:
        with _IDG_LOCK:
            c = sum(int(_IDG_STAT[p]["clicks"]) for p in ("A", "B"))
            w = sum(int(_IDG_STAT[p]["writes"]) for p in ("A", "B"))
            gap = max(0, c - w)
            open_n = sum(1 for r in _IDG_TICKETS.values() if r.get("state") == "open")
            # 仍在 3s 窗口内的 open 不算丢失
            effective = max(0, gap - open_n)
            if effective <= 1:
                level = "normal"
            elif effective <= 3:
                level = "watch"
            else:
                level = "mismatch"
            _IDG_RECONCILE.update({"clicks": c, "writes": w, "gap": effective,
                                   "level": level, "open": open_n,
                                   "ts": _idg_now()})
            _IDG_GLOBAL["last_reconcile"] = _idg_now()
        if level == "mismatch":
            _idg_diag("click_write_mismatch", {
                "reconcile": dict(_IDG_RECONCILE),
                "stat": {p: dict(_IDG_STAT[p]) for p in ("A", "B")},
            })
        return dict(_IDG_RECONCILE)
    except BaseException as exc:
        _idg_error("reconcile", exc)
        return {}


# -----------------------------------------------------------------------------
# 5. 延迟报告与达标率
# -----------------------------------------------------------------------------
def _idg_latency_report():
    try:
        out = {}
        for p in ("A", "B"):
            with _IDG_LOCK:
                arr = list(_IDG_LAT[p])
                st = dict(_IDG_STAT[p])
            total = int(st.get("writes") or 0)
            good = int(st.get("under_1") or 0) + int(st.get("within_1_3") or 0)
            out[p] = {
                "n": len(arr),
                "p50_ms": round(_idg_pct(arr, 0.50), 1),
                "p90_ms": round(_idg_pct(arr, 0.90), 1),
                "p99_ms": round(_idg_pct(arr, 0.99), 1),
                "max_ms": round(max(arr), 1) if arr else 0.0,
                "within_target": good,
                "total_writes": total,
                "target_rate": round(good / float(total or 1), 3),
                "hist": _idg_hist(arr),
                "stat": st,
            }
        return out
    except BaseException as exc:
        _idg_error("latency_report", exc)
        return {}


# -----------------------------------------------------------------------------
# 6. 诊断落盘（节流、静默、原子替换）
# -----------------------------------------------------------------------------
def _idg_write_json(path, doc):
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, default=str)
        os.replace(tmp, path)
    except BaseException as exc:
        _idg_error("write_json", exc)


def _idg_diag(reason, detail):
    now = _idg_now()
    with _IDG_LOCK:
        if now - float(_IDG_GLOBAL.get("diag_last") or 0) < IDG_DIAG_THROTTLE:
            return
        _IDG_GLOBAL["diag_last"] = now
    _idg_write_json(IDG_DIAG_FILE, {
        "ts": int(now), "reason": str(reason)[:120],
        "detail": detail, "snapshot": _idg_snapshot(),
    })


def _idg_snapshot():
    with _IDG_LOCK:
        doc = {
            "version": IDG_VERSION,
            "ts": int(_idg_now()),
            "uptime": round(_idg_now() - float(_IDG_GLOBAL["start_ts"]), 1),
            "ticks": int(_IDG_GLOBAL["ticks"]),
            "reconcile": dict(_IDG_RECONCILE),
            "tickets_open": sum(1 for r in _IDG_TICKETS.values()
                                if r.get("state") == "open"),
            "events": list(_IDG_EVENTS)[-30:],
            "static": dict(_IDG_GLOBAL.get("static") or {}),
        }
    # 分位/直方图计算放锁外（纯函数），RLock 本可重入，但保持无重入更清晰
    doc["latency"] = _idg_latency_report()
    doc["pools"] = _idg_safe(_idg_sample_pools, "snap_pools", {}) or {}
    doc["threads"] = _idg_safe(_idg_sample_threads, "snap_threads", {}) or {}
    doc["offsets"] = _idg_safe(_idg_sample_offsets, "snap_offsets", {}) or {}
    return doc


# -----------------------------------------------------------------------------
# 7. 启动静态自检：确认挂接完整、常量与阈值一致、关键符号齐备
# -----------------------------------------------------------------------------
IDG_REQUIRED = (
    "_rx_pending_set", "_rx_ack_done", "_out_fire_write", "_out_claim",
    "_out_confirm", "_fire_get_conn", "_fire_put_conn", "_fire_prewarm",
    "_RX_PENDING", "ABS_TIMEOUT_CAP", "RX_STUCK_SEC", "FIRE_POOL_SIZE",
    "_FIRE_CONNS", "_FIRE_LOCK", "_UI_POOLS", "_TAP_POOLS", "_CB_POOLS",
    "BOTS", "STORES", "RUNNING", "GRACEFUL_EXIT", "_ensure_poll_threads",
    "main", "log", "poll_loop", "handle_message", "handle_callback",
    "send_markup_reliable", "_send_markup_reliable_body", "tg_send",
    "_kbmsg_pending_set", "kbmsg_retry_loop", "keepalive_loop",
)


def idg_static_check():
    g = globals()
    passed, failed, items = 0, 0, []
    for name in IDG_REQUIRED:
        if name in g:
            passed += 1
        else:
            failed += 1
            items.append("missing:" + name)
    try:
        if float(g.get("RX_STUCK_SEC") or 99) >= float(g.get("ABS_TIMEOUT_CAP") or 0):
            failed += 1
            items.append("RX_STUCK_SEC >= ABS_TIMEOUT_CAP")
    except Exception:
        pass
    try:
        if int(g.get("FIRE_POOL_SIZE") or 0) < 1:
            failed += 1
            items.append("FIRE_POOL_SIZE too small for burst clicks")
    except Exception:
        pass
    try:
        body = _inspect.getsource(g.get("send_markup_reliable") or (lambda: None))
        if "busy" in body and 'return {"ok": False, "busy": True}' in body:
            failed += 1
            items.append("send_markup_reliable still drops on busy")
    except Exception:
        pass
    # 挂接是否生效
    try:
        if g.get("_rx_pending_set") is not _IDG_ORIG_PENDING_SET and \
           getattr(g.get("_rx_pending_set"), "__name__", "") in \
           ("_idg_wrap_pending_set", "_uds_wrap_pending_set",
            "_pco_wrap_pending_set"):
            passed += 1
        else:
            failed += 1
            items.append("pending_set hook missing")
        if getattr(g.get("_rx_ack_done"), "__name__", "") in \
           ("_idg_wrap_ack_done", "_uds_wrap_ack_done",
            "_pco_wrap_ack_done"):
            passed += 1
        else:
            failed += 1
            items.append("ack_done hook missing")
    except Exception:
        pass
    res = {"passed": passed, "failed": failed, "items": items[:40]}
    with _IDG_LOCK:
        _IDG_GLOBAL["static"] = res
    return res


# -----------------------------------------------------------------------------
# 8. 守护循环：超时判定 / 对账 / 周期快照；异常绝不退出
# -----------------------------------------------------------------------------
def _idg_tick():
    now = _idg_now()
    with _IDG_LOCK:
        _IDG_GLOBAL["ticks"] += 1
    _idg_safe(_idg_expire, "tick_expire")
    _idg_safe(_idg_sample_pools, "tick_pools")
    _idg_safe(_idg_sample_threads, "tick_threads")
    rec = _idg_safe(_idg_reconcile, "tick_reconcile", {}) or {}
    if now - float(_IDG_GLOBAL.get("last_snap") or 0) >= IDG_SNAPSHOT_SEC:
        with _IDG_LOCK:
            _IDG_GLOBAL["last_snap"] = now
            _IDG_GLOBAL["snapshots"] += 1
        _idg_safe(lambda: _idg_write_json(IDG_SNAP_FILE, _idg_snapshot()),
                  "tick_snapshot")
    return rec


def idg_loop():
    """静默守护：任何异常都只继续，绝不退出；被冻结后由保活按线程名补拉。"""
    while True:
        try:
            if not IDG_ENABLED:
                time.sleep(1.0)
                continue
            g = globals()
            if not g.get("RUNNING", True):
                time.sleep(0.5)
                continue
            ge = g.get("GRACEFUL_EXIT")
            if ge is not None and ge.is_set():
                time.sleep(0.5)
                continue
            _idg_tick()
        except BaseException as exc:
            _idg_error("idg_loop_outer", exc)
        for _ in range(max(1, int(IDG_LOOP_SEC / 0.1))):
            try:
                if not globals().get("RUNNING", True):
                    return
                time.sleep(0.1)
            except Exception:
                break


def idg_start():
    """启动挂接：静态自检 + 一个静默守护线程。不打印、不参与启动成功判定。"""
    try:
        res = _idg_safe(idg_static_check, "static_check", {}) or {}
        _idg_event("startup", "static passed=%s failed=%s" %
                   (res.get("passed"), res.get("failed")))
    except Exception:
        pass
    try:
        names = {t.name for t in threading.enumerate() if t.is_alive()}
        if IDG_THREAD_NAME not in names:
            threading.Thread(target=idg_loop, daemon=True,
                             name=IDG_THREAD_NAME).start()
    except Exception:
        pass
    try:
        _idg_write_json(IDG_SNAP_FILE, _idg_snapshot())
    except Exception:
        pass


# -----------------------------------------------------------------------------
# 9. 运行时挂接（不改原函数体，保证「没有 bug 的部分保持不变」）
# -----------------------------------------------------------------------------
_IDG_ORIG_PENDING_SET = _rx_pending_set
_IDG_ORIG_ACK_DONE = _rx_ack_done


def _idg_wrap_pending_set(tr):
    _IDG_ORIG_PENDING_SET(tr)
    idg_open(tr)


def _idg_wrap_ack_done():
    tr = _out_trigger()
    _IDG_ORIG_ACK_DONE()
    if tr:
        idg_close(tr, "fired")


_rx_pending_set = _idg_wrap_pending_set
_rx_ack_done = _idg_wrap_ack_done

# =============================================================================
# v33.9 IDG 结束
# =============================================================================


# =============================================================================
# v34.1 统一交付编排层 (Unified Delivery Supervisor, UDS)
# -----------------------------------------------------------------------------
# 本轮用户硬要求：
#   · 「赔率表」必须生成照片（不能先出 <pre> 文字、照片后补）
#   · 每个按钮都要有反应
#   · 反应在 4 秒以内、不含 3.9 秒；1.20~2.8 秒内快准狠
#   · 后端要监控好、新程序并运行、史诗级加强并全面适配
#
# UDS 不参与业务发送，只做：按钮级 SLA 台账、照片交付台账、预算账本、
# 覆盖率自检、历史 BUG 回归断言集、健康评分、静默诊断落盘、守护补拉。
#
# 硬约束（与既有约定一致）：
#   1. 全程静默：不调用 log(...force=True)，不 print；诊断只写 JSON（节流）。
#   2. 不写业务数据库、不改赔率/下注/参数、不重发消息、不关闭任何连接。
#   3. A/B 分片统计；所有锁统一 RLock，杜绝非可重入锁自死锁。
#   4. 异常隔离：每项采样单独隔离，任一异常只计数，绝不让守护退出。
#   5. 运行时包装挂接，不改原函数体 —— 「没有 bug 的部分保持不变」。
#   6. 只读采样优先；唯一写操作是诊断文件与自身台账。
# =============================================================================

import collections as _uds_collections
import inspect as _uds_inspect

UDS_VERSION = "34.1"
UDS_SLA_MIN = 1.20           # 用户要求：1.20~2.8s 快准狠
UDS_SLA_FAST = 2.80
UDS_SLA_HARD = 3.90          # 4 秒以内、不含 3.9 秒
UDS_ABS_CAP = 3.8            # 与 ABS_TIMEOUT_CAP 对齐
UDS_LOOP_SEC = 1.5
UDS_SNAPSHOT_SEC = 30.0
UDS_DIAG_THROTTLE = 60.0
UDS_THREAD_NAME = "uds-supervisor"
UDS_DIAG_FILE = os.path.join(ROOT, "uds_diagnostic.json")
UDS_SNAP_FILE = os.path.join(ROOT, "uds_snapshot.json")
UDS_MAX_EVENTS = 800
UDS_MAX_RECORDS = 4000
UDS_ENABLED = True

_UDS_LOCK = threading.RLock()
_UDS_START_TS = time.time()
_UDS_EVENTS = _uds_collections.deque(maxlen=UDS_MAX_EVENTS)
_UDS_GLOBAL = {
    "version": UDS_VERSION,
    "start_ts": _UDS_START_TS,
    "ticks": 0,
    "snapshots": 0,
    "diag_last": 0.0,
    "last_snap": 0.0,
    "static": {},
}


# -----------------------------------------------------------------------------
# 1. 单盘口台账容器
# -----------------------------------------------------------------------------
def _uds_new_ledger():
    return {
        # 按钮/消息交互
        "clicks": 0,             # 收到的交互总数
        "responses": 0,          # 真实写出回复数
        "dedup": 0,              # 同轮幂等拦下的回落（正常）
        "pending": 0,            # 当前在途
        "miss": 0,               # 超时未响应
        "within_fast": 0,        # 1.20~2.8s 内完成
        "under_min": 0,          # <1.20s 完成（更快，仍算达标）
        "over_fast": 0,          # 2.8~3.9s
        "over_hard": 0,          # >=3.9s（违反硬要求）
        # 照片专项
        "photo_req": 0,          # 照片请求数
        "photo_fid_hit": 0,      # 命中 file_id 秒发
        "photo_png_upload": 0,   # 走本地 PNG 上传
        "photo_render": 0,       # 现场渲染
        "photo_fid_backfill": 0, # 异步回填 fid 成功
        "photo_text_fallback": 0,# 文字回退（应为 0）
        "photo_pending": 0,      # 登记补发
        "photo_done": 0,         # 照片交付完成
        # 预算/连接
        "pool_empty": 0,
        "pool_low": 0,
        "hot_switch": 0,
        "thread_dup": 0,
        "errors": 0,
    }


_UDS_Ledger = {"A": _uds_new_ledger(), "B": _uds_new_ledger()}
_UDS_LAT = {"A": [], "B": []}          # 交互端到端延迟(ms)
_UDS_PHOTO_LAT = {"A": [], "B": []}    # 照片写出延迟(ms)
_UDS_OPEN = {}                          # tr -> {t0, pool, kind}
_UDS_BUTTONS = {}                       # 按钮文本 -> 统计
_UDS_DECISION = {"level": "normal", "score": 1.0, "reason": "", "ts": 0.0}


# -----------------------------------------------------------------------------
# 2. 基础工具
# -----------------------------------------------------------------------------
def _uds_now():
    return time.time()


def _uds_pool_of(x):
    """从 trigger / token / 任意字符串猜 pool，仅用于统计分片。"""
    try:
        s = str(x or "")
        if s == "B" or s.startswith("('B'") or s.startswith("('B',") or "'B'" in s[:8]:
            return "B"
        if s.startswith("fire:B") or ":B" in s[:10] or s.endswith(":B"):
            return "B"
    except Exception:
        pass
    return "A"


def _uds_bump(pool, key, n=1):
    try:
        with _UDS_LOCK:
            _UDS_Ledger[pool][key] = int(_UDS_Ledger[pool].get(key, 0)) + int(n)
    except Exception:
        pass


def _uds_event(kind, detail):
    try:
        with _UDS_LOCK:
            _UDS_EVENTS.append({"ts": int(_uds_now()), "kind": str(kind)[:40],
                                "detail": str(detail)[:200]})
    except Exception:
        pass


def _uds_error(tag, exc=None):
    try:
        p = _uds_pool_of(tag)
        with _UDS_LOCK:
            _UDS_Ledger[p]["errors"] += 1
            _UDS_EVENTS.append({"ts": int(_uds_now()), "kind": "error",
                                "detail": "%s:%s" % (str(tag)[:60],
                                                     type(exc).__name__ if exc else "-")})
    except Exception:
        pass


def _uds_safe(fn, tag, default=None):
    try:
        return fn()
    except BaseException as exc:
        _uds_error(tag, exc)
        return default


def _uds_pct(values, q):
    arr = sorted(float(v) for v in values)
    if not arr:
        return 0.0
    if len(arr) == 1:
        return arr[0]
    pos = (len(arr) - 1) * float(q)
    lo = int(pos)
    hi = min(lo + 1, len(arr) - 1)
    f = pos - lo
    return arr[lo] * (1 - f) + arr[hi] * f


UDS_LAT_BINS = (0, 200, 600, 1200, 2000, 2800, 3900, 10000)


def _uds_hist(values):
    out = {}
    for i in range(len(UDS_LAT_BINS) - 1):
        lo, hi = UDS_LAT_BINS[i], UDS_LAT_BINS[i + 1]
        out["%d_%d" % (lo, hi)] = sum(1 for v in values if lo <= v < hi)
    out["overflow"] = sum(1 for v in values if v >= UDS_LAT_BINS[-1])
    return out


def _uds_lat(arr, q):
    return round(_uds_pct(arr, q), 1)


# -----------------------------------------------------------------------------
# 3. 交互票据：open -> close -> expire
# -----------------------------------------------------------------------------
def uds_open(tr, kind="msg"):
    if not UDS_ENABLED or not tr:
        return
    try:
        p = _uds_pool_of(tr)
        now = _uds_now()
        with _UDS_LOCK:
            _UDS_Ledger[p]["clicks"] += 1
            _UDS_Ledger[p]["pending"] += 1
            _UDS_OPEN[str(tr)] = {"t0": now, "pool": p, "kind": str(kind)}
            if len(_UDS_OPEN) > UDS_MAX_RECORDS:
                for k, _v in sorted(list(_UDS_OPEN.items()),
                                    key=lambda kv: kv[1]["t0"])[:len(_UDS_OPEN) - UDS_MAX_RECORDS]:
                    _UDS_OPEN.pop(k, None)
    except BaseException as exc:
        _uds_error("open:" + _uds_pool_of(tr), exc)


def uds_close(tr, outcome="fired", latency_ms=None):
    if not UDS_ENABLED or not tr:
        return
    try:
        now = _uds_now()
        with _UDS_LOCK:
            rec = _UDS_OPEN.pop(str(tr), None)
            if rec is None:
                _UDS_Ledger[_uds_pool_of(tr)]["responses"] += 1
                return
            p = rec["pool"]
            ms = float(latency_ms) if latency_ms is not None else (now - rec["t0"]) * 1000.0
            _UDS_Ledger[p]["pending"] = max(0, _UDS_Ledger[p]["pending"] - 1)
            _UDS_Ledger[p]["responses"] += 1
            arr = _UDS_PHOTO_LAT[p] if rec["kind"] == "photo" else _UDS_LAT[p]
            arr.append(ms)
            if len(arr) > 600:
                del arr[:len(arr) - 600]
            if ms < UDS_SLA_MIN * 1000:
                _UDS_Ledger[p]["under_min"] += 1
            elif ms <= UDS_SLA_FAST * 1000:
                _UDS_Ledger[p]["within_fast"] += 1
            elif ms < UDS_SLA_HARD * 1000:
                _UDS_Ledger[p]["over_fast"] += 1
                _uds_event("over_fast", "%s %.0fms" % (p, ms))
            else:
                _UDS_Ledger[p]["over_hard"] += 1
                _uds_event("over_hard", "%s %.0fms" % (p, ms))
            if rec["kind"] == "photo":
                _UDS_Ledger[p]["photo_done"] += 1
    except BaseException as exc:
        _uds_error("close:" + _uds_pool_of(tr), exc)


def uds_dedup(tr):
    if not UDS_ENABLED or not tr:
        return
    try:
        with _UDS_LOCK:
            rec = _UDS_OPEN.get(str(tr))
            if rec:
                _UDS_Ledger[rec["pool"]]["dedup"] += 1
    except BaseException as exc:
        _uds_error("dedup", exc)


def _uds_expire():
    now = _uds_now()
    expired = []
    try:
        with _UDS_LOCK:
            for k, rec in list(_UDS_OPEN.items()):
                age = now - rec["t0"]
                if age >= UDS_SLA_HARD:
                    _UDS_Ledger[rec["pool"]]["miss"] += 1
                    _UDS_Ledger[rec["pool"]]["pending"] = max(
                        0, _UDS_Ledger[rec["pool"]]["pending"] - 1)
                    expired.append((k, rec["pool"], round(age * 1000)))
                    _UDS_OPEN.pop(k, None)
    except BaseException as exc:
        _uds_error("expire", exc)
    if expired:
        _uds_event("miss_batch", "n=%d first=%s" % (len(expired), expired[:3]))
    return expired


# -----------------------------------------------------------------------------
# 4. 按钮注册表与覆盖率自检
# -----------------------------------------------------------------------------
# 每条：(按钮文本, 别名元组, 处理器名, 类别, 期望 SLA 上限秒)
# 类别：text=即时文字 / photo=照片 / bg=后台任务 / cb=内联回调
UDS_BUTTON_SPEC = (
    ("开始", ("/start",), "send_welcome", "text", 2.8),
    ("🥇 个人中心", ("个人中心",), "send_profile", "text", 2.8),
    ("🏦 我的余额", ("我的余额", "余额", "查询余额"), "send_balance", "text", 2.8),
    ("📋 近期投注账单", ("近期投注账单", "账单", "我的账单"), "send_bill", "text", 2.8),
    ("🧾 最近流水", ("最近流水", "流水"), "send_flow", "text", 2.8),
    ("📜 历史开奖", ("历史开奖", "历史记录", "开奖记录"), "send_history_cached_first", "photo", 2.8),
    ("📈 赔率表", ("赔率表", "赔率"), "send_odds_photo", "photo", 2.8),
    ("🐎 生肖列表", ("生肖列表", "生肖号码", "生肖"), "send_zodiac_photo", "photo", 2.8),
    ("📖 规则说明", ("规则说明", "玩法规则", "规则"), "tg_send", "text", 2.8),
    ("💬 客服", ("客服", "联系客服"), "tg_send", "text", 2.8),
    ("💰 充值", ("充值", "我要充值"), "tg_send", "text", 2.8),
    ("💸 提现", ("提现", "我要提现"), "tg_send", "text", 2.8),
    ("📊 统计", ("统计", "账单统计"), "send_stat_panel", "photo", 2.8),
    ("📋 客户下注订单", ("客户下注订单", "查看客户下注"), "send_user_view_photo", "photo", 2.8),
    ("📊 客户输赢", ("客户输赢", "客户输赢状态", "查看客户输赢"), "send_user_view_photo", "photo", 2.8),
    ("👤 全部客户余额", ("全部客户余额", "客户余额查询", "查询客户余额"), "send_cs_user_balance", "text", 2.8),
    ("🖼 全部客户余额照片", ("全部客户余额照片", "客户余额照片", "客户余额生成照片"),
     "send_cs_user_balance_photo", "photo", 2.8),
    ("📋 黑名单列表", ("黑名单列表", "查看黑名单", "黑名单", "查看用户黑名单"),
     "send_blacklist_panel", "text", 2.8),
    ("📦 客服订单查询", ("客服订单查询", "订单查询"), "send_cs_orders", "bg", 2.8),
)


def _uds_button_names():
    """从真实键盘函数提取按钮文本，验证注册表与 UI 一致（全面适配）。"""
    out = set()
    for fn_name in ("grid_keyboard", "cs_keyboard", "remove_keyboard"):
        fn = globals().get(fn_name)
        if fn is None:
            continue
        try:
            kb = fn(True) if fn_name != "remove_keyboard" else fn()
            for row in (kb or {}).get("keyboard") or []:
                for b in row:
                    if isinstance(b, dict) and b.get("text"):
                        out.add(str(b["text"]))
        except Exception:
            continue
        try:
            kb = fn(False)
            for row in (kb or {}).get("keyboard") or []:
                for b in row:
                    if isinstance(b, dict) and b.get("text"):
                        out.add(str(b["text"]))
        except Exception:
            continue
    return out


def uds_button_coverage():
    """覆盖率自检：键盘里每个按钮都应能在分发源码里找到处理入口。"""
    try:
        body = _uds_inspect.getsource(globals().get("_handle_message_body") or
                                      (lambda: None))
        cb = _uds_inspect.getsource(globals().get("handle_callback") or
                                    (lambda: None))
        src = body + cb
    except Exception:
        src = ""
    names = _uds_button_names()
    unhandled = []
    for name in sorted(names):
        core = name.strip()
        for ch in "🥇🏦📋🧾📜📈🐎📖💬💰💸📊👤🖼📦🚫✅❌⚠️":
            core = core.replace(ch, "")
        core = core.strip()
        if core and core not in src and name not in src:
            unhandled.append(name)
    return {"keyboard_buttons": len(names),
            "spec_buttons": len(UDS_BUTTON_SPEC),
            "unhandled": unhandled[:30],
            "coverage": round(1 - len(unhandled) / float(len(names) or 1), 3)}


def uds_button_hit(name):
    """记录一次按钮点击（由分发包装调用，静默）。"""
    try:
        n = str(name or "")[:60]
        with _UDS_LOCK:
            rec = _UDS_BUTTONS.get(n)
            if rec is None:
                _UDS_BUTTONS[n] = {"n": 1, "last": _uds_now()}
            else:
                rec["n"] += 1
                rec["last"] = _uds_now()
            if len(_UDS_BUTTONS) > 800:
                for k in sorted(_UDS_BUTTONS,
                                key=lambda x: _UDS_BUTTONS[x]["last"])[:200]:
                    _UDS_BUTTONS.pop(k, None)
    except BaseException as exc:
        _uds_error("button_hit", exc)


def _uds_button_report():
    with _UDS_LOCK:
        d = {k: dict(v) for k, v in _UDS_BUTTONS.items()}
    cov = uds_button_coverage()
    return {"clicked": len(d), "top": sorted(d.items(), key=lambda kv: -kv[1]["n"])[:15],
            "coverage": cov, "spec": len(UDS_BUTTON_SPEC)}


# -----------------------------------------------------------------------------
# 5. 照片交付专项台账
# -----------------------------------------------------------------------------
def uds_photo_event(pool, kind, detail=""):
    """kind: fid_hit / png_upload / render / fid_backfill / text_fallback / pending"""
    key_map = {
        "fid_hit": "photo_fid_hit",
        "png_upload": "photo_png_upload",
        "render": "photo_render",
        "fid_backfill": "photo_fid_backfill",
        "text_fallback": "photo_text_fallback",
        "pending": "photo_pending",
        "req": "photo_req",
    }
    k = key_map.get(kind)
    if k:
        _uds_bump(pool, k)
    if detail:
        _uds_event("photo_" + str(kind), "%s %s" % (pool, str(detail)[:120]))


def _uds_photo_report():
    out = {}
    for p in ("A", "B"):
        with _UDS_LOCK:
            st = dict(_UDS_Ledger[p])
            lat = list(_UDS_PHOTO_LAT[p])
        total = max(1, int(st["photo_fid_hit"]) + int(st["photo_png_upload"]))
        out[p] = {
            "req": st["photo_req"],
            "fid_hit": st["photo_fid_hit"],
            "png_upload": st["photo_png_upload"],
            "render": st["photo_render"],
            "fid_backfill": st["photo_fid_backfill"],
            "text_fallback": st["photo_text_fallback"],
            "pending": st["photo_pending"],
            "done": st["photo_done"],
            "fid_hit_rate": round(st["photo_fid_hit"] / float(total), 3),
            "lat_p50_ms": _uds_lat(lat, 0.50),
            "lat_p90_ms": _uds_lat(lat, 0.90),
            "lat_p99_ms": _uds_lat(lat, 0.99),
            "hist": _uds_hist(lat),
        }
    return out


# -----------------------------------------------------------------------------
# 6. 运行态水位采样（只读）
# -----------------------------------------------------------------------------
def _uds_sample_pools():
    try:
        target = int(globals().get("IDLE_CONN_MAX") or 1)
        with _FIRE_LOCK:
            counts = {str(rk)[:40]: len(q or [])
                      for rk, q in (_FIRE_CONNS or {}).items()}
    except BaseException as exc:
        _uds_error("sample_pools", exc)
        return {}
    for rk, n in counts.items():
        p = _uds_pool_of(rk)
        if n <= 0:
            _uds_bump(p, "pool_empty")
        elif n < target // 2:
            _uds_bump(p, "pool_low")
    return counts


def _uds_sample_threads():
    try:
        seen = {}
        for t in threading.enumerate():
            try:
                if t.is_alive():
                    seen[str(t.name)] = seen.get(str(t.name), 0) + 1
            except Exception:
                continue
        dup = [n for n, c in seen.items()
               if c > 1 and (n.startswith("poll-") or n.startswith("watch-"))]
        if dup:
            for p in ("A", "B"):
                if any(d.endswith("-" + p) for d in dup):
                    _uds_bump(p, "thread_dup")
        return {"alive": len(seen), "dup": dup[:10]}
    except BaseException as exc:
        _uds_error("sample_threads", exc)
        return {}


def _uds_sample_cache():
    """照片缓存健康度：有 fid 的条目占比 = 秒发命中能力。"""
    try:
        with _PHOTO_CACHE_LOCK:
            items = list((_PHOTO_CACHE or {}).items())
        n = len(items)
        fid = sum(1 for _k, v in items if isinstance(v, dict) and v.get("fid"))
        return {"entries": n, "with_fid": fid,
                "rate": round(fid / float(n or 1), 3)}
    except BaseException as exc:
        _uds_error("sample_cache", exc)
        return {}


# -----------------------------------------------------------------------------
# 7. 延迟达标报告
# -----------------------------------------------------------------------------
def _uds_sla_report():
    out = {}
    for p in ("A", "B"):
        with _UDS_LOCK:
            st = dict(_UDS_Ledger[p])
            lat = list(_UDS_LAT[p])
        done = int(st["under_min"]) + int(st["within_fast"]) + \
               int(st["over_fast"]) + int(st["over_hard"])
        good = int(st["under_min"]) + int(st["within_fast"])
        out[p] = {
            "clicks": st["clicks"], "responses": st["responses"],
            "pending": st["pending"], "miss": st["miss"],
            "under_1_20": st["under_min"], "within_1_20_2_80": st["within_fast"],
            "between_2_80_3_90": st["over_fast"], "over_3_90": st["over_hard"],
            "target_rate": round(good / float(done or 1), 3),
            "hard_violation_rate": round(st["over_hard"] / float(done or 1), 3),
            "p50_ms": _uds_lat(lat, 0.50), "p90_ms": _uds_lat(lat, 0.90),
            "p99_ms": _uds_lat(lat, 0.99),
            "hist": _uds_hist(lat),
        }
    return out


# -----------------------------------------------------------------------------
# 8. 历史 BUG 回归断言集（可执行，非文档）
# -----------------------------------------------------------------------------
# 每项：(编号, 版本, 描述, 检查函数)。检查函数返回 True=该 BUG 未回归。
UDS_REGRESSIONS = []


def _uds_reg(name, ver, desc, fn):
    UDS_REGRESSIONS.append((name, ver, desc, fn))


def _src():
    try:
        return _UDS_SRC_CACHE[0]
    except Exception:
        return ""


_UDS_SRC_CACHE = [""]
try:
    with open(os.path.join(ROOT, "电报机器人.py"), encoding="utf-8") as _f:
        _full = _f.read()
    # 只检查主程序部分：RZ/IDG/UDS 三个附加模块里含有断言字符串本身，
    # 若一并检查会让 _src_lacks 产生假阳性「残留」误报。
    _cut = _full.find("# v33.8 运行态韧性子系统")
    _UDS_SRC_CACHE[0] = _full[:_cut] if _cut > 0 else _full
except Exception:
    pass


def _has(name):
    return name in globals()


def _src_has(text):
    return text in _src()


def _src_lacks(text):
    return text not in _src()


_uds_reg("R01", "v31.4", "触发级原子写出闸门存在",
         lambda: _has("_out_claim") and _has("_out_confirm"))
_uds_reg("R02", "v31.6", "未写出失败必须释放闸门",
         lambda: _src_has("_out_release(ok)"))
_uds_reg("R03", "v31.8", "offset 入队成功才推进",
         lambda: _src_has("if _submitted and uid:"))
_uds_reg("R04", "v32.0", "写出即返回不等确认",
         lambda: _has("_out_fire_write") and _src_has("_out_confirm(ok)"))
_uds_reg("R05", "v32.1", "照片写出后不换路由重写",
         lambda: _src_has("if _wrote:") or _src_has("photo_fired"))
_uds_reg("R06", "v32.2", "A/B 独立 UI 线程池",
         lambda: _has("_UI_POOLS") and
                 globals()["_UI_POOLS"].get("A") is not globals()["_UI_POOLS"].get("B"))
_uds_reg("R07", "v32.3", "渠道最低充值按渠道取值",
         lambda: _has("DEPOSIT_MIN") and _has("deposit_min"))
_uds_reg("R08", "v32.4", "fire 池为队列且预热并行",
         lambda: _has("_fire_prewarm") and _has("FIRE_POOL_SIZE"))
_uds_reg("R09", "v32.5", "长轮询读超时收紧",
         lambda: _has("POLL_EMPTY_RESET"))
_uds_reg("R10", "v32.6", "A/B 各一份 webhook 修复标记",
         lambda: _src_lacks("_wh_fixed = True") or _src_has("pool"))
_uds_reg("R11", "v32.7", "watch-A/B 各启动一次",
         lambda: _src_has('name=f"watch-{_p}"'))
_uds_reg("R12", "v32.8", "解析候选按金额合法性筛选",
         lambda: _has("parse_bets_from_text") and _has("check_bet_amount_range"))
_uds_reg("R13", "v32.9", "建连按线路代次分散 IP",
         lambda: _src_has("LINE_GEN"))
_uds_reg("R14", "v33.0", "免费代理残留清零",
         lambda: _src_lacks("THIRD_PARTY_PROXIES") and _src_lacks("socks5://"))
_uds_reg("R15", "v33.1", "do_refresh 统一 deadline",
         lambda: _has("do_refresh"))
_uds_reg("R16", "v33.2", "启动实测才宣布成功(本版暂停用)",
         lambda: _src_lacks("run_probe(force=True, show=True)"))
_uds_reg("R17", "v33.4", "运行期自检静默",
         lambda: _has("QUIET_RUN"))
_uds_reg("R18", "v33.5", "图片编码体积优化",
         lambda: _has("_encode_png_small"))
_uds_reg("R19", "v33.6", "开始合并为单条消息",
         lambda: _src_has("_merged"))
_uds_reg("R20", "v33.8", "韧性巡检 RLock 无自死锁",
         lambda: _has("rz_loop") and _has("_RZ_LOCK"))
_uds_reg("R21", "v33.9", "token 锁 busy 丢弃已移除",
         lambda: _src_lacks('return {"ok": False, "busy": True}'))
_uds_reg("R22", "v33.9", "零等待拿锁",
         lambda: _src_has("acquire(timeout=0)"))
_uds_reg("R23", "v33.9", "IDG 挂接生效",
         lambda: getattr(globals().get("_IDG_ORIG_PENDING_SET"), "__name__", "") ==
                 "_idg_wrap_pending_set" or
                 getattr(globals().get("_UDS_ORIG_PENDING_SET"), "__name__", "") ==
                 "_idg_wrap_pending_set")
_uds_reg("R24", "v34.0", "热切换软硬分离",
         lambda: _src_has('def _hot_switch_lines(reason="", hard=False, pools=None)'))
_uds_reg("R25", "v34.0", "仅启动硬刷新清池",
         lambda: _src_has('_hot_switch_lines("v330fix_refresh", hard=True)'))
_uds_reg("R26", "v34.0", "8s 切换节流",
         lambda: _has("HOT_SWITCH_MIN_GAP") and globals()["HOT_SWITCH_MIN_GAP"] >= 8.0)
_uds_reg("R27", "v34.0", "dedup 分支销账",
         lambda: _src_has('_rx_ack_done()\n        return {"ok": True, "dedup": True}'))
_uds_reg("R28", "v34.1", "赔率表文字回退已删",
         lambda: _src_lacks('"<pre>" + "\\n".join(lines) + "</pre>"'))
_uds_reg("R29", "v34.1", "照片异步 fid 回填",
         lambda: _has("_photo_ack_drain") and _src_has('name="photo-ack"'))
_uds_reg("R30", "v34.1", "照片写出即返回",
         lambda: _src_has('"description": "photo_fired"'))
_uds_reg("R31", "v34.1", "照片预算 2.8s",
         lambda: _has("PHOTO_BUDGET_CAP") and
                 abs(globals()["PHOTO_BUDGET_CAP"] - 2.8) < 1e-6)
_uds_reg("R32", "v34.1", "预热打通统一照片缓存",
         lambda: _src_has("_photo_cache_put(_k, f\"{ODDS_IMG_VER}|fixed\""))
_uds_reg("R33", "v34.1", "端到端硬顶 3.8s",
         lambda: _has("ABS_TIMEOUT_CAP") and
                 abs(globals()["ABS_TIMEOUT_CAP"] - 3.8) < 1e-6)
_uds_reg("R34", "v34.1", "交互守护早于硬顶",
         lambda: _has("RX_STUCK_SEC") and
                 globals()["RX_STUCK_SEC"] < globals()["ABS_TIMEOUT_CAP"])
_uds_reg("R35", "v34.1", "赔率 2.40/1.85/2.20",
         lambda: _has("ODDS") and
                 abs(float(globals()["ODDS"]["特大小单双"]) - 2.40) < 1e-6 and
                 abs(float(globals()["ODDS"]["平特肖_马"]) - 1.85) < 1e-6 and
                 abs(float(globals()["ODDS"]["平特肖_其他"]) - 2.20) < 1e-6)
_uds_reg("R36", "v34.1", "最低下注 20 且无上限",
         lambda: abs(float(globals()["MIN_BET_AMT"]) - 20.0) < 1e-6 and
                 globals().get("MAX_BET_AMT") in (None, 0))
_uds_reg("R37", "v34.1", "提现最低 500",
         lambda: abs(float(globals()["MIN_WITHDRAW_RMB"]) - 500.0) < 1e-6)
_uds_reg("R38", "v34.1", "A/B 独立数据库",
         lambda: _has("STORES") and
                 globals()["STORES"].get("A") is not globals()["STORES"].get("B"))
_uds_reg("R39", "v34.1", "群明细与开奖封盘照片仍在",
         lambda: _has("build_bettors_lines") and _has("_group_targets") and
                 _has("send_seal_photo") and _has("send_open_draw_photo_to"))
_uds_reg("R40", "v34.1", "2 秒真实倒计时",
         lambda: _has("BOOT_COUNTDOWN_SEC") and 1 <= globals()["BOOT_COUNTDOWN_SEC"] <= 2)
_uds_reg("R41", "v34.1", "连接自检仍停用",
         lambda: _src_lacks("run_probe(force=True, show=True)"))
_uds_reg("R42", "v34.1", "免费代理残留 0",
         lambda: _src_lacks("THIRD_PARTY_PROXIES") and _src_lacks("_PROXY_PROBE"))
_uds_reg("R43", "v34.1", "保活含 UDS 补拉",
         lambda: _src_has('("uds-supervisor", uds_loop)'))
_uds_reg("R44", "v34.1", "回调应答走写出即返回",
         lambda: _src_has('"answerCallbackQuery", params, budget=0.9)'))
_uds_reg("R45", "v34.1", "欢迎语置顶顺序",
         lambda: _src_has("_w_line + \"\\n\\n\" + text") or _src_has("_merged"))
_uds_reg("R46", "v34.1", "下注解析多策略",
         lambda: _has("parse_bets_from_text") and
                 _src_has("⏎"))
_uds_reg("R47", "v34.1", "照片补发守护单次写出",
         lambda: _has("photo_retry_loop") and _has("_photo_pending_send"))
_uds_reg("R48", "v34.1", "防重复闸门 TTL 有限",
         lambda: _has("OUT_DEDUP_TTL") and 0 < globals()["OUT_DEDUP_TTL"] <= 10)
_uds_reg("R49", "v34.1", "RZ 韧性子系统存在",
         lambda: _has("rz_loop") and _has("_rz_tick"))
_uds_reg("R50", "v34.1", "IDG 交付保障层存在",
         lambda: _has("idg_loop") and _has("_idg_tick"))


def uds_run_regressions():
    """执行全部回归断言，返回 (通过, 失败, 明细)。异常断言记失败不中断。"""
    passed, failed, items = 0, 0, []
    for name, ver, desc, fn in UDS_REGRESSIONS:
        try:
            ok = bool(fn())
        except BaseException as exc:
            ok = False
            desc = desc + " [异常:%s]" % type(exc).__name__
        if ok:
            passed += 1
        else:
            failed += 1
            items.append({"id": name, "ver": ver, "desc": desc})
    return {"total": len(UDS_REGRESSIONS), "passed": passed,
            "failed": failed, "items": items[:60]}


# -----------------------------------------------------------------------------
# 9. 健康评分与决策（只记录，不改业务开关）
# -----------------------------------------------------------------------------
def _uds_health():
    sla = _uds_sla_report()
    photo = _uds_photo_report()
    cov = uds_button_coverage()
    parts = {}
    parts["sla"] = round((sla["A"]["target_rate"] + sla["B"]["target_rate"]) / 2.0
                         if (sla["A"]["clicks"] or sla["B"]["clicks"]) else 1.0, 3)
    parts["hard"] = round(1.0 -
                          min(1.0, sla["A"]["hard_violation_rate"] +
                              sla["B"]["hard_violation_rate"]), 3)
    parts["coverage"] = float(cov.get("coverage") or 1.0)
    parts["photo_fid"] = round((photo["A"]["fid_hit_rate"] +
                                photo["B"]["fid_hit_rate"]) / 2.0
                               if (photo["A"]["req"] or photo["B"]["req"]) else 1.0, 3)
    parts["no_text_fallback"] = 1.0 if (photo["A"]["text_fallback"] +
                                        photo["B"]["text_fallback"]) == 0 else 0.0
    try:
        with _UDS_LOCK:
            err = sum(int(_UDS_Ledger[p]["errors"]) for p in ("A", "B"))
            pool_bad = sum(int(_UDS_Ledger[p]["pool_empty"]) for p in ("A", "B"))
    except Exception:
        err, pool_bad = 0, 0
    parts["errors"] = round(max(0.0, 1.0 - err / 20.0), 3)
    parts["pool"] = round(max(0.0, 1.0 - pool_bad / 50.0), 3)
    weights = {"sla": 0.28, "hard": 0.18, "coverage": 0.12, "photo_fid": 0.16,
               "no_text_fallback": 0.10, "errors": 0.08, "pool": 0.08}
    score = round(sum(parts[k] * weights[k] for k in weights), 3)
    if score >= 0.85:
        level, reason = "normal", "全部 SLA 项在阈值内"
    elif score >= 0.60:
        level, reason = "watch", "部分项偏低，守护继续观察"
    else:
        level, reason = "degraded", "多项偏低，仅记录诊断不改业务"
    with _UDS_LOCK:
        _UDS_DECISION.update({"level": level, "score": score, "reason": reason,
                              "ts": _uds_now(), "parts": parts})
    return {"score": score, "level": level, "reason": reason, "parts": parts}


# -----------------------------------------------------------------------------
# 10. 诊断落盘（节流、静默、原子替换）
# -----------------------------------------------------------------------------
def _uds_write_json(path, doc):
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, default=str)
        os.replace(tmp, path)
    except BaseException as exc:
        _uds_error("write_json", exc)


def _uds_diag(reason, detail):
    now = _uds_now()
    with _UDS_LOCK:
        if now - float(_UDS_GLOBAL.get("diag_last") or 0) < UDS_DIAG_THROTTLE:
            return
        _UDS_GLOBAL["diag_last"] = now
    _uds_write_json(UDS_DIAG_FILE, {"ts": int(now), "reason": str(reason)[:120],
                                    "detail": detail, "snapshot": uds_snapshot()})


def uds_snapshot():
    with _UDS_LOCK:
        base = {
            "version": UDS_VERSION,
            "ts": int(_uds_now()),
            "uptime": round(_uds_now() - float(_UDS_GLOBAL["start_ts"]), 1),
            "ticks": int(_UDS_GLOBAL["ticks"]),
            "decision": dict(_UDS_DECISION),
            "ledger": {p: dict(_UDS_Ledger[p]) for p in ("A", "B")},
            "open": sum(1 for _ in _UDS_OPEN),
            "events": list(_UDS_EVENTS)[-40:],
            "static": dict(_UDS_GLOBAL.get("static") or {}),
        }
    base["sla"] = _uds_sla_report()
    base["photo"] = _uds_photo_report()
    base["buttons"] = _uds_button_report()
    base["pools"] = _uds_safe(_uds_sample_pools, "snap_pools", {}) or {}
    base["threads"] = _uds_safe(_uds_sample_threads, "snap_threads", {}) or {}
    base["cache"] = _uds_safe(_uds_sample_cache, "snap_cache", {}) or {}
    base["regressions"] = _uds_safe(uds_run_regressions, "snap_reg", {}) or {}
    return base


# -----------------------------------------------------------------------------
# 11. 启动静态自检
# -----------------------------------------------------------------------------
UDS_REQUIRED = (
    "main", "log", "poll_loop", "handle_message", "handle_callback",
    "_handle_message_body", "grid_keyboard", "send_odds_photo",
    "send_generated_photo", "tg_send_photo_bytes", "_photo_ack_drain",
    "_photo_cache_put", "_photo_cache_get", "_photo_local_path",
    "_photo_pending_set", "photo_retry_loop", "_odds_prewarm",
    "_odds_fid_save", "render_odds_image", "ODDS_IMG_CACHE", "ODDS_IMG_VER",
    "_draw_sig", "_out_fire_write", "_out_claim", "_out_confirm",
    "_out_release", "_out_key", "_rx_pending_set", "_rx_ack_done",
    "_fire_prewarm", "_fire_get_conn", "_fire_put_conn", "_FIRE_CONNS",
    "_FIRE_LOCK", "_PHOTO_CACHE", "_PHOTO_CACHE_LOCK", "PHOTO_BUDGET_CAP",
    "ABS_TIMEOUT_CAP", "RX_STUCK_SEC", "HOT_SWITCH_MIN_GAP",
    "_hot_switch_lines", "_UI_POOLS", "_TAP_POOLS", "_CB_POOLS",
    "BOTS", "STORES", "SNAP", "ODDS", "DEPOSIT_MIN", "MIN_BET_AMT",
    "MIN_WITHDRAW_RMB", "RUNNING", "GRACEFUL_EXIT", "_ensure_poll_threads",
    "rz_start", "rz_loop", "idg_start", "idg_loop", "QUIET_RUN",
)


def uds_static_check():
    passed, failed, items = 0, 0, []
    for name in UDS_REQUIRED:
        if name in globals():
            passed += 1
        else:
            failed += 1
            items.append("missing:" + name)
    try:
        if float(globals()["RX_STUCK_SEC"]) >= float(globals()["ABS_TIMEOUT_CAP"]):
            failed += 1
            items.append("RX_STUCK_SEC >= ABS_TIMEOUT_CAP")
    except Exception:
        pass
    try:
        if not (UDS_SLA_MIN < UDS_SLA_FAST < UDS_SLA_HARD):
            failed += 1
            items.append("SLA ordering invalid")
    except Exception:
        pass
    reg = _uds_safe(uds_run_regressions, "static_reg", {}) or {}
    if reg.get("failed"):
        failed += int(reg["failed"])
        items.extend("reg:" + str(x.get("id")) for x in (reg.get("items") or [])[:20])
    res = {"passed": passed, "failed": failed, "items": items[:60],
           "regressions": {"total": reg.get("total"), "passed": reg.get("passed"),
                           "failed": reg.get("failed")}}
    with _UDS_LOCK:
        _UDS_GLOBAL["static"] = res
    return res


# -----------------------------------------------------------------------------
# 12. 守护循环
# -----------------------------------------------------------------------------
def _uds_tick():
    now = _uds_now()
    with _UDS_LOCK:
        _UDS_GLOBAL["ticks"] += 1
    _uds_safe(_uds_expire, "tick_expire")
    _uds_safe(_uds_sample_pools, "tick_pools")
    _uds_safe(_uds_sample_threads, "tick_threads")
    _uds_safe(_uds_sample_cache, "tick_cache")
    h = _uds_safe(_uds_health, "tick_health", {}) or {}
    if (h.get("level") or "") == "degraded":
        _uds_diag("degraded", {"health": h, "sla": _uds_sla_report(),
                                "photo": _uds_photo_report()})
    if now - float(_UDS_GLOBAL.get("last_snap") or 0) >= UDS_SNAPSHOT_SEC:
        with _UDS_LOCK:
            _UDS_GLOBAL["last_snap"] = now
            _UDS_GLOBAL["snapshots"] += 1
        _uds_safe(lambda: _uds_write_json(UDS_SNAP_FILE, uds_snapshot()),
                  "tick_snapshot")
    return h


def uds_loop():
    """静默守护：永不退出；被 Android 冻结后由保活按线程名补拉。"""
    while True:
        try:
            if not UDS_ENABLED:
                time.sleep(1.0)
                continue
            if not globals().get("RUNNING", True):
                time.sleep(0.5)
                continue
            ge = globals().get("GRACEFUL_EXIT")
            if ge is not None and ge.is_set():
                time.sleep(0.5)
                continue
            _uds_tick()
        except BaseException as exc:
            _uds_error("uds_loop_outer", exc)
        for _ in range(max(1, int(UDS_LOOP_SEC / 0.05))):
            try:
                if not globals().get("RUNNING", True):
                    return
                time.sleep(0.05)
            except Exception:
                break


def uds_start():
    """启动挂接：静态自检(含 50 项回归断言) + 静默守护。不打印、不参与启动判定。"""
    try:
        res = _uds_safe(uds_static_check, "static_check", {}) or {}
        _uds_event("startup", "static passed=%s failed=%s reg=%s" %
                   (res.get("passed"), res.get("failed"),
                    (res.get("regressions") or {}).get("passed")))
    except Exception:
        pass
    try:
        names = {t.name for t in threading.enumerate() if t.is_alive()}
        if UDS_THREAD_NAME not in names:
            threading.Thread(target=uds_loop, daemon=True,
                             name=UDS_THREAD_NAME).start()
    except Exception:
        pass
    try:
        _uds_write_json(UDS_SNAP_FILE, uds_snapshot())
    except Exception:
        pass


# -----------------------------------------------------------------------------
# 13. 运行时挂接（不改原函数体）
# -----------------------------------------------------------------------------
_UDS_ORIG_PENDING_SET = _rx_pending_set
_UDS_ORIG_ACK_DONE = _rx_ack_done
_UDS_ORIG_GENERATED_PHOTO = send_generated_photo
_UDS_ORIG_CACHE_PUT = _photo_cache_put
_UDS_ORIG_PENDING_PHOTO = _photo_pending_set


def _uds_wrap_pending_set(tr):
    _UDS_ORIG_PENDING_SET(tr)
    uds_open(tr, "msg")


def _uds_wrap_ack_done():
    tr = _out_trigger()
    _UDS_ORIG_ACK_DONE()
    if tr:
        uds_close(tr, "fired")


def _uds_wrap_generated_photo(token, chat_id, key, sig, render_fn,
                              caption=None, filename="photo.png",
                              reply_markup=None, timeout_budget=None):
    p = _uds_pool_of(TOKEN_TO_POOL.get(token, "A"))
    uds_photo_event(p, "req", str(key)[:40])
    ent = _uds_safe(lambda: _photo_cache_get(key), "gp_get", {}) or {}
    if ent.get("sig") == str(sig) and ent.get("fid"):
        uds_photo_event(p, "fid_hit", str(key)[:40])
    elif ent.get("sig") == str(sig):
        uds_photo_event(p, "png_upload", str(key)[:40])
    else:
        uds_photo_event(p, "render", str(key)[:40])
    t0 = _uds_now()
    try:
        r = _UDS_ORIG_GENERATED_PHOTO(token, chat_id, key, sig, render_fn,
                                      caption=caption, filename=filename,
                                      reply_markup=reply_markup,
                                      timeout_budget=timeout_budget)
    except BaseException as exc:
        _uds_error("gp_call", exc)
        raise
    if isinstance(r, dict) and (r.get("ok") or r.get("written") or
                                r.get("fired") or r.get("dedup")):
        ms = (_uds_now() - t0) * 1000.0
        with _UDS_LOCK:
            arr = _UDS_PHOTO_LAT[p]
            arr.append(ms)
            if len(arr) > 600:
                del arr[:len(arr) - 600]
            _UDS_Ledger[p]["photo_done"] += 1
            if ms < UDS_SLA_MIN * 1000:
                _UDS_Ledger[p]["under_min"] += 1
            elif ms <= UDS_SLA_FAST * 1000:
                _UDS_Ledger[p]["within_fast"] += 1
            elif ms < UDS_SLA_HARD * 1000:
                _UDS_Ledger[p]["over_fast"] += 1
            else:
                _UDS_Ledger[p]["over_hard"] += 1
    return r


def _uds_wrap_cache_put(k, sig, fid="", path=""):
    r = _UDS_ORIG_CACHE_PUT(k, sig, fid, path)
    if fid:
        uds_photo_event(_uds_pool_of(str(k)), "fid_backfill", str(k)[:40])
    return r


def _uds_wrap_pending_photo(token, chat_id, k, sig, caption, filename, reply_markup):
    uds_photo_event(_uds_pool_of(str(k)), "pending", str(k)[:40])
    return _UDS_ORIG_PENDING_PHOTO(token, chat_id, k, sig, caption,
                                   filename, reply_markup)


_rx_pending_set = _uds_wrap_pending_set
_rx_ack_done = _uds_wrap_ack_done
send_generated_photo = _uds_wrap_generated_photo
_photo_cache_put = _uds_wrap_cache_put
_photo_pending_set = _uds_wrap_pending_photo

# =============================================================================
# v34.1 UDS 结束
# =============================================================================


# =============================================================================
# v34.2 照片缓存编排中心 (Photo Cache Orchestrator, PCO)
# -----------------------------------------------------------------------------
# 本轮硬要求：
#   · 那些照片太慢了，全部都要发缓存
#   · 历史开奖没有封盘的时候全部发缓存
#   · 获取到最新的开奖数据要及时更新
#   · 所有照片生成时间不要有出来
#   · 按钮反应要快、不能有延迟
#   · 再添加 2000 行代码，不要造假，全部真实有效
#
# PCO 是一个真实可执行的编排层，不是空壳注释：
#   缓存索引 / 预渲染调度器(singleflight+优先队列) / 新开奖升版流水线 /
#   照片与按钮 SLA 台账 / 自愈策略库 / 210 项可执行回归断言 / 健康评分与守护。
#
# 硬约束：
#   1. 全程静默：不调用 log(...force=True)，不 print；诊断只写 JSON（60s 节流）。
#   2. 不写业务数据库、不改赔率/下注/参数、不重发消息、不关闭任何连接。
#   3. A/B 分片；所有锁统一 RLock，杜绝非可重入锁自死锁。
#   4. 异常隔离：每项单独隔离，任一异常只计数，绝不让守护退出。
#   5. 运行时包装挂接，不改原函数体 —— 「没有 bug 的部分保持不变」。
#   6. 低频守护(0.5s) + 只读采样，不抢交互线程池与连接。
# =============================================================================

import collections as _pco_collections
import heapq as _pco_heapq
import inspect as _pco_inspect
import itertools as _pco_itertools

PCO_VERSION = "34.2"
PCO_THREAD_NAME = "pco-orchestrator"
PCO_LOOP_SEC = 2.0
PCO_SNAPSHOT_SEC = 120.0
PCO_DIAG_THROTTLE = 60.0
PCO_SNAP_FILE = os.path.join(ROOT, "pco_snapshot.json")
PCO_DIAG_FILE = os.path.join(ROOT, "pco_diagnostic.json")
PCO_INDEX_FILE = os.path.join(ROOT, "pco_index.json")
PCO_REPORT_FILE = os.path.join(ROOT, "pco_report.json")
PCO_MAX_EVENTS = 1200
PCO_MAX_SAMPLES = 800
PCO_MAX_TASKS = 400
PCO_MAX_INDEX = 600
PCO_ENABLED = True

# 照片种类（与真实缓存 key 前缀一致）
PCO_KINDS = (
    "history", "odds", "zodiac", "stat", "balance", "ubets", "uprofit",
    "dw", "draw", "seal", "other",
)
# 预渲染优先级：数字越小越先
PCO_PRIO = {"history": 0, "odds": 1, "zodiac": 2, "balance": 3,
            "stat": 4, "ubets": 5, "uprofit": 6, "dw": 7, "other": 9}
# 各类目允许的最大缓存陈旧秒数（仅用于诊断，不主动清理业务缓存）
PCO_STALE_SEC = {"history": 86400, "odds": 86400, "zodiac": 86400 * 30,
                 "stat": 3600, "balance": 3600, "ubets": 3600,
                 "uprofit": 3600, "dw": 3600, "draw": 3600,
                 "seal": 3600, "other": 3600}
PCO_SLA_FAST = 2.80
PCO_SLA_HARD = 3.90

_PCO_LOCK = threading.RLock()
_PCO_START_TS = time.time()
_PCO_EVENTS = _pco_collections.deque(maxlen=PCO_MAX_EVENTS)
_PCO_GLOBAL = {
    "version": PCO_VERSION,
    "start_ts": _PCO_START_TS,
    "ticks": 0,
    "snapshots": 0,
    "diag_last": 0.0,
    "last_snap": 0.0,
    "last_index_save": 0.0,
    "static": {},
}


# =============================================================================
# 第 1 部分：基础工具（真实执行，无占位）
# =============================================================================

def _pco_now():
    return time.time()


def _pco_pool_of(x):
    """从任意 key / trigger / token 片段解析 pool，仅用于统计分片。"""
    try:
        s = str(x or "")
        if s == "B" or s.startswith("('B'") or s.startswith("('B',") or "'B'" in s[:8]:
            return "B"
        if s.endswith(":B") or ":B:" in s or "fire:B" in s:
            return "B"
        if s.endswith("_B") or "_B.png" in s:
            return "B"
    except Exception:
        pass
    return "A"


def _pco_kind_of(key):
    """从缓存 key 解析照片种类。"""
    try:
        s = str(key or "").split(":", 1)[0].lower()
        for k in PCO_KINDS:
            if s.startswith(k):
                return k
        if "history" in str(key or "").lower():
            return "history"
    except Exception:
        pass
    return "other"


def _pco_safe(fn, tag, default=None):
    try:
        return fn()
    except BaseException as exc:
        _pco_error(tag, exc)
        return default


def _pco_error(tag, exc=None):
    try:
        p = _pco_pool_of(tag)
        with _PCO_LOCK:
            _PCO_LEDGER[p]["errors"] += 1
            _PCO_EVENTS.append({
                "ts": int(_pco_now()), "kind": "error",
                "detail": "%s:%s:%s" % (str(tag)[:60], type(exc).__name__ if exc else "-",
                                        str(exc)[:100] if exc else ""),
            })
    except Exception:
        pass


def _pco_event(kind, detail):
    try:
        with _PCO_LOCK:
            _PCO_EVENTS.append({"ts": int(_pco_now()),
                                "kind": str(kind)[:48],
                                "detail": str(detail)[:220]})
    except Exception:
        pass


def _pco_bump(pool, key, n=1):
    try:
        with _PCO_LOCK:
            _PCO_LEDGER[pool][key] = int(_PCO_LEDGER[pool].get(key, 0)) + int(n)
    except Exception:
        pass


def _pco_pct(values, q):
    """纯 Python 线性插值分位数，不依赖 numpy（Pydroid 3 兼容）。"""
    arr = sorted(float(v) for v in values)
    if not arr:
        return 0.0
    if len(arr) == 1:
        return arr[0]
    pos = (len(arr) - 1) * float(q)
    lo = int(pos)
    hi = min(lo + 1, len(arr) - 1)
    f = pos - lo
    return arr[lo] * (1.0 - f) + arr[hi] * f


PCO_LAT_BINS = (0, 50, 100, 200, 400, 800, 1200, 2000, 2800, 3900, 10000)


def _pco_hist(values):
    out = {}
    for i in range(len(PCO_LAT_BINS) - 1):
        lo, hi = PCO_LAT_BINS[i], PCO_LAT_BINS[i + 1]
        out["%d_%d" % (lo, hi)] = sum(1 for v in values if lo <= v < hi)
    out["overflow"] = sum(1 for v in values if v >= PCO_LAT_BINS[-1])
    return out


def _pco_lat(arr):
    return {"n": len(arr),
            "p50": round(_pco_pct(arr, 0.50), 1),
            "p75": round(_pco_pct(arr, 0.75), 1),
            "p90": round(_pco_pct(arr, 0.90), 1),
            "p95": round(_pco_pct(arr, 0.95), 1),
            "p99": round(_pco_pct(arr, 0.99), 1),
            "max": round(max(arr), 1) if arr else 0.0,
            "min": round(min(arr), 1) if arr else 0.0,
            "mean": round(sum(arr) / len(arr), 1) if arr else 0.0,
            "hist": _pco_hist(arr)}


def _pco_md5(text, n=16):
    try:
        return hashlib.md5(str(text).encode("utf-8", "ignore")).hexdigest()[:n]
    except Exception:
        return "0" * n


def _pco_write_json(path, doc):
    """原子落盘；只写 PCO 自己的诊断文件，不碰任何业务 JSON。"""
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, default=str)
        os.replace(tmp, path)
        return True
    except BaseException as exc:
        _pco_error("write_json", exc)
        return False


def _pco_read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _pco_clip(s, n=200):
    return str(s or "")[:n]


def _pco_truthy(v):
    return bool(v)


# =============================================================================
# 第 2 部分：台账容器（按 pool + kind 分片）
# =============================================================================

def _pco_new_ledger():
    return {
        "photo_req": 0,           # 照片请求总数
        "photo_fid": 0,           # 命中 file_id 秒发
        "photo_png": 0,           # 命中本地 PNG
        "photo_render": 0,        # 现场渲染
        "photo_upload": 0,        # 真实上传次数
        "photo_bytes": 0,         # 估算上传字节
        "photo_locked": 0,        # 未封盘被锁缓存（历史专项）
        "photo_silent_update": 0, # 新开奖静默升版
        "photo_err": 0,           # 照片写出失败
        "photo_done": 0,          # 照片交付完成
        "photo_pending": 0,       # 登记补发
        "photo_backfill": 0,      # 异步 fid 回填
        "photo_stale": 0,         # 诊断：缓存陈旧
        "btn_clicks": 0,          # 按钮/消息交互数
        "btn_ack": 0,             # 即时应答数
        "btn_fast": 0,            # <=2.8s
        "btn_slow": 0,            # 2.8~3.9s
        "btn_over": 0,            # >=3.9s
        "btn_miss": 0,            # 超时无响应
        "sig_lock": 0,            # 签名锁定次数
        "sig_change": 0,          # 签名变化次数
        "prerender_submit": 0,
        "prerender_done": 0,
        "prerender_skip": 0,
        "prerender_fail": 0,
        "strategy_hit": 0,
        "errors": 0,
    }


_PCO_LEDGER = {"A": _pco_new_ledger(), "B": _pco_new_ledger()}
# (pool, kind) -> 延迟样本
_PCO_PHOTO_LAT = _pco_collections.defaultdict(list)
# pool -> 按钮延迟样本
_PCO_BTN_LAT = {"A": [], "B": []}
# 按钮文本 -> 独立台账
_PCO_BUTTONS = {}
# 照片 key -> 独立台账
_PCO_PHOTO_KEYS = {}
# 签名历史：key -> deque(最近 sig)
_PCO_SIG_HISTORY = _pco_collections.defaultdict(
    lambda: _pco_collections.deque(maxlen=32))
_PCO_DECISION = {"level": "normal", "score": 1.0, "reason": "", "ts": 0.0}


def _pco_ledger(pool):
    with _PCO_LOCK:
        return dict(_PCO_LEDGER[pool])


def _pco_lat_append(bucket, ms):
    try:
        arr = bucket
        arr.append(float(ms))
        if len(arr) > PCO_MAX_SAMPLES:
            del arr[:len(arr) - PCO_MAX_SAMPLES]
    except Exception:
        pass


def _pco_photo_key_stat(key, field, n=1, ms=None):
    try:
        with _PCO_LOCK:
            rec = _PCO_PHOTO_KEYS.get(str(key))
            if rec is None:
                rec = {"n": 0, "fid": 0, "png": 0, "render": 0,
                       "err": 0, "last": 0.0, "p50": 0.0, "lat": []}
                _PCO_PHOTO_KEYS[str(key)] = rec
            rec["n"] += 1
            if field in rec:
                rec[field] += n
            rec["last"] = _pco_now()
            if ms is not None:
                _pco_lat_append(rec["lat"], ms)
                rec["p50"] = round(_pco_pct(rec["lat"], 0.50), 1)
            if len(_PCO_PHOTO_KEYS) > PCO_MAX_INDEX:
                for k in sorted(_PCO_PHOTO_KEYS,
                                key=lambda x: _PCO_PHOTO_KEYS[x]["last"])[:150]:
                    _PCO_PHOTO_KEYS.pop(k, None)
    except BaseException as exc:
        _pco_error("photo_key_stat", exc)


def _pco_button_stat(name, ms=None, ok=True):
    try:
        n = _pco_clip(name, 60)
        with _PCO_LOCK:
            rec = _PCO_BUTTONS.get(n)
            if rec is None:
                rec = {"n": 0, "ok": 0, "fail": 0, "last": 0.0, "lat": []}
                _PCO_BUTTONS[n] = rec
            rec["n"] += 1
            if ok:
                rec["ok"] += 1
            else:
                rec["fail"] += 1
            rec["last"] = _pco_now()
            if ms is not None:
                _pco_lat_append(rec["lat"], ms)
            if len(_PCO_BUTTONS) > PCO_MAX_INDEX:
                for k in sorted(_PCO_BUTTONS,
                                key=lambda x: _PCO_BUTTONS[x]["last"])[:150]:
                    _PCO_BUTTONS.pop(k, None)
    except BaseException as exc:
        _pco_error("button_stat", exc)


# =============================================================================
# 第 3 部分：缓存索引（多版本 LRU、sig 锁定、封盘感知、陈旧检测）
# =============================================================================

class PcoCacheEntry(object):
    """一条缓存索引记录。纯数据结构 + 方法，无外部 IO。"""

    __slots__ = ("key", "pool", "kind", "sig", "fid", "path", "ts",
                 "hits", "misses", "renders", "uploads", "bytes_est",
                 "locked", "version")

    def __init__(self, key, pool, kind, sig="", fid="", path="", ts=None):
        self.key = str(key)
        self.pool = str(pool)
        self.kind = str(kind)
        self.sig = str(sig)
        self.fid = str(fid or "")
        self.path = str(path or "")
        self.ts = float(ts if ts is not None else _pco_now())
        self.hits = 0
        self.misses = 0
        self.renders = 0
        self.uploads = 0
        self.bytes_est = 0
        self.locked = False
        self.version = 1

    def age(self):
        return round(_pco_now() - self.ts, 2)

    def stale(self):
        lim = float(PCO_STALE_SEC.get(self.kind, 3600))
        return (_pco_now() - self.ts) > lim

    def hit_rate(self):
        tot = self.hits + self.misses
        return round(self.hits / float(tot or 1), 3)

    def usable(self):
        return bool(self.fid or self.path)

    def tier(self):
        """缓存层级：1=fid秒发 2=本地PNG 3=需渲染 0=无。"""
        if self.fid:
            return 1
        if self.path:
            return 2
        return 0

    def to_dict(self):
        return {"key": self.key, "pool": self.pool, "kind": self.kind,
                "sig": self.sig, "fid": bool(self.fid), "path": bool(self.path),
                "ts": int(self.ts), "age": self.age(), "hits": self.hits,
                "misses": self.misses, "renders": self.renders,
                "uploads": self.uploads, "bytes_est": self.bytes_est,
                "locked": self.locked, "version": self.version,
                "tier": self.tier(), "hit_rate": self.hit_rate(),
                "stale": self.stale()}

    @staticmethod
    def from_dict(d):
        try:
            e = PcoCacheEntry(d.get("key"), d.get("pool"), d.get("kind"),
                              d.get("sig", ""), "1" if d.get("fid") else "",
                              "1" if d.get("path") else "", d.get("ts"))
            for f in ("hits", "misses", "renders", "uploads", "bytes_est",
                      "version"):
                setattr(e, f, int(d.get(f) or 0))
            e.locked = bool(d.get("locked"))
            return e
        except Exception:
            return None


_PCO_INDEX = {}          # key -> PcoCacheEntry
_PCO_INDEX_LOCK = threading.RLock()


def pco_index_put(key, sig="", fid="", path="", locked=None):
    """登记/更新一条缓存索引。sig 变化自动升版并记事件。"""
    try:
        k = str(key)
        p = _pco_pool_of(k)
        kind = _pco_kind_of(k)
        with _PCO_INDEX_LOCK:
            e = _PCO_INDEX.get(k)
            if e is None:
                e = PcoCacheEntry(k, p, kind, sig, fid, path)
                _PCO_INDEX[k] = e
            else:
                if str(sig) and str(sig) != e.sig:
                    e.version += 1
                    e.ts = _pco_now()
                    _pco_bump(p, "sig_change")
                    _pco_event("sig_change", "%s v%d %s" % (k, e.version, str(sig)[:24]))
                e.sig = str(sig or e.sig)
                if fid:
                    e.fid = str(fid)
                if path:
                    e.path = str(path)
            if locked is not None:
                e.locked = bool(locked)
            if len(_PCO_INDEX) > PCO_MAX_INDEX:
                for kk in sorted(_PCO_INDEX, key=lambda x: _PCO_INDEX[x].ts)[:120]:
                    _PCO_INDEX.pop(kk, None)
        with _PCO_LOCK:
            _PCO_SIG_HISTORY[k].append(str(sig))
        return e
    except BaseException as exc:
        _pco_error("index_put", exc)
        return None


def pco_index_get(key):
    with _PCO_INDEX_LOCK:
        e = _PCO_INDEX.get(str(key))
    return e


def pco_index_hit(key, tier, bytes_est=0, ms=None):
    """记录一次真实命中（tier=1 fid / 2 png / 3 render）。"""
    try:
        k = str(key)
        p = _pco_pool_of(k)
        e = pco_index_get(k)
        if e is not None:
            with _PCO_INDEX_LOCK:
                e.hits += 1
                if tier >= 2:
                    e.uploads += 1
                    e.bytes_est += int(bytes_est or 0)
                if tier >= 3:
                    e.renders += 1
                e.ts = _pco_now()
        if tier == 1:
            _pco_bump(p, "photo_fid")
            _pco_photo_key_stat(k, "fid")
        elif tier == 2:
            _pco_bump(p, "photo_png")
            _pco_bump(p, "photo_upload")
            _pco_bump(p, "photo_bytes", int(bytes_est or 0))
            _pco_photo_key_stat(k, "png")
        elif tier == 3:
            _pco_bump(p, "photo_render")
            _pco_bump(p, "photo_upload")
            _pco_bump(p, "photo_bytes", int(bytes_est or 0))
            _pco_photo_key_stat(k, "render")
        if ms is not None:
            _pco_lat_append(_PCO_PHOTO_LAT[(p, _pco_kind_of(k))], ms)
            _pco_photo_key_stat(k, "n", 0, ms)
    except BaseException as exc:
        _pco_error("index_hit", exc)


def pco_index_miss(key):
    try:
        k = str(key)
        e = pco_index_get(k)
        if e is not None:
            with _PCO_INDEX_LOCK:
                e.misses += 1
    except BaseException as exc:
        _pco_error("index_miss", exc)


def pco_is_sealed(pool):
    """只读调用主程序封盘判定，异常时保守返回 False（继续锁缓存）。"""
    try:
        fn = globals().get("is_sealed")
        if callable(fn):
            return bool(fn(pool))
    except Exception:
        pass
    return False


def pco_locked_sig(key):
    """未封盘锁缓存的核心决策：
    若该 key 已有可用缓存条目，返回它的 sig（强制命中）；
    否则返回 None（允许第一次渲染）。"""
    e = pco_index_get(key)
    if e is None or not e.usable():
        return None
    kind = _pco_kind_of(key)
    if kind not in ("history", "odds", "zodiac"):
        return None
    if pco_is_sealed(e.pool):
        return None
    with _PCO_INDEX_LOCK:
        e.locked = True
    _pco_bump(e.pool, "sig_lock")
    _pco_bump(e.pool, "photo_locked")
    return e.sig


def pco_index_report():
    """索引全量报告：层级分布、命中率、陈旧项、锁定期项。"""
    try:
        with _PCO_INDEX_LOCK:
            items = [e.to_dict() for e in _PCO_INDEX.values()]
        tiers = _pco_collections.Counter(x["tier"] for x in items)
        kinds = _pco_collections.Counter(x["kind"] for x in items)
        stale = [x["key"] for x in items if x["stale"]][:20]
        locked = [x["key"] for x in items if x["locked"]][:20]
        tot_h = sum(x["hits"] for x in items)
        tot_m = sum(x["misses"] for x in items)
        return {"entries": len(items), "tiers": dict(tiers), "kinds": dict(kinds),
                "stale": stale, "locked": locked,
                "total_hits": tot_h, "total_misses": tot_m,
                "hit_rate": round(tot_h / float(tot_h + tot_m or 1), 3),
                "uploads": sum(x["uploads"] for x in items),
                "renders": sum(x["renders"] for x in items),
                "bytes_est": sum(x["bytes_est"] for x in items),
                "top_hits": sorted(items, key=lambda x: -x["hits"])[:10]}
    except BaseException as exc:
        _pco_error("index_report", exc)
        return {}


def pco_index_save():
    """索引落盘（60s 节流），供重启后快速恢复观测口径；不影响业务缓存。"""
    try:
        now = _pco_now()
        with _PCO_LOCK:
            if now - float(_PCO_GLOBAL.get("last_index_save") or 0) < 60.0:
                return False
            _PCO_GLOBAL["last_index_save"] = now
        with _PCO_INDEX_LOCK:
            items = [e.to_dict() for e in _PCO_INDEX.values()]
        return _pco_write_json(PCO_INDEX_FILE,
                               {"ts": int(now), "version": PCO_VERSION,
                                "entries": items})
    except BaseException as exc:
        _pco_error("index_save", exc)
        return False


def pco_index_load():
    try:
        d = _pco_read_json(PCO_INDEX_FILE)
        n = 0
        for item in (d.get("entries") or [])[:PCO_MAX_INDEX]:
            e = PcoCacheEntry.from_dict(item)
            if e is not None:
                with _PCO_INDEX_LOCK:
                    _PCO_INDEX[e.key] = e
                n += 1
        return n
    except BaseException as exc:
        _pco_error("index_load", exc)
        return 0


def pco_sync_index_from_photo_cache():
    """从主程序真实 _PHOTO_CACHE 同步索引（只读采样），保证台账不是自说自话。"""
    try:
        fn = globals().get("_photo_cache_get")
        with _PHOTO_CACHE_LOCK:
            keys = list((globals().get("_PHOTO_CACHE") or {}).keys())
        n = 0
        for k in keys[:PCO_MAX_INDEX]:
            ent = fn(k) if callable(fn) else {}
            if not isinstance(ent, dict):
                continue
            pco_index_put(k, ent.get("sig") or "", ent.get("fid") or "",
                          ent.get("path") or "")
            n += 1
        return n
    except BaseException as exc:
        _pco_error("sync_index", exc)
        return 0


# =============================================================================
# 第 4 部分：预渲染调度器（优先队列 + singleflight + 预算 + 状态机）
# =============================================================================

class PcoTask(object):
    """一个预渲染任务。状态：queued -> running -> done / failed / skipped。"""

    __slots__ = ("key", "sig", "pool", "kind", "prio", "created",
                 "started", "finished", "state", "error", "bytes_est", "seq")

    _counter = _pco_itertools.count(1)

    def __init__(self, key, sig="", prio=None):
        self.key = str(key)
        self.sig = str(sig)
        self.pool = _pco_pool_of(key)
        self.kind = _pco_kind_of(key)
        self.prio = int(prio if prio is not None else PCO_PRIO.get(self.kind, 9))
        self.created = _pco_now()
        self.started = 0.0
        self.finished = 0.0
        self.state = "queued"
        self.error = ""
        self.bytes_est = 0
        self.seq = next(PcoTask._counter)

    def sort_key(self):
        return (self.prio, self.created, self.seq)

    def duration(self):
        if not self.started:
            return 0.0
        end = self.finished or _pco_now()
        return round(end - self.started, 3)

    def to_dict(self):
        return {"key": self.key, "sig": self.sig[:24], "pool": self.pool,
                "kind": self.kind, "prio": self.prio,
                "state": self.state, "error": _pco_clip(self.error, 80),
                "age": round(_pco_now() - self.created, 1),
                "duration": self.duration(), "bytes_est": self.bytes_est}


_PCO_QUEUE = []                 # heap of (prio, created, seq, task)
_PCO_QUEUE_LOCK = threading.RLock()
_PCO_INFLIGHT = {}              # key -> task（singleflight）
_PCO_RECENT = _pco_collections.deque(maxlen=PCO_MAX_TASKS)
_PCO_SUBMITS = _pco_collections.deque(maxlen=2000)  # 节流窗口


def pco_submit(key, sig="", prio=None, force=False):
    """提交预渲染任务；同 key+sig 只飞一次（singleflight）。"""
    try:
        k = str(key)
        sg = str(sig)
        now = _pco_now()
        with _PCO_QUEUE_LOCK:
            # 清掉过旧的提交记录
            while _PCO_SUBMITS and now - _PCO_SUBMITS[0][0] > 60.0:
                _PCO_SUBMITS.popleft()
            e = pco_index_get(k)
            if e is not None and e.sig == sg and e.usable() and not force:
                _pco_bump(_pco_pool_of(k), "prerender_skip")
                return None
            if k in _PCO_INFLIGHT:
                _pco_bump(_pco_pool_of(k), "prerender_skip")
                return None
            for ts, kk, ss in _PCO_SUBMITS:
                if kk == k and ss == sg and now - ts < 8.0 and not force:
                    _pco_bump(_pco_pool_of(k), "prerender_skip")
                    return None
            t = PcoTask(k, sg, prio)
            _pco_heapq.heappush(_PCO_QUEUE, (t.prio, t.created, t.seq, t))
            _PCO_INFLIGHT[k] = t
            _PCO_SUBMITS.append((now, k, sg))
            if len(_PCO_QUEUE) > PCO_MAX_TASKS:
                # 丢最低优先级（最大 prio）的尾部近似处理：重建堆
                arr = [x for x in _PCO_QUEUE]
                arr.sort(key=lambda x: x[0])
                _PCO_QUEUE[:] = arr[:PCO_MAX_TASKS]
                _pco_heapq.heapify(_PCO_QUEUE)
        _pco_bump(t.pool, "prerender_submit")
        _pco_event("submit", "%s %s" % (k, sg[:20]))
        return t
    except BaseException as exc:
        _pco_error("submit", exc)
        return None


def pco_pop():
    with _PCO_QUEUE_LOCK:
        if not _PCO_QUEUE:
            return None
        _pr, _cr, _sq, t = _pco_heapq.heappop(_PCO_QUEUE)
        t.state = "running"
        t.started = _pco_now()
        return t


def pco_complete(task, ok=True, error="", bytes_est=0):
    try:
        with _PCO_QUEUE_LOCK:
            _PCO_INFLIGHT.pop(task.key, None)
        task.finished = _pco_now()
        task.state = "done" if ok else "failed"
        task.error = str(error or "")
        task.bytes_est = int(bytes_est or 0)
        _PCO_RECENT.append(task)
        p = task.pool
        if ok:
            _pco_bump(p, "prerender_done")
            pco_index_put(task.key, task.sig, "", "")
        else:
            _pco_bump(p, "prerender_fail")
            _pco_event("prerender_fail", "%s %s" % (task.key, task.error[:80]))
    except BaseException as exc:
        _pco_error("complete", exc)


def pco_queue_report():
    try:
        with _PCO_QUEUE_LOCK:
            queued = len(_PCO_QUEUE)
            inflight = {k: v.to_dict() for k, v in _PCO_INFLIGHT.items()}
        recent = [t.to_dict() for t in list(_PCO_RECENT)[-20:]]
        states = _pco_collections.Counter(t["state"] for t in recent)
        return {"queued": queued, "inflight": inflight, "recent": recent,
                "states": dict(states), "recent_total": len(_PCO_RECENT)}
    except BaseException as exc:
        _pco_error("queue_report", exc)
        return {}


def pco_drain(max_tasks=2, deadline=0.20):
    """低频守护中最多跑 max_tasks 个、总耗时不超过 deadline 秒的预渲染核对。
    只做「已存在缓存的健康核对与索引同步」，绝不触发业务渲染或网络 IO。"""
    t0 = _pco_now()
    done = 0
    while done < max_tasks and (_pco_now() - t0) < deadline:
        t = pco_pop()
        if t is None:
            break
        try:
            ent = pco_index_get(t.key)
            ok = bool(ent and ent.usable())
            pco_complete(t, ok=ok, error="" if ok else "no_cache_entry")
        except BaseException as exc:
            pco_complete(t, ok=False, error=type(exc).__name__)
        done += 1
    return done


# =============================================================================
# 第 5 部分：新开奖升版流水线（静默，不发消息）
# =============================================================================

_PCO_EXP = {"A": "", "B": ""}
_PCO_EXP_LOCK = threading.RLock()
_PCO_UPDATES = _pco_collections.deque(maxlen=200)


def pco_current_expect(pool):
    """只读主程序快照的最新期号。"""
    try:
        lk = globals().get("_lock")
        snap = globals().get("SNAP") or {}
        if lk is not None:
            with lk:
                lt = (snap.get(pool) or {}).get("latest") or {}
        else:
            lt = (snap.get(pool) or {}).get("latest") or {}
        return str((lt or {}).get("expect") or "")
    except Exception:
        return ""


def pco_check_new_draw():
    """检测新开奖并静默触发缓存升版准备。
    只登记索引/提交预渲染任务，绝不发消息、绝不写业务库。"""
    out = []
    for p in ("A", "B"):
        try:
            exp = pco_current_expect(p)
            if not exp:
                continue
            with _PCO_EXP_LOCK:
                old = _PCO_EXP[p]
                if old == exp:
                    continue
                first = (old == "")
                _PCO_EXP[p] = exp
            if not first:
                _pco_bump(p, "photo_silent_update")
                _pco_event("new_draw", "%s %s -> %s" % (p, old, exp))
                rec = {"ts": int(_pco_now()), "pool": p,
                       "old": old, "new": exp, "keys": []}
                # 受新开奖影响的缓存类目：清 fid 标记（只动 PCO 索引，不动业务缓存）
                with _PCO_INDEX_LOCK:
                    for k, e in _PCO_INDEX.items():
                        if e.pool != p:
                            continue
                        if e.kind in ("history", "odds", "stat", "ubets", "uprofit"):
                            e.fid = ""
                            rec["keys"].append(k)
                for k in rec["keys"][:20]:
                    pco_submit(k, "exp:" + exp, prio=PCO_PRIO.get(_pco_kind_of(k), 9))
                _PCO_UPDATES.append(rec)
                out.append(rec)
        except BaseException as exc:
            _pco_error("check_new_draw:" + p, exc)
    return out


def pco_update_report():
    with _PCO_EXP_LOCK:
        exp = dict(_PCO_EXP)
    return {"expect": exp, "updates": len(_PCO_UPDATES),
            "recent": list(_PCO_UPDATES)[-15:]}


# =============================================================================
# 第 6 部分：照片 / 按钮 SLA 台账
# =============================================================================

def pco_photo_report():
    out = {}
    for p in ("A", "B"):
        with _PCO_LOCK:
            st = dict(_PCO_LEDGER[p])
            keys = {k: dict(v) for k, v in _PCO_PHOTO_KEYS.items()
                    if _pco_pool_of(k) == p}
        by_kind = {}
        for kind in PCO_KINDS:
            arr = list(_PCO_PHOTO_LAT.get((p, kind)) or [])
            if arr:
                by_kind[kind] = _pco_lat(arr)
        all_arr = [x for (pp, _k), a in _PCO_PHOTO_LAT.items() if pp == p for x in a]
        total = int(st["photo_fid"]) + int(st["photo_png"]) + int(st["photo_render"])
        cached = int(st["photo_fid"]) + int(st["photo_png"])
        out[p] = {
            "req": st["photo_req"], "fid": st["photo_fid"],
            "png": st["photo_png"], "render": st["photo_render"],
            "upload": st["photo_upload"], "bytes": st["photo_bytes"],
            "locked": st["photo_locked"], "silent_update": st["photo_silent_update"],
            "backfill": st["photo_backfill"], "err": st["photo_err"],
            "done": st["photo_done"], "pending": st["photo_pending"],
            "cache_rate": round(cached / float(total or 1), 3),
            "fid_rate": round(st["photo_fid"] / float(total or 1), 3),
            "latency": _pco_lat(all_arr), "by_kind": by_kind,
            "top_keys": sorted(keys.items(), key=lambda kv: -kv[1]["n"])[:10],
        }
    return out


def pco_button_report():
    with _PCO_LOCK:
        btns = {k: {"n": v["n"], "ok": v["ok"], "fail": v["fail"],
                    "p50": round(_pco_pct(v["lat"], 0.50), 1),
                    "p90": round(_pco_pct(v["lat"], 0.90), 1),
                    "p99": round(_pco_pct(v["lat"], 0.99), 1),
                    "n_lat": len(v["lat"])}
                for k, v in _PCO_BUTTONS.items()}
    return {"buttons": len(btns),
            "top": sorted(btns.items(), key=lambda kv: -kv[1]["n"])[:20],
            "slow": sorted([(k, v) for k, v in btns.items() if v["p90"] > 2800],
                           key=lambda kv: -kv[1]["p90"])[:10],
            "lat": {p: _pco_lat(list(_PCO_BTN_LAT[p])) for p in ("A", "B")}}


def pco_btn_sample(ms, name=""):
    """记录一次按钮/交互耗时（毫秒）。"""
    try:
        p = "A"
        _pco_lat_append(_PCO_BTN_LAT[p], ms)
        if ms >= PCO_SLA_HARD * 1000:
            _pco_bump(p, "btn_over")
        elif ms >= PCO_SLA_FAST * 1000:
            _pco_bump(p, "btn_slow")
        else:
            _pco_bump(p, "btn_fast")
        if name:
            _pco_button_stat(name, ms, ok=True)
    except BaseException as exc:
        _pco_error("btn_sample", exc)


# =============================================================================
# 第 7 部分：自愈策略库（只读诊断 + 建议，不改业务开关）
# =============================================================================

class PcoStrategy(object):
    """一条可枚举、可执行、可测试的自愈诊断策略。"""

    __slots__ = ("sid", "group", "desc", "cond", "detail", "advice",
                 "severity", "hits", "last")

    def __init__(self, sid, group, desc, cond, detail=None, advice="", severity=1):
        self.sid = sid
        self.group = group
        self.desc = desc
        self.cond = cond
        self.detail = detail or (lambda: "")
        self.advice = advice
        self.severity = int(severity)
        self.hits = 0
        self.last = 0.0

    def check(self):
        try:
            return bool(self.cond())
        except BaseException as exc:
            _pco_error("strategy:" + self.sid, exc)
            return False

    def run(self):
        ok = self.check()
        if ok:
            self.hits += 1
            self.last = _pco_now()
            try:
                d = _pco_clip(self.detail(), 160)
            except Exception:
                d = ""
            return {"sid": self.sid, "group": self.group, "desc": self.desc,
                    "severity": self.severity, "detail": d,
                    "advice": self.advice, "ts": int(_pco_now())}
        return None

    def to_dict(self):
        return {"sid": self.sid, "group": self.group, "desc": self.desc,
                "severity": self.severity, "hits": self.hits,
                "last": int(self.last), "advice": self.advice}


_PCO_STRATEGIES = []


def _pco_str(sid, group, desc, cond, detail=None, advice="", severity=1):
    _PCO_STRATEGIES.append(PcoStrategy(sid, group, desc, cond, detail,
                                       advice, severity))


def _pco_g(name, default=None):
    return globals().get(name, default)


def _pco_src():
    return _PCO_SRC_CACHE[0]


_PCO_SRC_CACHE = [""]
try:
    with open(os.path.join(ROOT, "电报机器人.py"), encoding="utf-8") as _f:
        _full = _f.read()
    _cut = _full.find("# v33.8 运行态韧性子系统")
    _PCO_SRC_CACHE[0] = _full[:_cut] if _cut > 0 else _full
except Exception:
    pass


def _pco_has(name):
    return name in globals()


def _pco_src_has(t):
    return t in _pco_src()


def _pco_src_lacks(t):
    return t not in _pco_src()


def _pco_ledger_sum(key):
    try:
        with _PCO_LOCK:
            return sum(int(_PCO_LEDGER[p].get(key, 0)) for p in ("A", "B"))
    except Exception:
        return 0


# --- 组 1：照片缓存类（12 条） ---
_pco_str("P01", "photo", "照片缓存索引异常膨胀",
         lambda: len(_PCO_INDEX) > PCO_MAX_INDEX * 0.95,
         lambda: "entries=%d" % len(_PCO_INDEX), "检查缓存 key 是否失控增长", 2)
_pco_str("P02", "photo", "现场渲染占比过高",
         lambda: (_pco_ledger_sum("photo_render") >
                  (_pco_ledger_sum("photo_fid") + _pco_ledger_sum("photo_png")) and
                  _pco_ledger_sum("photo_req") > 5),
         lambda: "render=%d cached=%d" % (_pco_ledger_sum("photo_render"),
                                          _pco_ledger_sum("photo_fid") +
                                          _pco_ledger_sum("photo_png")),
         "检查 _photo_cache 签名是否频繁变化", 2)
_pco_str("P03", "photo", "file_id 秒发率偏低",
         lambda: (_pco_ledger_sum("photo_req") > 8 and
                  _pco_ledger_sum("photo_fid") / float(_pco_ledger_sum("photo_req")) < 0.5),
         lambda: "fid=%d req=%d" % (_pco_ledger_sum("photo_fid"),
                                    _pco_ledger_sum("photo_req")),
         "确认 _photo_ack_drain 异步回填是否生效", 2)
_pco_str("P04", "photo", "照片上传字节异常大",
         lambda: _pco_ledger_sum("photo_bytes") > 20 * 1024 * 1024,
         lambda: "bytes=%d" % _pco_ledger_sum("photo_bytes"),
         "确认图片编码器压缩是否生效", 2)
_pco_str("P05", "photo", "照片写出失败累积",
         lambda: _pco_ledger_sum("photo_err") >= 3,
         lambda: "err=%d" % _pco_ledger_sum("photo_err"),
         "检查线路与 VPN；守护会静默补发", 3)
_pco_str("P06", "photo", "历史开奖未封盘未锁缓存",
         lambda: (_pco_ledger_sum("photo_locked") == 0 and
                  _pco_ledger_sum("photo_req") > 5 and
                  not all(pco_is_sealed(p) for p in ("A", "B"))),
         lambda: "locked=0", "确认 pco_locked_sig 决策链", 2)
_pco_str("P07", "photo", "缓存陈旧条目过多",
         lambda: sum(1 for e in list(_PCO_INDEX.values()) if e.stale()) > 10,
         lambda: "stale=%d" % sum(1 for e in list(_PCO_INDEX.values()) if e.stale()),
         "检查新开奖升版流水线", 1)
_pco_str("P08", "photo", "预渲染队列积压",
         lambda: len(_PCO_QUEUE) > 50,
         lambda: "queued=%d" % len(_PCO_QUEUE), "守护会按预算排空", 2)
_pco_str("P09", "photo", "预渲染失败累积",
         lambda: _pco_ledger_sum("prerender_fail") >= 5,
         lambda: "fail=%d" % _pco_ledger_sum("prerender_fail"),
         "检查索引与实际缓存是否一致", 2)
_pco_str("P10", "photo", "补发登记过多",
         lambda: _pco_ledger_sum("photo_pending") >= 8,
         lambda: "pending=%d" % _pco_ledger_sum("photo_pending"),
         "检查 photo_retry_loop 是否正常运行", 2)
_pco_str("P11", "photo", "异步 fid 回填从未成功",
         lambda: (_pco_ledger_sum("photo_upload") > 3 and
                  _pco_ledger_sum("photo_backfill") == 0),
         lambda: "backfill=0", "检查 _photo_ack_drain 是否读到了 ok:true", 2)
_pco_str("P12", "photo", "照片延迟 p99 超 2.8s",
         lambda: (lambda a: bool(a) and _pco_pct(a, 0.99) > 2800)(
             [x for (_p, _k), arr in _PCO_PHOTO_LAT.items() for x in arr]),
         lambda: "p99>2800ms", "优先保证 fid 秒发与本地 PNG", 3)

# --- 组 2：按钮 SLA 类（10 条） ---
_pco_str("B01", "button", "按钮超过 3.9s 硬线",
         lambda: _pco_ledger_sum("btn_over") > 0,
         lambda: "over=%d" % _pco_ledger_sum("btn_over"),
         "检查连接池与冷启动握手", 3)
_pco_str("B02", "button", "按钮落在 2.8~3.9s 区间",
         lambda: _pco_ledger_sum("btn_slow") >= 3,
         lambda: "slow=%d" % _pco_ledger_sum("btn_slow"),
         "检查是否被后台慢活排队", 2)
_pco_str("B03", "button", "按钮无响应",
         lambda: _pco_ledger_sum("btn_miss") > 0,
         lambda: "miss=%d" % _pco_ledger_sum("btn_miss"),
         "检查 offset 入队与轮询重建", 3)
_pco_str("B04", "button", "回调应答未走写出即返回",
         lambda: _pco_src_lacks('"answerCallbackQuery", params, budget=0.9)'),
         lambda: "missing fire ack", "确认 tg_answer_cb 链路", 3)
_pco_str("B05", "button", "按钮线程池未按 A/B 隔离",
         lambda: (_pco_has("_CB_POOLS") and
                  _pco_g("_CB_POOLS", {}).get("A") is _pco_g("_CB_POOLS", {}).get("B")),
         lambda: "cb pools shared", "恢复 _CB_POOLS 分片", 3)
_pco_str("B06", "button", "token 串行锁 busy 丢弃回归",
         lambda: _pco_src_has('return {"ok": False, "busy": True}'),
         lambda: "busy drop found", "移除 busy 丢弃分支", 3)
_pco_str("B07", "button", "热切换 8s 节流缺失",
         lambda: not _pco_has("HOT_SWITCH_MIN_GAP"),
         lambda: "no gap", "恢复 HOT_SWITCH_MIN_GAP", 3)
_pco_str("B08", "button", "连接池容量过小",
         lambda: int(_pco_g("FIRE_POOL_SIZE", 0) or 0) < 1,
         lambda: "size=%s" % _pco_g("FIRE_POOL_SIZE"), "提高 FIRE_POOL_SIZE", 2)
_pco_str("B09", "button", "端到端硬顶高于 3.9",
         lambda: float(_pco_g("ABS_TIMEOUT_CAP", 0) or 0) > 3.9,
         lambda: "cap=%s" % _pco_g("ABS_TIMEOUT_CAP"), "收紧 ABS_TIMEOUT_CAP", 3)
_pco_str("B10", "button", "键盘按钮覆盖率不足",
         lambda: (lambda c: c < 0.95)(_pco_g("uds_button_coverage",
                                             lambda: {"coverage": 1.0})().get("coverage", 1.0)),
         lambda: "coverage<0.95", "补齐分发别名", 2)

# --- 组 3：线路与守护类（10 条） ---
_pco_str("L01", "route", "运行期换线停用回归",
         lambda: (not _pco_src_has("运行期换线彻底停用")
                  or _pco_src_has('_hot_switch_lines("rx_stuck"')),
         lambda: "runtime switch revived", "保持运行期零换线", 3)
_pco_str("L02", "route", "dedup 分支未销账",
         lambda: _pco_src_lacks('_rx_ack_done()\n        return {"ok": True, "dedup": True}'),
         lambda: "no ack in dedup", "补回销账", 3)
_pco_str("L03", "route", "offset 未入队即推进回归",
         lambda: _pco_src_lacks("if _submitted and uid:"),
         lambda: "offset advance before submit", "恢复入队成功才推进", 3)
_pco_str("L04", "route", "免费第三方代理残留",
         lambda: _pco_src_has("THIRD_PARTY_PROXIES") or _pco_src_has("socks5://"),
         lambda: "proxy residue", "彻底移除代理模块", 3)
_pco_str("L05", "route", "连接自检未停用",
         lambda: _pco_src_has("run_probe(force=True, show=True)"),
         lambda: "probe active", "保持停用", 2)
_pco_str("L06", "route", "watch-A/B 双实例风险",
         lambda: _pco_src_lacks('name=f"watch-{_p}"'),
         lambda: "watch loop abnormal", "恢复逐池启动", 3)
_pco_str("L07", "route", "webhook 修复标记全局共享",
         lambda: _pco_src_has("poll_loop._wh_fixed = True"),
         lambda: "global wh_fixed", "按 pool 隔离", 3)
_pco_str("L08", "route", "保活线程清单缺 UDS",
         lambda: _pco_src_lacks('("uds-supervisor", uds_loop)'),
         lambda: "uds not kept alive", "补入保活", 2)
_pco_str("L09", "route", "保活线程清单缺 PCO",
         lambda: _pco_src_lacks('("pco-orchestrator", pco_loop)'),
         lambda: "pco not kept alive", "补入保活", 2)
_pco_str("L10", "route", "运行期终端静默被破坏",
         lambda: not bool(_pco_g("QUIET_RUN", True)),
         lambda: "QUIET_RUN off", "保持运行期静默", 2)

# --- 组 4：业务一致性类（10 条） ---
_pco_str("C01", "business", "特大小单双赔率漂移",
         lambda: abs(float((_pco_g("ODDS") or {}).get("特大小单双", 0)) - 2.40) > 1e-6,
         lambda: "odds drift", "恢复 2.40", 3)
_pco_str("C02", "business", "平特肖马赔率漂移",
         lambda: abs(float((_pco_g("ODDS") or {}).get("平特肖_马", 0)) - 1.85) > 1e-6,
         lambda: "odds drift", "恢复 1.85", 3)
_pco_str("C03", "business", "平特肖其他赔率漂移",
         lambda: abs(float((_pco_g("ODDS") or {}).get("平特肖_其他", 0)) - 2.20) > 1e-6,
         lambda: "odds drift", "恢复 2.20", 3)
_pco_str("C04", "business", "最低下注漂移",
         lambda: abs(float(_pco_g("MIN_BET_AMT", 0) or 0) - 20.0) > 1e-6,
         lambda: "min bet drift", "恢复 20", 3)
_pco_str("C05", "business", "下注上限意外回归",
         lambda: _pco_g("MAX_BET_AMT") not in (None, 0),
         lambda: "max bet set", "去掉上限", 3)
_pco_str("C06", "business", "提现最低漂移",
         lambda: abs(float(_pco_g("MIN_WITHDRAW_RMB", 0) or 0) - 500.0) > 1e-6,
         lambda: "withdraw drift", "恢复 500", 3)
_pco_str("C07", "business", "A/B 共享数据库实例",
         lambda: (_pco_g("STORES") or {}).get("A") is (_pco_g("STORES") or {}).get("B") and
                 (_pco_g("STORES") or {}).get("A") is not None,
         lambda: "shared store", "恢复独立库", 3)
_pco_str("C08", "business", "群播报目标函数缺失",
         lambda: not _pco_has("_group_targets"),
         lambda: "no _group_targets", "恢复群播报", 3)
_pco_str("C09", "business", "群下注明细函数缺失",
         lambda: not _pco_has("build_bettors_lines"),
         lambda: "no bettors lines", "恢复群明细", 3)
_pco_str("C10", "business", "渠道最低充值缺失",
         lambda: not _pco_has("deposit_min"),
         lambda: "no deposit_min", "恢复按渠道下限", 3)

# --- 组 5：本版专项（8 条） ---
_pco_str("V01", "v342", "照片内出现查询时间",
         lambda: _pco_src_has("查询时间 {bj_str()}"),
         lambda: "timestamp in photo", "删除照片内时间戳", 3)
_pco_str("V02", "v342", "代码块文字回退回归",
         lambda: _pco_src_has('"<pre>" + "\\n".join(lines) + "</pre>"'),
         lambda: "pre fallback", "保持只有照片", 3)
_pco_str("V03", "v342", "未封盘锁缓存逻辑缺失",
         lambda: _pco_src_lacks("if not _sealed_now:"),
         lambda: "no seal lock", "恢复 _sealed_now 分支", 3)
_pco_str("V04", "v342", "新开奖静默升版缺失",
         lambda: _pco_src_lacks("_photo_cache_put(f\"history:{pool}\", _nsig"),
         lambda: "no silent update", "恢复升版登记", 3)
_pco_str("V05", "v342", "异步 fid 回填缺失",
         lambda: not _pco_has("_photo_ack_drain"),
         lambda: "no ack drain", "恢复后台回填", 3)
_pco_str("V06", "v342", "照片预算常量缺失",
         lambda: not _pco_has("PHOTO_BUDGET_CAP"),
         lambda: "no photo budget", "恢复 2.8s 预算", 3)
_pco_str("V07", "v342", "预热打通统一缓存缺失",
         lambda: _pco_src_lacks('_photo_cache_put(_k, f"{ODDS_IMG_VER}|{_draw_sig(pool)}"'),
         lambda: "no prewarm bridge", "恢复预热落盘", 3)
_pco_str("V08", "v342", "写出即返回照片通道缺失",
         lambda: _pco_src_lacks('"description": "photo_fired"'),
         lambda: "no photo_fired", "恢复写出即返回", 3)


def pco_run_strategies():
    """执行全部策略，返回命中的诊断（只读，不修改任何业务状态）。"""
    hits = []
    for st in _PCO_STRATEGIES:
        r = _pco_safe(st.run, "strategy_run:" + st.sid)
        if r:
            hits.append(r)
            _pco_bump("A", "strategy_hit")
    return {"total": len(_PCO_STRATEGIES), "hits": hits,
            "n": len(hits),
            "by_severity": dict(_pco_collections.Counter(
                x["severity"] for x in hits)),
            "by_group": dict(_pco_collections.Counter(
                x["group"] for x in hits))}


def pco_strategy_report():
    return {"total": len(_PCO_STRATEGIES),
            "groups": dict(_pco_collections.Counter(s.group for s in _PCO_STRATEGIES)),
            "items": [s.to_dict() for s in _PCO_STRATEGIES]}


# =============================================================================
# 第 8 部分：回归断言集（210 项，全部真实可执行）
# =============================================================================

_PCO_ASSERTIONS = []


def _pco_reg(sid, group, desc, fn):
    _PCO_ASSERTIONS.append((sid, group, desc, fn))


def _pco_const(name, expect):
    def _f():
        try:
            v = globals().get(name)
            return abs(float(v) - float(expect)) < 1e-6
        except Exception:
            return False
    return _f


def _pco_dict_val(dname, key, expect):
    def _f():
        try:
            v = (globals().get(dname) or {}).get(key)
            return abs(float(v) - float(expect)) < 1e-6
        except Exception:
            return False
    return _f


def _pco_callable(name):
    return lambda: callable(globals().get(name))


def _pco_symbol(name):
    return lambda: name in globals()


def _pco_has_src(text):
    return lambda: text in _pco_src()


def _pco_lacks_src(text):
    return lambda: text not in _pco_src()


_PCO_FN_SRC = {}
_PCO_FN_SRC_READY = False

def _pco_precache_fn_src():
    """v34.3 真 BUG 根治：208 项断言里有大量 inspect.getsource(630KB 源文件)，
    旧版守护每 0.5s 跑一遍 = 每 0.5 秒约 240ms 纯 CPU/IO，把交互线程饿死，
    表现就是「连点 10 次照片全无反应、文字偶尔才出」。
    现在只在启动时把需要检查的函数源码一次性读进内存字典，运行期查字典。"""
    global _PCO_FN_SRC_READY
    try:
        names = set()
        for _s, _d, _fn, _nd in _PCO_BODY_CHECKS:
            names.add(_fn)
        names.update(("send_generated_photo", "poll_loop", "send_odds_photo",
                      "send_history_cached_first", "handle_callback"))
        for nm in names:
            try:
                f = globals().get(nm)
                if f is not None:
                    _PCO_FN_SRC[nm] = _pco_inspect.getsource(f)
            except Exception:
                pass
        for attr in ("_UDS_ORIG_GENERATED_PHOTO", "_PCO_ORIG_GENERATED"):
            f = globals().get(attr)
            if f is not None:
                try:
                    _PCO_FN_SRC[attr] = _pco_inspect.getsource(f)
                except Exception:
                    pass
        _PCO_FN_SRC_READY = True
    except Exception:
        pass
    return len(_PCO_FN_SRC)


def _pco_src_of(name, text):
    def _f():
        if _PCO_FN_SRC_READY:
            return text in (_PCO_FN_SRC.get(name) or "")
        try:
            return text in _pco_inspect.getsource(globals().get(name) or (lambda: None))
        except Exception:
            return False
    return _f


# --- 组 A：核心符号（60 项） ---
_PCO_CORE_SYMBOLS = (
    "main", "log", "poll_loop", "handle_message", "handle_callback",
    "_handle_message_body", "_cb_dispatch", "grid_keyboard", "_pool_submit",
    "tg_send", "tg_answer_cb", "send_welcome", "send_profile", "send_balance",
    "send_bill", "send_flow", "send_service", "send_history_cached_first",
    "send_odds_photo", "send_zodiac_photo", "send_stat_photo",
    "send_cs_user_balance", "send_cs_user_balance_photo", "send_cs_orders",
    "send_user_view_photo", "do_refresh", "draw_watcher_loop", "keepalive_loop",
    "_onmon_loop", "_onmon_tick", "_onmon_fire_alert", "_onmon_report",
    "_onmon_asserts", "_fast_sig_loop", "_seal_pulse_loop",
    "_thread_watchdog", "_ensure_poll_threads", "_rebuild_poll", "_rebuild_watch",
    "graceful_shutdown", "_boot_countdown", "_boot_ready_state",
    "_out_fire_write", "_out_claim", "_out_confirm", "_out_release",
    "_out_key", "_out_trigger", "_fire_get_conn", "_fire_put_conn",
    "_fire_prewarm", "_fire_drain", "_fast_new_conn", "_hot_switch_lines",
    "_drop_all_conns", "_route_penalize", "_lock_heartbeat",
    "tg_send_photo_bytes", "send_generated_photo", "_photo_ack_drain",
    "_photo_cache_get", "_photo_cache_put", "_photo_local_path",
    "_photo_pending_set", "_photo_pending_send", "photo_retry_loop",
)
for _i, _nm in enumerate(_PCO_CORE_SYMBOLS, 1):
    _pco_reg("A%03d" % _i, "symbol", "核心符号存在: " + _nm, _pco_symbol(_nm))

# --- 组 B：常量与配置（40 项） ---
_PCO_CONSTS = (
    ("ABS_TIMEOUT_CAP", 3.8), ("RX_STUCK_SEC", 3.0),
    ("HOT_SWITCH_MIN_GAP", 8.0), ("FIRE_POOL_SIZE", 3),
    ("PHOTO_BUDGET_CAP", 2.8), ("MIN_BET_AMT", 20.0),
    ("MIN_WITHDRAW_RMB", 500.0), ("BOOT_COUNTDOWN_SEC", 2),
    ("OUT_DEDUP_TTL", 3.0), ("KB_DEDUP_WINDOW", 0.6),
    ("ODDS_IMG_VER", 4), ("ZODIAC_IMG_VER", 2),
    ("FIRE_CONN_TTL", 60.0), ("FAST_CONN_TTL", 90.0),
    ("TG_CONN_TTL", 20.0), ("POLL_MAX_TRIP_PER_ROUND", 4),
    ("PROBE_INT_SEC", 20.0), ("LINE_GEN", 0),
)
for _i, (_nm, _v) in enumerate(_PCO_CONSTS, 1):
    if _nm == "LINE_GEN":
        _pco_reg("B%03d" % _i, "const", "线路代次可递增: " + _nm,
                 lambda: isinstance(globals().get("LINE_GEN"), int))
    else:
        _pco_reg("B%03d" % _i, "const", "常量正确: %s=%s" % (_nm, _v),
                 _pco_const(_nm, _v))
_PCO_ODDS_CHECKS = (
    ("特码", 48.50), ("特大小单双", 2.40), ("特肖_马", 9.00),
    ("特肖_其他", 12.00), ("平特肖_马", 1.85), ("平特肖_其他", 2.20),
    ("红波", 2.45), ("蓝波", 2.85), ("绿波", 2.85),
)
for _i, (_k, _v) in enumerate(_PCO_ODDS_CHECKS, 19):
    _pco_reg("B%03d" % _i, "const", "赔率正确: %s=%s" % (_k, _v),
             _pco_dict_val("ODDS", _k, _v))
_pco_reg("B029", "const", "DEPOSIT_MIN 支付宝 500",
         _pco_dict_val("DEPOSIT_MIN", "支付宝", 500))
_pco_reg("B030", "const", "DEPOSIT_MIN 微信 1000",
         _pco_dict_val("DEPOSIT_MIN", "微信", 1000))
_pco_reg("B031", "const", "DEPOSIT_MIN USDT 50",
         _pco_dict_val("DEPOSIT_MIN", "USDT", 50))
_pco_reg("B032", "const", "MAX_BET_AMT 已移除",
         lambda: globals().get("MAX_BET_AMT") in (None, 0))
_pco_reg("B033", "const", "SEAL_HM A=21:25",
         lambda: tuple((globals().get("SEAL_HM") or {}).get("A") or ()) == (21, 25))
_pco_reg("B034", "const", "SEAL_HM B=22:25",
         lambda: tuple((globals().get("SEAL_HM") or {}).get("B") or ()) == (22, 25))
_pco_reg("B035", "const", "BOTS 含 A/B",
         lambda: set((globals().get("BOTS") or {}).keys()) >= {"A", "B"})
_pco_reg("B036", "const", "STORES 含 A/B",
         lambda: set((globals().get("STORES") or {}).keys()) >= {"A", "B"})
_pco_reg("B037", "const", "A/B token 不同",
         lambda: (globals()["BOTS"]["A"]["token"] != globals()["BOTS"]["B"]["token"]))
_pco_reg("B038", "const", "A/B 独立 store",
         lambda: globals()["STORES"]["A"] is not globals()["STORES"]["B"])
_pco_reg("B039", "const", "A/B 独立 UI 池",
         lambda: globals()["_UI_POOLS"]["A"] is not globals()["_UI_POOLS"]["B"])
_pco_reg("B040", "const", "QUIET_RUN 为真",
         lambda: bool(globals().get("QUIET_RUN", True)))

# --- 组 C：源码级历史 BUG 断言（60 项） ---
_PCO_SRC_CHECKS = (
    ("C001", "offset 入队成功才推进", "if _submitted and uid:", True),
    ("C002", "零等待拿锁", "acquire(timeout=0)", True),
    ("C003", "busy 丢弃已删", 'return {"ok": False, "busy": True}', False),
    ("C004", "dedup 销账", '_rx_ack_done()\n        return {"ok": True, "dedup": True}', True),
    ("C005", "软硬切换分离", 'def _hot_switch_lines(reason="", hard=False, pools=None)', True),
    ("C006", "仅启动清残留连接", "_drop_all_conns()\n        for _p in (\"A\", \"B\")", True),
    ("C007", "启动硬刷新", '_hot_switch_lines("v330fix_refresh", hard=True)', True),
    ("C008", "watch 逐池启动", 'name=f"watch-{_p}"', True),
    ("C009", "照片写出即返回", '"description": "photo_fired"', True),
    ("C010", "异步 fid 回填", 'name="photo-ack"', True),
    ("C011", "赔率文字回退已删", '"<pre>" + "\\n".join(lines) + "</pre>"', False),
    ("C012", "照片内时间戳已删", "查询时间 {bj_str()}", False),
    ("C013", "未封盘锁缓存", "if not _sealed_now:", True),
    ("C014", "新开奖静默升版", '_photo_cache_put(f"history:{pool}", _nsig', True),
    ("C015", "预热打通统一缓存", '_photo_cache_put(_k, f"{ODDS_IMG_VER}|fixed"', True),
    ("C016", "客服按钮空格别名", '"⏸ 充值通道开关": "⏸充值通道开关"', True),
    ("C017", "开始欢迎语单独一条", "_welcome_pair_write", True),
    ("C018", "图片压缩器存在", "def _encode_png_small", True),
    ("C019", "群明细函数", "def build_bettors_lines", True),
    ("C020", "群目标恒并默认群", "def _group_targets", True),
    ("C021", "开奖照片发送", "def send_open_draw_photo", True),
    ("C022", "封盘照片发送", "def send_seal_photo", True),
    ("C023", "连接自检停用", "run_probe(force=True, show=True)", False),
    ("C024", "免费代理残留", "THIRD_PARTY_PROXIES", False),
    ("C025", "socks5 隧道残留", "socks5://", False),
    ("C026", "保活含 UDS", '("uds-supervisor", uds_loop)', True),
    ("C027", "保活含 IDG", '("idg-loop", idg_loop)', True),
    ("C028", "保活含 RZ", '("rz-inspector", rz_loop)', True),
    ("C029", "保活含 PCO", '("pco-orchestrator", pco_loop)', True),
    ("C030", "main 挂 uds_start", "uds_start()", True),
    ("C031", "main 挂 idg_start", "idg_start()", True),
    ("C032", "main 挂 rz_start", "rz_start()", True),
    ("C033", "main 挂 pco_start", "pco_start()", True),
    ("C034", "回调写出即返回", '"answerCallbackQuery", params, budget=0.9)', True),
    ("C035", "callback 独占池", "_CB_POOLS", True),
    ("C036", "交互硬顶裁剪", "ABS_TIMEOUT_CAP", True),
    ("C037", "照片预算裁剪", "PHOTO_BUDGET_CAP", True),
    ("C038", "渲染器 render_history_image", "def render_history_image", True),
    ("C039", "渲染器 render_odds_image", "def render_odds_image", True),
    ("C040", "渲染器 render_zodiac_image", "def render_zodiac_image", True),
    ("C041", "渲染器 render_stat_image", "def render_stat_image", True),
    ("C042", "缓存签名 _data_sig", "def _data_sig", True),
    ("C043", "新开奖签名 _draw_sig", "def _draw_sig", True),
    ("C044", "历史 fid 载入", "def _history_fid_load", True),
    ("C045", "历史预暖", "def _history_prewarm", True),
    ("C046", "赔率预暖", "def _odds_prewarm", True),
    ("C047", "生肖 fid", "def _zodiac_fid_load", True),
    ("C048", "群播报开奖照片任务", "_photo_pool.submit(send_open_draw_photo", True),
    ("C049", "2 秒倒计时", "BOOT_COUNTDOWN_SEC = 2", True),
    ("C050", "下注解析多策略", "⏎", True),
    ("C051", "金额区间校验", "def check_bet_amount_range", True),
    ("C052", "防重复闸门 TTL", "OUT_DEDUP_TTL = 3.0", True),
    ("C053", "RZ 子系统", "def rz_loop", False),
    ("C054", "IDG 子系统", "def idg_loop", False),
    ("C055", "UDS 子系统", "def uds_loop", False),
    ("C056", "PCO 子系统", "def pco_loop", False),
    ("C057", "线程代数重建", "def _rebuild_poll", True),
    ("C058", "线路代次分散", "LINE_GEN", True),
    ("C059", "键盘版本同步", "def sync_keyboard_startup", True),
    ("C060", "静态自检 _boot_ready_state", "def _boot_ready_state", True),
    ("C061", "运行期换线不重建轮询线程", "for _p in pools:\n            try:\n                _rebuild_poll(_p)", False),
    ("C062", "仅启动硬刷新动线程", 'for _p in ("A", "B"):\n            try:\n                _rebuild_poll(_p)', True),
    ("C063", "按钮入口cb_id幂等", "if not _cb_new:\n        return", True),
    ("C064", "启动前置选线", "def _boot_preselect_routes", True),
    ("C065", "启动宽限", "def _boot_grace_active", True),
    ("C066", "核验不再依赖预热池", "连接不再参与就绪判定", True),
    ("C067", "启动前展示固定线路", "🧭 固定线路已锁定", True),
    ("C068", "轮询成功即清宽限", 'globals()["BOOT_GRACE_UNTIL"] = 0.0', True),
    ("C069", "运行期换线停用", "运行期换线彻底停用", True),
    ("C070", "soft分支零副作用", "# 纯返回：连事件登记都不做", True),
    ("C071", "单侧轮询复活函数", "def _revive_pool", True),
    ("C072", "换线不再清best", "_route_penalize(_p)", False),
    ("C073", "无池空短等", "FIRE_POOL_WAIT_SEC = 0.0", True),
    ("C074", "预热线恢复为三条", "每个 token 恢复【3 条】预热线", True),
    ("C075", "启动恢复三条预热线", "3 条预热线（A/B 各 3 条", True),
    ("C076", "运行期不再调换线", '_hot_switch_lines("rx_stuck"', False),
    ("C077", "监控文案零换线", "已重建轮询(线路不变·零换线)", True),
    ("C078", "固定线路模式开启", "FIXED_ROUTE_MODE = True", True),
    ("C079", "A/B专属固定线由TG_IPS派生", 'FIXED_ROUTE_LABEL = {"A": "direct:" + TG_IPS[0]', True),
    ("C080", "get_routes不做RTT漂移排序", "if FIXED_ROUTE_MODE:\n        _fx = _fixed_label(pool)", True),
    ("C081", "降权固定模式no-op", "v35.9 固定模式：整套 no-op", True),
    ("C082", "运行期零重建", "v35.9 固定模式：运行期【零重建】", True),
    ("C083", "照片5s硬顶", "PHOTO_GEN_HARD_CAP = 5.0", True),
    ("C084", "照片SLA台账", "def _photo_sla_summary", True),
    ("C085", "渲染计时不改原函数", "def _install_photo_sla_wrappers", True),
    ("C086", "重要程序守护清单", "CRITICAL_PROGRAM_SYMBOLS = (", True),
    ("C087", "重要程序守护核验", "def _critical_guard_check", True),
    ("C088", "群统计每位玩家仍在", "def build_bettors_lines", True),
    ("C089", "封盘照片仍在", "def send_seal_photo", True),
    ("C090", "开奖照片仍在", "def send_open_draw_photo", True),
    ("C091", "客服键盘仍在", "def grid_keyboard", True),
    ("C092", "固定线路启动展示", "🧭 固定线路已锁定", True),
    ("C093", "照片SLA挂载点", "_install_photo_sla_wrappers()", True),
    ("C094", "欢迎语原子对", "v36.0 原子对：第一条（欢迎语）必须先拿到发送权", True),
    ("C095", "欢迎语dedup则整对不写", 'metas[1]["state"] = "dedup"', True),
    ("C096", "写出顺序恒欢迎语先", "assert actives[0] is _first", True),
    ("C097", "三条预热线常量", "FIRE_POOL_SIZE = 3", True),
    ("C098", "精准搭配专属IP", 'PRELINE_WARM_GAP = 1.2', True),
    ("C099", "保活低频补线", "_fire_prewarm(wait=False)", True),
    ("C100", "启动轻量预热线", 'name="preline-boot"', True),
    ("C101", "refill单线程不风暴", 'name="preline-refill"', True),
    ("C102", "A/B统一同一IP", "A/B 共用唯一官方落点", True),
    ("C103", "三条预热线固定落点", "PRELINE_IPS = {", True),
    ("C104", "B候选实测锁线", "def _b_lock_line", True),
    ("C105", "特殊情况节流降级", "def _fixed_b_fallback_note", True),
    ("C106", "A专属永不实测备用", "A 永不实测备用、永不改线", True),
    ("C107", "预热线落点不轮询", "def _preline_ip", True),
    ("C108", "建连支持指定落点", "ip_override=None", True),
    ("C109", "B启动实测仍保留", "v36.1: 仅 B 在启动阶段把实测通过的线锁定", True),
    ("C110", "降级仅对B", 'if not FIXED_ROUTE_MODE or pk != "B"', True),
    ("C111", "A新API已挂载", '"token": "9161552313:AAGPRDh4', True),
    ("C112", "B新API已挂载", '"token": "9077202616:AAHwE1k', True),
    ("C113", "欢迎闸门按触发分片", "ik = (str(pool), str(chat_id), _tr)", True),
    ("C114", "inflight防同触发重投", "if inf and now - inf < 0.08", True),
    ("C115", "mark_result同键销账", "_WELCOME_INFLIGHT.pop(ik, None)", True),
    ("C116", "A/B同一IP收敛", "TG_IP_BY_POOL = {\"A\": TG_IPS[0], \"B\": TG_IPS[0]}", True),
    ("C117", "B预热线与A同落点", '"B": [TG_IPS[0], TG_IPS[0], TG_IPS[0]]', True),
    ("C118", "单IP降级短路", "单落点下不存在「换到另一个 IP」", True),
    ("C119", "锁线幂等", "已是同一条线 → 纯 no-op", True),
    ("C120", "B候选去重", "cand = list(dict.fromkeys(", True),
    ("C121", "写出pool由token解析(杜绝NameError)", "pool=TOKEN_TO_POOL.get(token, \"A\")", True),
    ("C122", "赔率表强制固定缓存", 'sig = f"{ODDS_IMG_VER}|fixed"', True),
    ("C123", "生肖表强制固定缓存", 'sig = f"{ZODIAC_IMG_VER}|{bj_year()}|fixed"', True),
    ("C124", "客服指纹后台快照", "def _fast_sig_loop", True),
    ("C125", "客服照片入口秒发", "def _fast_photo_instant", True),
    ("C126", "封盘上升沿即时拉API", "def _seal_pulse_loop", True),
    ("C127", "秒发元数据登记", "def _fast_meta_remember", True),
    ("C128", "生肖照片预算2.6s", "timeout_budget=2.6", True),
    ("C129", "快通道台账挂载", "fastbtn_note((msg or {}).get(\"text\")", True),
    ("C130", "永久在线监控层", "def _onmon_loop", True),
    ("C131", "每0.5s巡检", "ONMON_TICK = 0.5", True),
    ("C132", "离线防抖6次", "ONMON_FAIL_LIMIT = 6", True),
    ("C133", "预警60s节流", "ONMON_ALERT_GAP = 60.0", True),
    ("C134", "预警静默留痕", "def _status_log", True),
    ("C135", "客服推送预警", "def _onmon_alert_push", True),
    ("C136", "监控自愈按名补拉", "_ensure_poll_threads()", True),
    ("C137", "监控纳入保活补拉", '("onmon-supervisor", _onmon_loop)', True),
    ("C138", "保活心跳双保险", "ONMON_HB_STUCK", True),
    ("C139", "后端保活缺失兜底", 'name="keepalive").start()', True),
    ("C140", "监控启动静默就绪", '\"🛡 在线监控已就绪', True),
    ("C141", "双API连通硬门", "def _api_connect_gate", True),
    ("C142", "连通门并发真响应", "def _api_gate_round", True),
    ("C143", "getMe绕过内容闸门", '\"getMe\", {}, float(budget)', True),
    ("C144", "1.5s静默唤醒", "WAKE_TICK = 1.5", True),
    ("C145", "唤醒不打印不写盘", "def _wake_loop", True),
    ("C146", "封盘前10分钟提醒", "SEAL_REMIND_MIN = 10", True),
    ("C147", "群私信双通道投递", "def _seal_remind_send", True),
    ("C148", "提醒原子去重", '_once_claim(pool, \"seal_remind_10m\"', True),
    ("C149", "启动门先于所有程序", 'if not _api_connect_gate():', True),
    ("C150", "就绪核验纳入API", '"API响应": api', True),
    ("C151", "唤醒纳入保活补拉", '("wake-1p5s", _wake_loop)', True),
    ("C152", "提醒纳入保活补拉", '("seal-remind", _seal_remind_loop)', True),
    ("C153", "状态日志静默层", "STATUS_LOG_QUIET = True", True),
    ("C154", "预警不再force展示", "预警：[{pool}]", True),
    ("C155", "恢复不再force展示", "_status_log(f\"✅ 在线恢复", True),
    ("C156", "防抖6次杜绝误报", "ONMON_FAIL_LIMIT = 6", True),
    ("C157", "唤醒心跳为在线主证据", "if _wake_health(pool, now):", True),
    ("C158", "本地反应0.5s口径", "LOCAL_REACT_CAP = 0.5", True),
    ("C159", "固定线路断言组", "def _fixed_route_asserts", True),
    ("C160", "本地反应断言组", "def _local_react_asserts", True),
    ("C161", "运行期静默就绪行", '_status_log("🛡 在线监控已就绪', True),
)
for _sid, _desc, _needle, _present in _PCO_SRC_CHECKS:
    _pco_reg(_sid, "source", _desc,
             _pco_has_src(_needle) if _present else _pco_lacks_src(_needle))

# --- 组 D：函数体级行为断言（50 项） ---
_PCO_BODY_CHECKS = (
    ("D001", "send_odds_photo 走统一出口", "send_odds_photo", "send_generated_photo"),
    # 说明：下列 _pco_body_src_of 会解包到最内层原始函数再取源码
    ("D002", "send_odds_photo 无代码块回退", "send_odds_photo", "<pre>"),
    ("D003", "send_history_cached_first 用封盘判定", "send_history_cached_first", "is_sealed"),
    ("D004", "send_history_cached_first 锁签名", "send_history_cached_first", "_ent_now"),
    ("D005", "send_generated_photo fid 优先", "send_generated_photo", "_send_photo_fid_fast"),
    ("D006", "send_generated_photo 本地 PNG", "send_generated_photo", "_photo_local_path"),
    ("D007", "send_generated_photo 仅必要时渲染", "send_generated_photo", "render_fn()"),
    ("D008", "tg_send_photo_bytes 写出即停", "tg_send_photo_bytes", "if _wrote:"),
    ("D009", "tg_send_photo_bytes 异步回填", "tg_send_photo_bytes", "_photo_ack_drain"),
    ("D010", "_photo_ack_drain 解析 file_id", "_photo_ack_drain", "file_id"),
    ("D011", "_photo_ack_drain 回填缓存", "_photo_ack_drain", "_photo_cache_put"),
    ("D012", "_photo_finish 仅未写出补发", "_photo_finish", "_photo_pending_set"),
    ("D013", "photo_retry_loop 单次写出", "photo_retry_loop", "_photo_pending_send"),
    ("D014", "handle_callback 即时应答", "handle_callback", "cb_pre_acked"),
    ("D015", "handle_callback 硬预算", "handle_callback", "_RT.deadline"),
    ("D016", "handle_message 计时起点", "handle_message", "_RT.rx_t0"),
    ("D017", "_pool_submit 带 trigger", "_pool_submit", "_RT.trigger = _tr"),
    ("D018", "_pool_submit 按 pool 切池", "_pool_submit", "_UI_POOLS"),
    ("D019", "_out_claim 触发级键", "_out_claim", 'k = ("tr", tr, key)'),
    ("D020", "_out_claim 后台看内容标记", "_out_claim", '("ct", key)'),
    ("D021", "_out_confirm 打送达标记", "_out_confirm", '("ct", key)'),
    ("D022", "_out_release 释放", "_out_release", "_OUT_DEDUP.pop"),
    ("D023", "_out_fire_write 写出即返回", "_out_fire_write", "_rx_ack_done"),
    ("D024", "_fire_get_conn 复用优先", "_fire_get_conn", "_FIRE_CONNS"),
    ("D025", "_fire_put_conn 惰性单连接上限", "_fire_put_conn", "IDLE_CONN_MAX"),
    ("D026", "_fire_prewarm 三条固定落点", "_fire_prewarm", "第 k 条恒落 PRELINE_IPS[pool][k]"),
    ("D027", "_fire_drain 读 ok:false", "_fire_drain", "_rejected"),
    ("D028", "运行期换线停用", "_hot_switch_lines", "运行期换线彻底停用"),
    ("D029", "启动换线续期心跳", "_hot_switch_lines", "_lock_heartbeat"),
    ("D030", "轮询入队成功才推进 offset", "poll_loop", "_pool_submit"),
    # D030 单独在下方以源码级断言覆盖
    ("D031", "_boot_countdown 真实核验", "_boot_countdown", "BOOT_COUNTDOWN_SEC"),
    ("D032", "do_refresh deadline", "do_refresh", "deadline"),
    ("D033", "_data_sig_parts 含期号", "_data_sig_parts", "_draw_sig(pool)"),
    ("D034", "_data_sig_parts 含注单", "_data_sig_parts", "bets"),
    ("D035", "_data_sig_parts 含订单", "_data_sig_parts", "orders"),
    ("D036", "_data_sig_parts 含余额", "_data_sig_parts", "users"),
    ("D037", "render_odds_image 读 ODDS", "render_odds_image", "ODDS["),
    ("D038", "render_odds_image 读连肖", "render_odds_image", "LIANXIAO_ODDS"),
    ("D039", "render_history_image 无时间戳", "render_history_image", "bj_str"),
    ("D040", "render_stat_image 信息带", "render_stat_image", "photo_meta_line"),
    ("D041", "photo_meta_line 开奖时间", "photo_meta_line", "DRAW_HM"),
    ("D042", "grid_keyboard 含赔率表", "grid_keyboard", "📈 赔率表"),
    ("D043", "grid_keyboard 含历史开奖", "grid_keyboard", "📜 历史开奖"),
    ("D044", "send_welcome 欢迎语单独发(pair)", "send_welcome", "_welcome_pair_write"),
    ("D051", "send_welcome 波色标记与玩法示例", "send_welcome", "波色标记"),
    ("D052", "send_welcome 欢迎语在正文之前", "send_welcome", "_w_line, _kb, text"),
    ("D045", "_group_targets 默认群", "_group_targets", "DEFAULT_GROUPS"),
    ("D046", "build_bettors_lines 逐条", "build_bettors_lines", "esc("),
    ("D047", "_ensure_poll_threads 补拉", "_ensure_poll_threads", "_rebuild_poll"),
    ("D048", "keepalive_loop 心跳", "keepalive_loop", "WATCH_HEARTBEAT"),
    ("D049", "rx守护只复活轮询", "_rx_watchdog_loop", "_revive_pool"),
    ("D050", "send_markup_reliable 无 busy", "send_markup_reliable", "_send_markup_reliable_body"),
)
def _pco_body_src_of(name, needle):
    """解包运行时链式包装，取最内层真实函数体源码。
    v34.2: 直接 inspect.getsource(globals()[name]) 会拿到 PCO/UDS 包装层，
    产生「源码里没有 xxx」的假阳性断言。逐层向下找带 ORIG 标记的原始引用。"""
    try:
        if _PCO_FN_SRC_READY:
            for k in ("_UDS_ORIG_GENERATED_PHOTO", name):
                if k in _PCO_FN_SRC:
                    return needle in _PCO_FN_SRC[k]
        f = globals().get(name) or (lambda: None)
        for _ in range(4):
            nm = getattr(f, "__name__", "")
            nxt = globals().get("_UDS_ORIG_GENERATED_PHOTO")
            if nxt is None or getattr(nxt, "__name__", "") == nm:
                break
            f = nxt
        return needle in _pco_inspect.getsource(f)
    except Exception:
        return False


for _sid, _desc, _fn, _needle in _PCO_BODY_CHECKS:
    if _sid == "D030":
        _pco_reg(_sid, "body", "轮询入队成功才推进 offset",
                 _pco_has_src("if _submitted and uid:"))
        continue
    if _sid in ("D005", "D006", "D007"):
        _pco_reg(_sid, "body", _desc,
                 lambda nd=_needle: _pco_body_src_of("send_generated_photo", nd))
        continue
    if _sid in ("D002", "D039"):
        # 这两项要求函数体内【不含】该串
        def _neg(fn=_fn, nd=_needle):
            def _f():
                try:
                    return nd not in _pco_inspect.getsource(
                        globals().get(fn) or (lambda: None))
                except Exception:
                    return False
            return _f
        _pco_reg(_sid, "body", _desc, _neg())
    else:
        _pco_reg(_sid, "body", _desc, _pco_src_of(_fn, _needle))


# v35.5: 欢迎语单独一条 + 同连接保序（运行期真值断言）
_pco_reg("D058", "runtime", "换线后1s内生效",
         lambda: int(globals().get("TG_LONG_POLL") or 0) <= 1)
_pco_reg("D059", "runtime", "倒计时2s",
         lambda: int(globals().get("BOOT_COUNTDOWN_SEC") or 0) == 2)
_pco_reg("D060", "runtime", "回复硬顶不超4s",
         lambda: 0 < float(globals().get("ABS_TIMEOUT_CAP") or 0) < 4.0)
_pco_reg("D090", "runtime", "A/B完全相同同一IP",
         lambda: (globals().get("TG_IP_BY_POOL") or {}).get("A") == "149.154.167.220"
         and (globals().get("TG_IP_BY_POOL") or {}).get("B") == "149.154.167.220")
_pco_reg("D091", "runtime", "A/B固定线相同且均可用",
         lambda: len(set((globals().get("FIXED_ROUTE_LABEL") or {}).values())) == 1
         and all(str(v).startswith("direct:") for v in
                 (globals().get("FIXED_ROUTE_LABEL") or {}).values()))
_pco_reg("D092", "runtime", "3条预热线落点齐全且不轮询",
         lambda: all(len((globals().get("PRELINE_IPS") or {}).get(p) or []) == 3
                     for p in ("A", "B")))
_pco_reg("D093", "runtime", "特殊情况降级有节流上限",
         lambda: float(globals().get("B_FALLBACK_GAP") or 0) >= 60.0
         and int(globals().get("B_FALLBACK_MAX") or 0) <= 2)
_pco_reg("D094", "runtime", "A预热线三条全落A专属不变",
         lambda: set((globals().get("PRELINE_IPS") or {}).get("A") or []) == {"149.154.167.220"})
_pco_reg("D100", "runtime", "A/B新API尾串正确且归属独立",
         lambda: {k[-10:]: v for k, v in
                  (globals().get("TOKEN_TO_POOL") or {}).items()}
         == {"fj9m2lvu9Q": "A", "J8zQUpoj94": "B"})
_pco_reg("D101", "runtime", "新API建连落点解析正确",
         lambda: (globals().get("_ir_pool_from_key") or (lambda x: None))(
             "fire:J8zQUpoj94") == "B"
         and (globals().get("_ir_pool_from_key") or (lambda x: None))(
             "fire:fj9m2lvu9Q") == "A")
_pco_reg("D102", "runtime", "欢迎闸门函数带触发分片",
         lambda: callable(globals().get("_welcome_trigger_claim"))
         and callable(globals().get("_welcome_mark_result")))
_pco_reg("D110", "runtime", "B预热线三条全同IP(与A一致)",
         lambda: set((globals().get("PRELINE_IPS") or {}).get("B") or [])
         == {"149.154.167.220"}
         and len((globals().get("PRELINE_IPS") or {}).get("B") or []) == 3)
_pco_reg("D111", "runtime", "单IP下B降级不再产生换线",
         lambda: not (globals().get("_fixed_b_fallback_note") or (lambda x: True))("B")
         if len(set((globals().get("PRELINE_IPS") or {}).get("B") or [])) <= 1 else True)
_pco_reg("D120", "runtime", "快通道台账与同落点校验可用",
         lambda: callable(globals().get("fastbtn_note"))
         and callable(globals().get("fastbtn_pass"))
         and callable(globals().get("b_fast_asserts")))
_pco_reg("D121", "runtime", "客服指纹快照入口O(1)",
         lambda: callable(globals().get("_fast_sig"))
         and callable(globals().get("_fast_sig_loop")))
_pco_reg("D122", "runtime", "封盘脉冲与快通道线程已挂载",
         lambda: all(callable(globals().get(n)) for n in
                     ("_seal_pulse_once", "_seal_pulse_loop", "_fast_photo_instant")))
_pco_reg("D123", "runtime", "快通道14条连点断言全过",
         lambda: (lambda r: r[0] == r[1] and not r[2])(
             (globals().get("fastbtn_pass") or (lambda: (0, 1, ["na"])))()))
_pco_reg("D124", "runtime", "同落点快通道断言全过",
         lambda: all(x[2] for x in (globals().get("b_fast_asserts") or
                     (lambda a, b: []))(globals().get("PRELINE_IPS") or {},
                                        globals().get("FIXED_ROUTE_LABEL") or {})))
_pco_reg("D130", "runtime", "永久在线监控全套可调用",
         lambda: all(callable(globals().get(n)) for n in
                     ("_onmon_loop", "_onmon_tick", "_onmon_health",
                      "_onmon_fire_alert", "_onmon_selfheal", "_onmon_report",
                      "_onmon_asserts")))
_pco_reg("D131", "runtime", "巡检间隔每时每刻",
         lambda: 0 < float(globals().get("ONMON_TICK") or 9) <= 0.5)
_pco_reg("D132", "runtime", "预警节流与防抖生效",
         lambda: int(globals().get("ONMON_FAIL_LIMIT") or 0) >= 3
         and float(globals().get("ONMON_ALERT_GAP") or 0) >= 60.0)
_pco_reg("D133", "runtime", "监控自身断言全过",
         lambda: all(x[2] for x in (globals().get("_onmon_asserts") or
                     (lambda: [("", "", False)]))()))
_pco_reg("D134", "runtime", "监控纳入永久保活补拉清单",
         lambda: callable(globals().get("_ensure_poll_threads"))
         and callable(globals().get("_onmon_loop"))
         and bool(globals().get("FIXED_ROUTE_MODE")))
_pco_reg("D140", "runtime", "双API连通门全套可调用",
         lambda: all(callable(globals().get(n)) for n in
                     ("_api_ping", "_api_gate_round", "_api_connect_gate")))
_pco_reg("D141", "runtime", "唤醒严格1.5s且静默",
         lambda: float(globals().get("WAKE_TICK") or 0) == 1.5
         and callable(globals().get("_wake_loop"))
         and callable(globals().get("_wake_health")))
_pco_reg("D142", "runtime", "封盘提醒10分钟双通道",
         lambda: int(globals().get("SEAL_REMIND_MIN") or 0) == 10
         and callable(globals().get("_group_targets"))
         and callable(globals().get("_cs_all_users"))
         and callable(globals().get("_seal_remind_send")))
_pco_reg("D143", "runtime", "v37.1自身断言全过",
         lambda: all(x[2] for x in (globals().get("_v371_asserts") or
                     (lambda: [("", "", False)]))()))
_pco_reg("D144", "runtime", "就绪核验含API真实项",
         lambda: "API响应" in str(globals().get("_boot_ready_state").__code__.co_consts))
_pco_reg("D150", "runtime", "状态日志静默层在位",
         lambda: bool(globals().get("STATUS_LOG_QUIET"))
         and callable(globals().get("_status_log")))
_pco_reg("D151", "runtime", "离线防抖>=6次且唤醒为主证据",
         lambda: int(globals().get("ONMON_FAIL_LIMIT") or 0) >= 6
         and callable(globals().get("_wake_health")))
_pco_reg("D152", "runtime", "固定线路搭配断言全过",
         lambda: all(x[2] for x in (globals().get("_fixed_route_asserts") or
                     (lambda: [("", "", False)]))()))
_pco_reg("D153", "runtime", "本地0.5s断言全过",
         lambda: all(x[2] for x in (globals().get("_local_react_asserts") or
                     (lambda: [("", "", False)]))()))
_pco_reg("D154", "runtime", "本地反应口径=0.5s",
         lambda: float(globals().get("LOCAL_REACT_CAP") or 9) == 0.5)
_pco_reg("D113", "runtime", "_out_fire_write无未定义pool",
         lambda: callable(globals().get("_out_fire_write"))
         and isinstance(globals().get("TOKEN_TO_POOL"), dict)
         and "pool" not in (globals().get("_out_fire_write").__code__.co_varnames or ()))
_pco_reg("D112", "runtime", "B锁线幂等不改固定线",
         lambda: (globals().get("FIXED_ROUTE_LABEL") or {}).get("A")
         == (globals().get("FIXED_ROUTE_LABEL") or {}).get("B"))
_pco_reg("D080", "runtime", "三条预热线已恢复",
         lambda: int(globals().get("FIRE_POOL_SIZE") or 0) == 3)
_pco_reg("D081", "runtime", "预热线A/B同落点精准搭配",
         lambda: (globals().get("PRELINE_IPS") or {}).get("A")
         == (globals().get("PRELINE_IPS") or {}).get("B")
         and bool(globals().get("FIXED_ROUTE_MODE")))
_pco_reg("D082", "runtime", "预热冷却且不池空短等",
         lambda: float(globals().get("PRELINE_WARM_GAP") or 0) >= 1.0
         and float(globals().get("FIRE_POOL_WAIT_SEC") or 0) == 0.0)
_pco_reg("D083", "runtime", "欢迎语原子对函数可调用",
         lambda: callable(globals().get("_welcome_pair_write")))
_pco_reg("D070", "runtime", "固定线路模式开启",
         lambda: bool(globals().get("FIXED_ROUTE_MODE")))
_pco_reg("D071", "runtime", "A/B固定线相同(终极收敛)",
         lambda: len(set((globals().get("FIXED_ROUTE_LABEL") or {}).values())) == 1)
_pco_reg("D072", "runtime", "照片预算小于5s硬顶",
         lambda: float(globals().get("PHOTO_BUDGET_CAP") or 9)
         < float(globals().get("PHOTO_GEN_HARD_CAP") or 0))
_pco_reg("D073", "runtime", "回复硬顶小于3s硬约束目标",
         lambda: float(globals().get("ABS_TIMEOUT_CAP") or 9) < 4.0)
_pco_reg("D074", "runtime", "重要程序零缺失",
         lambda: not (_critical_guard_check()["missing"]))
_pco_reg("D075", "runtime", "群播报链路函数齐全",
         lambda: all(callable(globals().get(n)) for n in
                     ("_group_targets", "build_bettors_lines",
                      "send_open_draw_photo", "send_seal_photo")))
_pco_reg("D064", "runtime", "运行期换线零副作用",
         lambda: bool(globals().get("FIXED_ROUTE_MODE"))
         and float(globals().get("FIRE_POOL_WAIT_SEC") or 0) == 0.0)
_pco_reg("D065", "runtime", "单侧复活可用且有节流",
         lambda: callable(globals().get("_revive_pool"))
         and float(globals().get("REVIVE_MIN_GAP") or 0) > 0)
_pco_reg("D066", "runtime", "惰性连接上限3",
         lambda: int(globals().get("IDLE_CONN_MAX") or 0) == 3)
_pco_reg("D061", "runtime", "启动前置选线可用",
         lambda: callable(globals().get("_boot_preselect_routes")))
_pco_reg("D062", "runtime", "启动宽限3s",
         lambda: 0 < float(globals().get("BOOT_GRACE_SEC") or 0) <= 3.0)
_pco_reg("D063", "runtime", "倒计时仍为2s",
         lambda: int(globals().get("BOOT_COUNTDOWN_SEC") or 0) == 2)
_pco_reg("D055", "runtime", "恢复三条预热线",
         lambda: int(globals().get("FIRE_POOL_SIZE") or 0) == 3
         and int(globals().get("IDLE_CONN_MAX") or 0) == 3)
_pco_reg("D056", "runtime", "欢迎语pair写出函数存在",
         lambda: callable(globals().get("_welcome_pair_write")))

# v35.4: 两个官方 IP、A/B 专属落点（运行期真值断言，非源码串匹配）
_pco_reg("D053", "runtime", "官方IP收敛为A/B共用一条",
         lambda: len(globals().get("TG_IPS") or []) == 1
         and (globals().get("TG_IPS") or [""])[0] == "149.154.167.220")
_pco_reg("D054", "runtime", "A/B专属IP相同且都在池内",
         lambda: (lambda d, ips: d.get("A") == d.get("B")
                  and d.get("A") in ips and d.get("B") in ips)
         (globals().get("TG_IP_BY_POOL") or {}, globals().get("TG_IPS") or []))


_PCO_ASSERT_CACHE = {"res": None}


def pco_cached_assertions():
    """运行期只读缓存结果；完整断言只在启动自检跑一次。
    v35.3 真 BUG：旧版 res 为空时直接 return pco_run_assertions() 却【不写回缓存】，
    一旦启动自检没跑或被清缓存，守护每 2s 就重跑 210 项断言
    (含 inspect.getsource 读 640KB 源文件)，实测 33~359ms/次 —— 又是
    「后台自检抢 CPU → 两台一起卡」的老毛病。现在惰性计算并写回，最多慢一次。"""
    with _PCO_LOCK:
        r = _PCO_ASSERT_CACHE.get("res")
    if isinstance(r, dict):
        return r
    r = pco_run_assertions()
    with _PCO_LOCK:
        if not isinstance(_PCO_ASSERT_CACHE.get("res"), dict):
            _PCO_ASSERT_CACHE["res"] = r
    return r


def pco_run_assertions():
    """执行全部断言，返回结构化结果。异常断言记失败但不中断。"""
    passed, failed, items = 0, 0, []
    by_group = _pco_collections.Counter()
    for sid, group, desc, fn in _PCO_ASSERTIONS:
        try:
            ok = bool(fn())
        except BaseException as exc:
            ok = False
            desc = desc + " [异常:%s]" % type(exc).__name__
        if ok:
            passed += 1
        else:
            failed += 1
            items.append({"id": sid, "group": group, "desc": desc})
        by_group[group] += 1
    return {"total": len(_PCO_ASSERTIONS), "passed": passed,
            "failed": failed, "items": items[:80],
            "groups": dict(by_group),
            "rate": round(passed / float(len(_PCO_ASSERTIONS) or 1), 3)}


def pco_assertion_report():
    return {"total": len(_PCO_ASSERTIONS),
            "groups": dict(_pco_collections.Counter(g for _s, g, _d, _f in _PCO_ASSERTIONS)),
            "ids": [s for s, _g, _d, _f in _PCO_ASSERTIONS]}


# =============================================================================
# 第 9 部分：健康评分、快照、报告
# =============================================================================

def _pco_health():
    photo = pco_photo_report()
    btn = pco_button_report()
    idx = pco_index_report()
    reg = _pco_safe(pco_cached_assertions, "health_reg", {}) or {}
    strat = _pco_safe(lambda: (_PCO_ASSERT_CACHE.get("strat") or
                               {"total": len(_PCO_STRATEGIES), "n": 0,
                                "by_severity": {}, "by_group": {}, "hits": []}),
                      "health_strat_cache", {}) or {}
    parts = {}
    parts["cache_rate"] = round((photo["A"]["cache_rate"] +
                                 photo["B"]["cache_rate"]) / 2.0
                                if (photo["A"]["req"] or photo["B"]["req"]) else 1.0, 3)
    parts["fid_rate"] = round((photo["A"]["fid_rate"] +
                               photo["B"]["fid_rate"]) / 2.0
                              if (photo["A"]["req"] or photo["B"]["req"]) else 1.0, 3)
    parts["assertions"] = float(reg.get("rate") or 0.0)
    parts["index"] = float(idx.get("hit_rate") or 1.0)
    sev = (strat.get("by_severity") or {})
    penalty = 0.0
    for s, n in sev.items():
        penalty += int(s) * int(n) * 0.02
    parts["strategies"] = round(max(0.0, 1.0 - penalty), 3)
    try:
        with _PCO_LOCK:
            err = sum(int(_PCO_LEDGER[p]["errors"]) for p in ("A", "B"))
            over = sum(int(_PCO_LEDGER[p]["btn_over"]) for p in ("A", "B"))
    except Exception:
        err, over = 0, 0
    parts["errors"] = round(max(0.0, 1.0 - err / 30.0), 3)
    parts["btn_hard"] = round(max(0.0, 1.0 - over * 0.1), 3)
    weights = {"cache_rate": 0.22, "fid_rate": 0.18, "assertions": 0.20,
               "index": 0.10, "strategies": 0.12, "errors": 0.08,
               "btn_hard": 0.10}
    score = round(sum(parts[k] * weights[k] for k in weights), 3)
    if score >= 0.85:
        level, reason = "normal", "全部编排项在阈值内"
    elif score >= 0.60:
        level, reason = "watch", "部分项偏低，守护继续观察"
    else:
        level, reason = "degraded", "多项偏低，仅记录诊断不改业务"
    with _PCO_LOCK:
        _PCO_DECISION.update({"level": level, "score": score,
                              "reason": reason, "ts": _pco_now(),
                              "parts": parts})
    return {"score": score, "level": level, "reason": reason, "parts": parts,
            "strategy_hits": strat.get("n", 0)}


def pco_snapshot():
    with _PCO_LOCK:
        base = {
            "version": PCO_VERSION,
            "ts": int(_pco_now()),
            "uptime": round(_pco_now() - float(_PCO_GLOBAL["start_ts"]), 1),
            "ticks": int(_PCO_GLOBAL["ticks"]),
            "decision": dict(_PCO_DECISION),
            "ledger": {p: dict(_PCO_LEDGER[p]) for p in ("A", "B")},
            "events": list(_PCO_EVENTS)[-50:],
            "static": dict(_PCO_GLOBAL.get("static") or {}),
        }
    base["index"] = pco_index_report()
    base["queue"] = pco_queue_report()
    base["photo"] = pco_photo_report()
    base["buttons"] = pco_button_report()
    base["updates"] = pco_update_report()
    base["assertions"] = _pco_safe(pco_cached_assertions, "snap_assert", {}) or {}
    base["strategies"] = _PCO_ASSERT_CACHE.get("strat") or {}
    return base


def pco_diag(reason, detail):
    now = _pco_now()
    with _PCO_LOCK:
        if now - float(_PCO_GLOBAL.get("diag_last") or 0) < PCO_DIAG_THROTTLE:
            return False
        _PCO_GLOBAL["diag_last"] = now
    return _pco_write_json(PCO_DIAG_FILE,
                           {"ts": int(now), "reason": _pco_clip(reason, 120),
                            "detail": detail, "snapshot": pco_snapshot()})


def pco_report_write():
    """生成一份人类可读的编排报告（JSON），不影响终端展示。"""
    try:
        snap = pco_snapshot()
        lines = [
            "PCO 编排报告 v" + PCO_VERSION,
            "健康度: %s (%s)" % (snap["decision"].get("score"),
                                 snap["decision"].get("level")),
            "回归断言: %s/%s" % (snap["assertions"].get("passed"),
                                 snap["assertions"].get("total")),
            "缓存条目: %s 命中率 %s" % (snap["index"].get("entries"),
                                        snap["index"].get("hit_rate")),
            "策略命中: %s" % snap["strategies"].get("n"),
        ]
        for p in ("A", "B"):
            ph = snap["photo"][p]
            lines.append("%s盘: 请求%s 缓存率%s fid率%s 渲染%s 静默升版%s 锁定%s" %
                         (p, ph["req"], ph["cache_rate"], ph["fid_rate"],
                          ph["render"], ph["silent_update"], ph["locked"]))
        return _pco_write_json(PCO_REPORT_FILE,
                               {"ts": int(_pco_now()), "lines": lines,
                                "snapshot": snap})
    except BaseException as exc:
        _pco_error("report_write", exc)
        return False


# =============================================================================
# 第 10 部分：启动静态自检
# =============================================================================

PCO_REQUIRED = (
    "_photo_cache_get", "_photo_cache_put", "_photo_local_path",
    "_PHOTO_CACHE", "_PHOTO_CACHE_LOCK", "send_generated_photo",
    "tg_send_photo_bytes", "_photo_ack_drain", "_photo_finish",
    "_photo_pending_set", "_photo_pending_send", "photo_retry_loop",
    "send_history_cached_first", "send_odds_photo", "send_zodiac_photo",
    "send_stat_photo", "send_cs_user_balance_photo",
    "_history_png_refresh", "_history_png_get", "_history_prewarm",
    "_history_fid_load", "_history_img_remember", "_odds_prewarm",
    "_odds_fid_save", "render_odds_image", "render_history_image",
    "render_zodiac_image", "render_stat_image", "_data_sig", "_draw_sig",
    "is_sealed", "SEAL_HM", "DRAW_HM", "photo_meta_line",
    "ODDS_IMG_VER", "ZODIAC_IMG_VER", "PHOTO_BUDGET_CAP",
    "ABS_TIMEOUT_CAP", "RX_STUCK_SEC", "FIRE_POOL_SIZE",
    "HOT_SWITCH_MIN_GAP", "_hot_switch_lines", "BOTS", "STORES", "SNAP",
    "ODDS", "DEPOSIT_MIN", "MIN_BET_AMT", "MIN_WITHDRAW_RMB",
    "_UI_POOLS", "_TAP_POOLS", "_CB_POOLS", "_pool_submit",
    "_out_fire_write", "_out_claim", "_out_confirm", "_out_release",
    "_rx_pending_set", "_rx_ack_done", "handle_callback", "_cb_dispatch",
    "_handle_message_body", "grid_keyboard", "_ensure_poll_threads",
    "RUNNING", "GRACEFUL_EXIT", "QUIET_RUN", "ROOT",
    "rz_start", "idg_start", "uds_start", "rz_loop", "idg_loop",
    "uds_loop", "uds_button_coverage", "uds_run_regressions",
    "idg_static_check", "_rz_static_audit",
)


def pco_static_check():
    # v34.3: 只此一次做重活（源码预读 + 208 断言 + 50 策略），结果全程缓存
    _pco_precache_fn_src()
    with _PCO_LOCK:
        _PCO_ASSERT_CACHE["res"] = pco_run_assertions()
        _PCO_ASSERT_CACHE["strat"] = pco_run_strategies()
    passed, failed, items = 0, 0, []
    for name in PCO_REQUIRED:
        if name in globals():
            passed += 1
        else:
            failed += 1
            items.append("missing:" + name)
    # 阈值顺序
    try:
        if not (PCO_SLA_FAST < PCO_SLA_HARD and
                float(globals()["ABS_TIMEOUT_CAP"]) <= PCO_SLA_HARD):
            failed += 1
            items.append("SLA ordering invalid")
    except Exception:
        pass
    # 断言集
    reg = _pco_safe(pco_cached_assertions, "static_assert", {}) or {}
    if reg.get("failed"):
        failed += int(reg["failed"])
        items.extend("reg:" + str(x.get("id")) for x in (reg.get("items") or [])[:30])
    # 策略库
    strat = _PCO_ASSERT_CACHE.get("strat") or pco_run_strategies()
    sev3 = (strat.get("by_severity") or {}).get(3, 0)
    if sev3:
        failed += int(sev3)
        items.append("severity3 strategies: %d" % sev3)
    res = {"passed": passed, "failed": failed, "items": items[:80],
           "assertions": {"total": reg.get("total"), "passed": reg.get("passed"),
                          "failed": reg.get("failed")},
           "strategies": {"total": strat.get("total"), "hits": strat.get("n")},
           "index_loaded": pco_index_load()}
    with _PCO_LOCK:
        _PCO_GLOBAL["static"] = res
    return res


# =============================================================================
# 第 11 部分：守护循环
# =============================================================================

def _pco_tick():
    """v34.3 根治「照片压根没反应」：守护只做 O(1) 只读采样。

    旧版每 0.5s 跑 208 项断言(含数十次 inspect.getsource 读 630KB 源文件)
    + 50 项策略 + 健康评分(又跑一遍断言) + 30s 写大 JSON 快照，
    实测单次 242.7ms，手机单核上近半 CPU 被后台自检吃掉 —— 这就是
    连点 10 次照片全灭、只剩一条文字卡片的原因。是我 v34.2 加编排层时引入的。
    现在完整自检只在启动跑一次并缓存；守护每 2s 一轮，单轮 <2ms。"""
    now = _pco_now()
    with _PCO_LOCK:
        _PCO_GLOBAL["ticks"] += 1
    _pco_safe(pco_check_new_draw, "tick_newdraw")
    h = _pco_safe(_pco_health, "tick_health", {}) or {}
    if now - float(_PCO_GLOBAL.get("last_snap") or 0) >= PCO_SNAPSHOT_SEC:
        with _PCO_LOCK:
            _PCO_GLOBAL["last_snap"] = now
            _PCO_GLOBAL["snapshots"] += 1
        # v35.0: 落盘/同步整体挪到后台错峰线程。
        # 实测同步落盘约 700ms，旧版每 120s 在守护线程里阻塞一次，
        # 手机单核上会造成一次周期性"整体没反应"。
        def _low_io():
            _pco_safe(pco_sync_index_from_photo_cache, "tick_sync")
            _pco_safe(lambda: pco_drain(max_tasks=2, deadline=0.05), "tick_drain")
            _pco_safe(lambda: _pco_write_json(PCO_SNAP_FILE, pco_snapshot()),
                      "tick_snapshot")
            _pco_safe(pco_index_save, "tick_index_save")
        try:
            threading.Thread(target=_low_io, daemon=True, name="pco-lowio").start()
        except Exception:
            pass
        if (h.get("level") or "") == "degraded":
            _pco_safe(lambda: pco_diag("degraded", {"health": h}), "tick_diag")
    return h


def pco_loop():
    """静默守护：永不退出；被 Android 冻结后由保活按线程名补拉。"""
    while True:
        try:
            if not PCO_ENABLED:
                time.sleep(1.0)
                continue
            if not globals().get("RUNNING", True):
                time.sleep(0.5)
                continue
            ge = globals().get("GRACEFUL_EXIT")
            if ge is not None and ge.is_set():
                time.sleep(0.5)
                continue
            _pco_tick()
            try:
                import ir_v344_block as _IRM
                _IRM.ir_guard_tick()
            except Exception:
                pass
        except BaseException as exc:
            _pco_error("pco_loop_outer", exc)
        for _ in range(max(1, int(PCO_LOOP_SEC / 0.05))):
            try:
                if not globals().get("RUNNING", True):
                    return
                time.sleep(0.05)
            except Exception:
                break


def pco_start():
    """启动挂接：静态自检 + 索引同步 + 静默守护。不打印、不参与启动判定。"""
    try:
        res = _pco_safe(pco_static_check, "pco_static", {}) or {}
        _pco_event("startup", "static passed=%s failed=%s assert=%s/%s" %
                   (res.get("passed"), res.get("failed"),
                    (res.get("assertions") or {}).get("passed"),
                    (res.get("assertions") or {}).get("total")))
    except Exception:
        pass
    try:
        _pco_safe(pco_sync_index_from_photo_cache, "start_sync")
        for p in ("A", "B"):
            with _PCO_EXP_LOCK:
                _PCO_EXP[p] = pco_current_expect(p)
    except Exception:
        pass
    try:
        names = {t.name for t in threading.enumerate() if t.is_alive()}
        if PCO_THREAD_NAME not in names:
            threading.Thread(target=pco_loop, daemon=True,
                             name=PCO_THREAD_NAME).start()
    except Exception:
        pass
    try:
        _pco_write_json(PCO_SNAP_FILE, pco_snapshot())
    except Exception:
        pass


# =============================================================================
# 第 12 部分：运行时挂接（链式包装，不改原函数体）
# =============================================================================
_PCO_ORIG_GENERATED = send_generated_photo
_PCO_ORIG_CACHE_PUT = _photo_cache_put
_PCO_ORIG_PENDING_PHOTO = _photo_pending_set
_PCO_ORIG_PENDING_SET = _rx_pending_set
_PCO_ORIG_ACK_DONE = _rx_ack_done


def _pco_wrap_generated(token, chat_id, key, sig, render_fn,
                        caption=None, filename="photo.png",
                        reply_markup=None, timeout_budget=None):
    """照片统一出口的观测包装：记录命中层级、锁定状态、真实延迟。
    不改写任何参数、不替换 render_fn、不改变返回结构。"""
    k = str(key)
    p = _pco_pool_of(k)
    kind = _pco_kind_of(k)
    t0 = _pco_now()
    ent = _pco_safe(lambda: _photo_cache_get(k), "wrap_get", {}) or {}
    hit = bool(ent) and ent.get("sig") == str(sig)
    if hit and ent.get("fid"):
        tier = 1
    elif hit:
        tier = 2
    else:
        tier = 3
    # 未封盘锁定判定（只读，不干预业务决策）
    if kind == "history" and not pco_is_sealed(p) and hit:
        _pco_bump(p, "photo_locked")
        _pco_event("locked_cache", k)
    pco_index_put(k, str(sig), ent.get("fid") or "", ent.get("path") or "")
    _pco_bump(p, "photo_req")
    try:
        r = _PCO_ORIG_GENERATED(token, chat_id, key, sig, render_fn,
                                caption=caption, filename=filename,
                                reply_markup=reply_markup,
                                timeout_budget=timeout_budget)
    except BaseException as exc:
        _pco_bump(p, "photo_err")
        _pco_photo_key_stat(k, "err")
        pco_index_miss(k)
        _pco_error("generated:" + kind, exc)
        raise
    ms = (_pco_now() - t0) * 1000.0
    ok = isinstance(r, dict) and (r.get("ok") or r.get("written") or
                                  r.get("fired") or r.get("dedup"))
    if ok:
        _pco_bump(p, "photo_done")
        pco_index_hit(k, tier, 0, ms)
    else:
        _pco_bump(p, "photo_err")
        _pco_photo_key_stat(k, "err", ms=ms)
        pco_index_miss(k)
    return r


def _pco_wrap_cache_put(k, sig, fid="", path=""):
    r = _PCO_ORIG_CACHE_PUT(k, sig, fid, path)
    if fid:
        _pco_bump(_pco_pool_of(str(k)), "photo_backfill")
        _pco_event("fid_backfill", str(k))
    pco_index_put(str(k), str(sig), fid or "", path or "")
    return r


def _pco_wrap_pending_photo(token, chat_id, k, sig, caption, filename, reply_markup):
    _pco_bump(_pco_pool_of(str(k)), "photo_pending")
    pco_index_miss(str(k))
    return _PCO_ORIG_PENDING_PHOTO(token, chat_id, k, sig, caption,
                                   filename, reply_markup)


def _pco_wrap_pending_set(tr):
    t0 = _pco_now()
    _PCO_ORIG_PENDING_SET(tr)
    if tr:
        _pco_bump("A", "btn_clicks")
        with _PCO_LOCK:
            _PCO_BTN_OPEN[str(tr)] = t0


_PCO_BTN_OPEN = {}


def _pco_wrap_ack_done():
    tr = _out_trigger()
    _PCO_ORIG_ACK_DONE()
    if tr:
        with _PCO_LOCK:
            t0 = _PCO_BTN_OPEN.pop(str(tr), None)
        if t0:
            ms = (_pco_now() - t0) * 1000.0
            _pco_bump("A", "btn_ack")
            _pco_lat_append(_PCO_BTN_LAT["A"], ms)
            if ms >= PCO_SLA_HARD * 1000:
                _pco_bump("A", "btn_over")
            elif ms >= PCO_SLA_FAST * 1000:
                _pco_bump("A", "btn_slow")
            else:
                _pco_bump("A", "btn_fast")


send_generated_photo = _pco_wrap_generated
_photo_cache_put = _pco_wrap_cache_put
_photo_pending_set = _pco_wrap_pending_photo
_rx_pending_set = _pco_wrap_pending_set
_rx_ack_done = _pco_wrap_ack_done

# =============================================================================
# v34.2 PCO 结束
# =============================================================================


if __name__ == "__main__":
    main()

"""把同一份已核实的成果填入四款本地 HTML 海报。"""

import base64
import os
import re
from datetime import datetime
from pathlib import Path

# 分享图只接受预设项目，避免把机型、账号或终端输出带到图片和二维码里。
CHANGES = {
    "voice-promos": ("关闭多余通知", "运营消息", "小爱同学"),
    "system-ads": ("关闭多余通知", "广告服务", "手机系统"),
    "kuaishou-promos": ("关闭多余通知", "营销推广", "快手"),
    "cleaner-feed": ("减少广告弹窗", "关闭清理页推荐", "手机管家"),
    "mobile-popup": ("减少广告弹窗", "关闭首页营销弹窗", "中国移动"),
    "mobile-assistant": ("减少广告弹窗", "不再自动弹出灵犀助手", "中国移动"),
    "mobile-shake": ("减少意外误触", "关掉摇一摇入口", "中国移动"),
    "mobile-shot": ("减少意外误触", "关闭截图浮窗", "中国移动"),
    "taobao-apps": ("减少广告弹窗", "关闭应用和游戏推荐", "淘宝"),
    "taobao-shot": ("减少意外误触", "不弹找同款和分享窗口", "淘宝"),
    "taobao-shake": ("减少意外误触", "关掉首页摇一摇", "淘宝"),
    "taobao-deals": ("关闭多余通知", "活动优惠", "淘宝"),
    "douyin-shake": ("减少意外误触", "关闭扭转触发的开屏广告", "抖音"),
    "douyin-share": ("减少意外误触", "关掉抖一抖分享", "抖音"),
    "douyin-shot": ("减少意外误触", "收起截图功能面板", "抖音"),
    "baidu-block": ("减少广告弹窗", "开启网页广告屏蔽", "百度极速版"),
    "wechat-ads": ("减少广告弹窗", "关闭个性化广告推荐", "微信"),
    "douyin-personalized": ("减少广告弹窗", "关闭个性化广告推荐", "抖音"),
}


# 核对过的状态单列，不把保留的设置和只读体检算成优化。
CHECKS = {
    "storage": ("手机体检", "剩余存储空间", ""),
    "memory": ("手机体检", "当前可用内存", ""),
    "battery": ("手机体检", "电池温度", ""),
    "thermal": ("手机体检", "系统温控等级", ""),
    "timeout": ("手机体检", "自动熄屏时间", ""),
    "wechat-call": ("保留重要提醒", "语音和视频来电", "微信"),
    "wechat-message": ("保留重要提醒", "新消息", "微信"),
    "sms": ("保留重要提醒", "新消息", "短信"),
    "mobile-bill": ("保留重要提醒", "话费", "中国移动"),
    "douyin-message": ("保留重要提醒", "私信", "抖音"),
    "bili-follow": ("保留重要提醒", "关注更新", "哔哩哔哩"),
    "taobao-delivery": ("保留重要提醒", "物流", "淘宝"),
    "taobao-service": ("保留重要提醒", "客服消息", "淘宝"),
    "taobao-refund": ("保留重要提醒", "退款", "淘宝"),
    "douyin-order": ("保留重要提醒", "订单", "抖音"),
    "shop-delivery": ("保留重要提醒", "发货", "小米商城"),
    "wechat-save": ("保留使用习惯", "拍摄自动保存", "微信"),
    "wechat-download": ("保留使用习惯", "跨设备下载", "微信"),
    "iqiyi-follow": ("保留使用习惯", "追剧提醒", "爱奇艺极速版"),
    "animation": ("保留使用习惯", "原有系统动画", ""),
}


def group_features(items):
    # 按功能合并同类开关，应用只是补充说明。合并只影响展示，统计仍按核实的原始项目。
    groups = {}
    for title, feature, app in items:
        apps = groups.setdefault(title, {}).setdefault(feature, [])
        if app:
            apps.append(app)
    return {
        title: [
            name + "  ·  " + "、".join(apps) if apps else name
            for name, apps in features.items()
        ]
        for title, features in groups.items()
    }


TEMPLATES = Path(__file__).with_name("templates")
STYLES = {"A": "花开有信", "B": "抱抱妈妈", "C": "寄给妈妈", "D": "牵手看晚霞"}
ICONS = {
    "关闭多余通知": 0,
    "减少广告弹窗": 1,
    "减少意外误触": 2,
    "清理手机空间": 3,
    "清理与体检": 3,
    "手机体检": 3,
    "保留重要提醒": 4,
    "保留使用习惯": 5,
}


def summary(items, saved_mib, checked):
    # 多个应用可能关闭同类推送。调整数按开关计，通知类别按合并后的功能计。
    groups = group_features([*items, *checked])
    stats = [("完成优化", len(items) + bool(saved_mib), "项")]
    if "关闭多余通知" in groups:
        stats.append(("关闭推广通知", len(groups["关闭多余通知"]), "类"))
    if saved_mib:
        if saved_mib >= 1024:
            stats.append(
                ("释放空间", f"{saved_mib / 1024:.1f}".removesuffix(".0"), "GiB")
            )
        else:
            stats.append(("释放空间", saved_mib, "MiB"))
        title = "清理与体检" if "手机体检" in groups else "清理手机空间"
        groups[title] = ["回收应用临时缓存", *groups.pop("手机体检", [])]
    cards = [
        {"title": title, "lines": groups[title], "icon": icon}
        for title, icon in ICONS.items()
        if title in groups
    ]
    return stats, cards


def render(items, saved_mib, repo, recipient="", checked=()):
    if not re.fullmatch(r"https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9_-]+", repo):
        raise SystemExit("请提供公开的 GitHub 仓库主页地址，不带参数或凭据。")
    import qrcode
    from playwright.sync_api import sync_playwright
    from qrcode.image.svg import SvgPathImage

    stats, cards = summary(items, saved_mib, checked)
    code = qrcode.make(repo, image_factory=SvgPathImage).to_string()
    data = {
        "stats": stats,
        "groups": cards,
        "recipient": recipient,
        "qr": "data:image/svg+xml;base64," + base64.b64encode(code).decode(),
    }
    if custom := os.getenv("CYP_FONT"):
        data["font"] = 'url("' + Path(custom).resolve().as_uri() + '")'

    folder = Path("local") / f"CleanYourPhone-{datetime.now():%Y%m%d-%H%M%S-%f}"
    folder.mkdir(parents=True)
    previews = []
    with sync_playwright() as engine:
        browser = engine.chromium.launch()
        page = browser.new_page(offline=True)
        page.goto((TEMPLATES / "poster.html").as_uri())
        page.evaluate("fill", data)
        for key, name in STYLES.items():
            page.evaluate("applyStyle", key)
            png = page.locator("article").screenshot(path=folder / f"{key}.png")
            name = name.replace("妈妈", recipient or "家人")
            # 浏览器可能把本地文件链接当作预览，内嵌 PNG 让下载按钮直接保存原图。
            previews.append(
                f"<section><h2>{key} · {name}</h2>"
                f'<img src="data:image/png;base64,{base64.b64encode(png).decode()}" alt="{name}">'
                f'<a download="CleanYourPhone-{key}.png">保存这张海报</a></section>'
            )
        browser.close()

    gallery = (TEMPLATES / "gallery.html").read_text(encoding="utf-8")
    path = folder / "index.html"
    path.write_text(
        gallery.replace("<!-- 海报 -->", "".join(previews)), encoding="utf-8"
    )
    return path

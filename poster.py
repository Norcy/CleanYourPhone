"""把已核实的优化结果排成适合微信转发的大字长图。"""

import os
import re
from pathlib import Path

# 分享图只接受预设项目，避免把机型、账号或终端输出带到图片和二维码里。
CHANGES = {
    "voice-promos": ("小爱同学", "关闭运营消息提醒"),
    "system-ads": ("手机系统", "关闭系统广告服务的通知"),
    "cleaner-feed": ("手机系统", "关闭垃圾清理页面的内容推荐"),
    "mobile-popup": ("中国移动", "关闭首页营销弹窗"),
    "mobile-assistant": ("中国移动", "关闭自动弹出的灵犀助手面板"),
    "mobile-shake": ("中国移动", "关闭摇一摇入口"),
    "mobile-shot": ("中国移动", "关闭截图后的浮窗"),
    "taobao-apps": ("淘宝", "关闭应用和游戏推荐"),
    "taobao-shot": ("淘宝", "关闭截图后的找同款和分享窗口"),
    "taobao-shake": ("淘宝", "关闭首页摇一摇"),
    "taobao-deals": ("淘宝", "关闭活动优惠消息"),
    "douyin-shake": ("抖音", "关闭扭转手机触发的开屏广告"),
    "douyin-share": ("抖音", "关闭抖一抖分享"),
    "douyin-shot": ("抖音", "关闭截图后的功能面板"),
    "baidu-block": ("百度极速版", "开启网页广告屏蔽"),
    "wechat-ads": ("微信", "关闭个性化广告推荐"),
}


def font_path():
    custom = os.getenv("CYP_FONT")
    if custom:
        return custom
    for folder, pattern in [
        (
            "/System/Library/AssetsV2",
            "com_apple_MobileAsset_Font*/*/AssetData/PingFang.ttc",
        ),
        ("/System/Library/Fonts", "STHeiti Medium.ttc"),
        ("/usr/share/fonts", "**/NotoSansCJK-Regular.ttc"),
        ("C:/Windows/Fonts", "msyh.ttc"),
    ]:
        path = next(Path(folder).glob(pattern), None)
        if path:
            return str(path)
    raise SystemExit("请用环境变量 CYP_FONT 指定支持简体中文的字体文件。")


def render(items, saved_mib, repo):
    if not re.fullmatch(r"https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9_-]+", repo):
        raise SystemExit("请提供公开的 GitHub 仓库主页地址，不带参数或凭据。")
    import qrcode
    from PIL import Image, ImageDraw, ImageFont

    groups = {}
    if saved_mib:
        amount = (
            f"{saved_mib / 1024:.1f} GiB" if saved_mib >= 1024 else f"{saved_mib} MiB"
        )
        groups["手机系统"] = [f"清理缓存后，可用空间增加 {amount}"]
    for title, line in items:
        groups.setdefault(title, []).append(line)
    count = sum(map(len, groups.values()))
    height = 430 + len(groups) * 163 + count * 83 + 510
    page = Image.new("RGB", (1080, height), "#F0F5F4")
    draw = ImageDraw.Draw(page)
    font = font_path()
    ink, green, white = "#103C39", "#007763", "#FFFFFF"

    def text(x, y, value, size, color=ink, bold=False):
        face = ImageFont.truetype(font, size)
        draw.text(
            (x, y), value, font=face, fill=color, anchor="lm", stroke_width=int(bold)
        )

    draw.rectangle((0, 0, 1080, 393), fill=ink)
    text(63, 77, "CleanYourPhone   /   安卓手机整理", 40, "#A7E7D7", True)
    text(60, 200, "手机整理好啦", 96, white, True)
    text(65, 319, f"这次完成了 {count} 项调整", 52, "#FFE29B", True)
    draw.ellipse((808, 88, 998, 278), fill="#B8F2D6")
    draw.line([(855, 181), (890, 218), (955, 147)], fill=ink, width=17, joint="curve")

    y = 430
    for title, lines in groups.items():
        bottom = y + 135 + 83 * len(lines)
        draw.rounded_rectangle((40, y, 1040, bottom), radius=32, fill=white)
        text(87, y + 67, title, 53, green, True)
        text(871, y + 67, f"{len(lines)} 项", 38, green)
        for i, line in enumerate(lines):
            mid = y + 160 + i * 83
            draw.ellipse((91, mid - 8, 107, mid + 8), fill="#20A588")
            text(137, mid, line, 44)
        y = bottom + 28

    draw.rounded_rectangle((40, y, 1040, y + 456), radius=32, fill=ink)
    text(86, y + 93, "也想帮家人整理手机？", 48, white, True)
    text(86, y + 190, "长按识别右侧二维码", 44, "#FFE29B", True)
    text(86, y + 262, "查看开源项目和用法", 42, white)
    text(86, y + 365, "CleanYourPhone", 45, "#A7E7D7", True)
    # 保留二维码四周的空白区，整倍数放大，避免聊天软件缩图后边缘模糊。
    qr = qrcode.QRCode(
        box_size=1, border=4, error_correction=qrcode.constants.ERROR_CORRECT_M
    )
    qr.add_data(repo)
    code = qr.make_image().convert("RGB")
    side = 400 // code.width * code.width
    page.paste(
        code.resize((side, side), Image.Resampling.NEAREST),
        (813 - side // 2, y + 228 - side // 2),
    )
    return page

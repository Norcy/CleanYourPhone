"""把已核实的优化结果排成适合微信转发的方形海报。"""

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


def render(items, saved_mib, repo, recipient=""):
    if not re.fullmatch(r"https://github\.com/[A-Za-z0-9-]+/[A-Za-z0-9_-]+", repo):
        raise SystemExit("请提供公开的 GitHub 仓库主页地址，不带参数或凭据。")
    import qrcode
    from PIL import Image, ImageDraw, ImageFont

    groups = {}
    if saved_mib:
        amount = (
            f"{saved_mib / 1024:.1f} GiB" if saved_mib >= 1024 else f"{saved_mib} MiB"
        )
        groups["手机系统"] = [f"清缓存后可用空间增加 {amount}"]
    for title, line in items:
        groups.setdefault(title, []).append(line)
    count = sum(map(len, groups.values()))
    green, ink, mint = "#007763", "#103C39", "#B9EBD8"
    page = Image.new("RGB", (1800, 1800), "#EDF4F0")
    draw = ImageDraw.Draw(page)
    font = font_path()

    def text(x, y, value, size, color=ink, bold=False, width=1650, anchor="lm"):
        face = ImageFont.truetype(font, size)
        length = face.getlength(value)
        if length > width:
            face = ImageFont.truetype(font, int(size * width / length))
        draw.text(
            (x, y), value, font=face, fill=color, anchor=anchor, stroke_width=int(bold)
        )

    draw.rectangle((0, 0, 1800, 398), fill=ink)
    text(83, 77, "CleanYourPhone   /   安卓手机整理报告", 43, mint, True)
    heading = f"{recipient}，手机优化好啦！" if recipient else "手机优化好啦！"
    text(73, 204, heading, 143, "#FFFCF3", True, 1340)
    summary = f"完成 {count} 项调整"
    if saved_mib:
        summary += f"    ·    可用空间增加 {amount}"
    text(83, 329, summary, 56, "#FFE2A5", True)
    draw.ellipse((1460, 76, 1708, 324), fill=mint)
    draw.line([(1520, 200), (1565, 245), (1651, 157)], ink, 21, joint="curve")

    # 每组预留两行给标题和留白。长组先放进较短的一列，同一应用不拆开。
    columns = [[] for _ in range(1 if len(groups) < 3 else 2)]
    weights = [0] * len(columns)
    for title, lines in sorted(groups.items(), key=lambda pair: -len(pair[1])):
        index = weights.index(min(weights))
        columns[index].append((title, lines))
        weights[index] += len(lines) + 2

    width = 828 if len(columns) == 2 else 1680
    step = min(115, 1050 // max(weights))
    for col, entries in enumerate(columns):
        x = 60 + 852 * col
        y = 430
        for title, lines in entries:
            height = (len(lines) + 2) * 1050 // weights[col] - 22
            draw.rounded_rectangle((x, y, x + width, y + height), 36, "#FFFFFF")
            if len(groups) == 1 and count <= 3:
                draw.ellipse((784, 518, 1016, 750), mint)
                draw.line([(836, 632), (882, 678), (964, 590)], ink, 22, joint="curve")
                text(900, 870, title, 85, green, True, anchor="mm")
                for row, line in enumerate(lines):
                    text(900, 1040 + row * 135, line, 97, width=1540, anchor="mm")
                continue
            mid = y + (height - len(lines) * step) // 2
            text(x + 36, mid, title, min(step, 70), green, True)
            draw.rounded_rectangle(
                (x + width - 149, mid - 29, x + width - 32, mid + 29), 29, "#E5F5EE"
            )
            text(x + width - 90, mid, f"{len(lines)} 项", 34, green, anchor="mm")
            for line in lines:
                mid += step
                draw.line(
                    [(x + 38, mid), (x + 47, mid + 10), (x + 65, mid - 11)],
                    "#008168",
                    6,
                )
                text(x + 85, mid, line, min(int(step * 0.79), 70), width=width - 110)
            y += height + 22

    draw.rectangle((0, 1490, 1800, 1800), fill=ink)
    text(78, 1585, "也想帮家人整理手机？", 75, "#FFFCF3", True)
    draw.rounded_rectangle((82, 1657, 352, 1751), 47, "#FFE2A5")
    text(217, 1704, "免费开源", 52, ink, True, anchor="mm")
    text(393, 1704, "长按识别二维码，查看使用方法", 50, mint)

    # 保留二维码四周的空白区，整倍数放大，避免聊天软件缩图后边缘模糊。
    qr = qrcode.QRCode(
        box_size=1, border=4, error_correction=qrcode.constants.ERROR_CORRECT_M
    )
    qr.add_data(repo)
    code = qr.make_image().convert("RGB")
    side = 284 // code.width * code.width
    page.paste(
        code.resize((side, side), Image.Resampling.NEAREST),
        (1588 - side // 2, 1645 - side // 2),
    )
    return page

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
    blue, ink, yellow = "#2849CC", "#122452", "#FFE073"
    page = Image.new("RGB", (1800, 1800), blue)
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

    text(83, 80, "CleanYourPhone   /   安卓手机整理报告", 43, "#DCE6FF", True)
    heading = f"{recipient}，手机优化好啦！" if recipient else "手机优化好啦！"
    text(73, 218, heading, 144, "white", True, 1180)
    text(83, 355, f"这次完成 {count} 项调整", 65, yellow, True)
    if saved_mib:
        text(715, 355, f"可用空间增加 {amount}", 51, "white", True, 625)

    # 手机插画单独旋转，避免标题和二维码一起被重采样。
    phone = Image.new("RGBA", (320, 390))
    pen = ImageDraw.Draw(phone)
    pen.rounded_rectangle((40, 20, 280, 370), 54, ink)
    pen.rounded_rectangle((40, 10, 280, 352), 54, "white", ink, 9)
    pen.rounded_rectangle((58, 29, 262, 333), 41, yellow)
    pen.rounded_rectangle((124, 39, 196, 54), 8, ink)
    for x in (119, 201):
        pen.ellipse((x - 10, 137, x + 10, 177), ink)
        pen.ellipse((x - 26, 188, x + 6, 205), "#FF9174")
    pen.arc((127, 163, 193, 225), 8, 172, ink, 9)
    pen.rounded_rectangle((114, 310, 206, 317), 4, ink)
    phone = phone.rotate(-12, Image.Resampling.BICUBIC, expand=True)
    page.paste(phone, (1320, -12), phone)
    for x, y, r in [(1330, 125, 53), (1711, 315, 36), (1290, 215, 23)]:
        d = r // 4
        draw.polygon(
            [
                (x, y - r),
                (x + d, y - d),
                (x + r, y),
                (x + d, y + d),
                (x, y + r),
                (x - d, y + d),
                (x - r, y),
                (x - d, y - d),
            ],
            yellow,
        )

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
        for i, (title, lines) in enumerate(entries):
            height = (len(lines) + 2) * 1050 // weights[col] - 22
            draw.rounded_rectangle((x, y, x + width, y + height), 36, "#FFFFFF")
            if len(groups) == 1 and count <= 3:
                draw.ellipse((784, 518, 1016, 750), "#93E7CB")
                draw.line([(836, 632), (882, 678), (964, 590)], ink, 22, joint="curve")
                text(900, 870, title, 85, blue, True, anchor="mm")
                for row, line in enumerate(lines):
                    text(900, 1040 + row * 135, line, 97, width=1540, anchor="mm")
                continue
            mid = y + (height - len(lines) * step) // 2
            accent = ("#FFE073", "#93E7CB", "#FFBDAA")[(i + col) % 3]
            draw.rounded_rectangle((x + 35, mid - 26, x + 49, mid + 26), 7, accent)
            text(x + 70, mid, title, min(step + 5, 76), blue, True)
            text(x + width - 120, mid, f"{len(lines)} 项", 37, blue)
            for line in lines:
                mid += step
                draw.line(
                    [(x + 38, mid), (x + 47, mid + 10), (x + 65, mid - 11)],
                    "#008168",
                    6,
                )
                text(x + 85, mid, line, min(int(step * 0.79), 70), width=width - 110)
            y += height + 22

    text(78, 1560, "也帮爸妈整理一下手机吧", 75, "white", True)
    text(82, 1690, "长按识别二维码，查看开源项目和用法", 51, yellow, True)
    # 保留二维码四周的空白区，整倍数放大，避免聊天软件缩图后边缘模糊。
    qr = qrcode.QRCode(
        box_size=1, border=4, error_correction=qrcode.constants.ERROR_CORRECT_M
    )
    qr.add_data(repo)
    code = qr.make_image().convert("RGB")
    side = 284 // code.width * code.width
    page.paste(
        code.resize((side, side), Image.Resampling.NEAREST),
        (1588 - side // 2, 1620 - side // 2),
    )
    return page

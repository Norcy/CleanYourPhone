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


# 核对过的状态单列，不把保留的设置和只读体检算成优化。
CHECKS = {
    "storage": ("手机体检", "剩余存储空间"),
    "memory": ("手机体检", "当前可用内存"),
    "battery": ("手机体检", "电池温度"),
    "thermal": ("手机体检", "系统温控等级"),
    "timeout": ("手机体检", "自动熄屏时间"),
    "wechat-call": ("保留重要提醒", "微信语音和视频来电"),
    "wechat-message": ("保留重要提醒", "微信新消息提醒"),
    "mobile-bill": ("保留重要提醒", "中国移动话费提醒"),
    "douyin-message": ("保留重要提醒", "抖音私信提醒"),
    "bili-follow": ("保留重要提醒", "哔哩哔哩关注更新"),
    "taobao-delivery": ("保留购物消息", "淘宝物流提醒"),
    "taobao-service": ("保留购物消息", "淘宝客服消息"),
    "taobao-refund": ("保留购物消息", "淘宝退款提醒"),
    "douyin-order": ("保留购物消息", "抖音订单通知"),
    "shop-delivery": ("保留购物消息", "小米商城发货通知"),
    "wechat-save": ("保留使用习惯", "微信拍摄自动保存"),
    "wechat-download": ("保留使用习惯", "微信跨设备下载"),
    "iqiyi-follow": ("保留使用习惯", "爱奇艺极速版追剧提醒"),
    "animation": ("保留使用习惯", "原有系统动画"),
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


def render(items, saved_mib, repo, recipient="", checked=()):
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
    for title, line in checked:
        groups.setdefault(title, []).append(line)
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
    if checked:
        summary += f"   ·   核对 {len(checked)} 项"
    if saved_mib:
        summary += f"    ·    可用空间增加 {amount}"
    text(83, 329, summary, 56, "#FFE2A5", True, 1360)
    draw.ellipse((1460, 76, 1708, 324), fill=mint)
    draw.line([(1520, 200), (1565, 245), (1651, 157)], ink, 21, joint="curve")

    # 每组预留两行给标题和留白。长组先放进较短的一列，同一应用不拆开。
    column_count = 1
    if len(groups) >= 3:
        column_count = 2
    if len(groups) >= 6 and count + len(checked) > 25:
        column_count = 3
    columns = [[] for _ in range(column_count)]
    weights = [0] * len(columns)
    for title, lines in sorted(groups.items(), key=lambda pair: -len(pair[1])):
        index = weights.index(min(weights))
        columns[index].append((title, lines))
        weights[index] += len(lines) + 2

    width = 1704 // column_count - 24
    step = min(115, 1050 // max(weights))
    badge = min(29, step // 2)
    for col, entries in enumerate(columns):
        x = 60 + (width + 24) * col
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
            text(x + 36, mid, title, min(step, 70), green, True, width - 205)
            draw.rounded_rectangle(
                (x + width - 149, mid - badge, x + width - 32, mid + badge),
                badge,
                "#E5F5EE",
            )
            text(
                x + width - 90,
                mid,
                f"{len(lines)} 项",
                min(34, step - 5),
                green,
                anchor="mm",
            )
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

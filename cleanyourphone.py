"""CleanYourPhone · Android 本地体检与减扰工具。"""

import argparse
import importlib.util
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from shlex import quote

import poster

# 推送服务可能把同一个包的营销、交易和私信放在不同渠道。只匹配已经核对过的完整 ID。
CM = "com.greenpoint.android.mc10086.activity"
DOUYIN = "com.ss.android.ugc.aweme"
SHOP = "com.xiaomi.shop"
CHANNELS = {
    "mobile-ads": (CM, "中国移动 · 营销推广", "msa_notification_ad_" + CM),
    "mobile-events": (CM, "中国移动 · 平台活动", "129517"),
    "mobile-feed": (CM, "中国移动 · 内容资讯", "129516"),
    "shop-ads": (SHOP, "小米商城 · 营销推广", "msa_notification_ad_" + SHOP),
    "shop-deals": (SHOP, "小米商城 · 平台福利", "100093"),
    "douyin-ads": (DOUYIN, "抖音 · 营销推广", "msa_notification_ad_" + DOUYIN),
    "douyin-feed": (DOUYIN, "抖音 · 内容资讯", "103642"),
    "bili-ads": (
        "tv.danmaku.bili",
        "哔哩哔哩 · 营销推广",
        "msa_notification_ad_tv.danmaku.bili",
    ),
}
GUIDES = {
    "com.tencent.mm": "微信 · 存储空间中保留聊天记录、原图和原视频",
    "com.qiyi.video.lite": "爱奇艺极速版 · 下载和缓存分开看，保留追剧提醒",
    "com.baidu.searchbox.lite": "百度极速版 · 扩展设置中检查网页广告屏蔽",
    CM: "中国移动 · 消息通知设置中检查弹窗广告、自动弹出灵犀面板",
    DOUYIN: "抖音 · 通用设置中检查扭转开屏广告和抖一抖分享",
    "com.taobao.taobao": "淘宝 · 通用设置中检查推荐应用、摇一摇和截图弹窗",
    "com.miui.cleanmaster": "小米垃圾清理 · 设置中检查推荐内容",
}


# 在手机端只提取主用户的渠道 ID 和重要性，不把通知正文或联系人传给电脑。
CHANNEL_QUERY = r"""
if ! command -v awk >/dev/null; then
    echo unavailable
    exit 0
fi
dumpsys notification | awk '
/^[ ]*AppSettings: / {pkg=$2; owner=($3 ~ /^\([0-9]+\)$/ && substr($3,2)+0 < 100000); if(owner) seen=1}
owner && /^[ ]*NotificationChannel\{mId=/ && !/mDeleted=true/ {
    split($0, a, "\047")
    if (index(a[2], "mipush|" pkg "|")==1 && a[2] ~ /^mipush[|][a-zA-Z0-9_.]+[|][a-zA-Z0-9_.]+$/ && match($0, /mImportance=[0-9]+,/))
        print a[2], substr($0,RSTART+12,RLENGTH-13)
}
END {if (!seen) print "unavailable"}'
"""


def adb(*args):
    try:
        result = subprocess.run(
            ["adb", *args],
            check=False,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    except subprocess.TimeoutExpired:
        raise SystemExit(
            "ADB 超时，操作结果未知。请重新体检，勿直接重复执行。"
        ) from None
    if result.returncode:
        raise SystemExit("ADB 执行失败，请检查连接状态、调试授权和系统权限。")
    return result.stdout.strip()


def devices():
    result = {}
    for line in adb("devices", "-l").splitlines()[1:]:
        fields = line.split()
        if len(fields) < 2:
            continue
        attrs = dict(field.split(":", 1) for field in fields[2:] if ":" in field)
        key = attrs.get("transport_id")
        if key and key.isdecimal():
            result[key] = (fields[0], fields[1], attrs.get("model", "未知型号"))
    return result


@dataclass
class Phone:
    key: str
    serial: str
    model: str

    def shell(self, command):
        current = devices().get(self.key)
        if current != (self.serial, "device", self.model):
            raise SystemExit("设备已断开或连接已变更。请重新运行 devices 核对目标。")
        return adb("-t", self.key, "shell", command)

    def storage(self):
        return parse_storage(self.shell("df -k /data"))

    def channels(self):
        return parse_channels(self.shell(CHANNEL_QUERY))

    def scan(self):
        info = self.shell(
            "getprop ro.build.version.release; grep '^MemAvailable:' /proc/meminfo; "
            "dumpsys battery | grep '^  temperature:'; dumpsys thermalservice | grep 'Thermal Status:'; "
            "settings get system screen_off_timeout"
        )
        packages = self.shell("pm list packages --user 0")
        if "package:android" not in packages.splitlines():
            raise SystemExit("无法读取主用户应用列表。")
        installed = {line.removeprefix("package:") for line in packages.splitlines()}
        report(self.model, info, self.storage(), self.channels(), installed)

    def open_channel(self, key):
        package, label, suffix = CHANNELS[key]
        channels = self.channels()
        if channels is None:
            raise SystemExit("系统未提供可识别的通知渠道，无法打开指定类别。")
        before = channels.get(key)
        if before is None:
            raise SystemExit("未找到该渠道，已停止。请在手机上核对应用版本。")
        channel = quote(f"mipush|{package}|{suffix}")
        output = self.shell(
            "am start -W --user 0 -a android.settings.CHANNEL_NOTIFICATION_SETTINGS "
            f"--es android.provider.extra.APP_PACKAGE {package} "
            f"--es android.provider.extra.CHANNEL_ID {channel}"
        )
        if "Status: ok" not in output or "Error:" in output:
            raise SystemExit("系统未确认打开设置页。请手动进入该应用的通知设置。")
        print(f"{label} · 原渠道状态 {before}")
        print("请核对手机上的应用和类别。若只显示总开关或名称不符，请返回。")
        print("按需调整后重新 scan 核对，恢复时在同一页面调回原状态。")

    def cache(self):
        total, free = self.storage()
        # trim-caches 接收目标可用空间，不能把希望释放的字节数当作参数。
        target = (total * 15 + 99) // 100
        print(f"当前可用 {free / 2**20:.2f} GiB，建议目标 {target / 2**20:.2f} GiB。")
        if free >= target:
            print("已达到 15% 可用空间，本次不清理。")
            return
        print("系统可能回收所有用户的应用缓存。无法撤销，部分内容可能需要重新下载。")
        if not sys.stdin.isatty():
            print("非交互环境仅预览，不会执行回收。")
            return
        print(
            f"确认在 {self.model} 上回收缓存，请输入 CLEAN，其他输入取消：",
            end="",
            flush=True,
        )
        if sys.stdin.readline().rstrip("\r\n") != "CLEAN":
            print("已取消。")
            return
        if self.shell("am get-current-user") != "0":
            raise SystemExit("手机用户已切换，已取消回收。")
        if self.shell(f"pm trim-caches {target * 1024} internal"):
            raise SystemExit("系统返回了额外信息，无法确认回收结果，请重新体检。")
        _, after = self.storage()
        print(
            f"清理后可用 {after / 2**20:.2f} GiB，实测变化 {(after - free) / 1024:+.1f} MiB。"
        )
        if after < target:
            print("未达到目标。请检查大文件和离线下载，不会自动删除。")


def parse_storage(output):
    for line in output.splitlines():
        fields = line.split()
        if len(fields) >= 6 and fields[1].isdigit() and fields[3].isdigit():
            total, free = int(fields[1]), int(fields[3])
            if 0 <= free <= total and total:
                return total, free
    raise SystemExit("无法识别 /data 空间，已停止。")


def parse_channels(output):
    if output.strip() == "unavailable":
        return None
    ids = {f"mipush|{pkg}|{suffix}": key for key, (pkg, _, suffix) in CHANNELS.items()}
    states = {}
    for line in output.splitlines():
        channel, _, level = line.rpartition(" ")
        if channel in ids and level in {"0", "1", "2", "3", "4", "5"}:
            states[ids[channel]] = "已关闭" if level == "0" else "未关闭"
    return states


def report(model, info, storage, channels, installed):
    total, free = storage
    print(f"CleanYourPhone · {model} · Android {info.splitlines()[0]}")
    print(
        f"存储可用 {free / 2**20:.2f} / {total / 2**20:.2f} GiB（{free / total:.1%}）"
    )
    if free * 100 < total * 15:
        print("空间低于 15%，可运行 cache 查看回收目标。")
    memory = re.search(r"MemAvailable:\s+(\d+)", info)
    if memory:
        print(f"当前可用内存 {int(memory[1]) / 2**20:.1f} GiB")
    battery = re.search(r"temperature:\s*(-?\d+)", info)
    if battery:
        print(f"电池温度 {int(battery[1]) / 10:.1f} °C")
    thermal = re.search(r"Thermal Status:\s*(\d+)", info)
    if thermal:
        print(f"系统温控等级 {thermal[1]}")
        if int(thermal[1]) >= 3:
            print("温控等级较高，建议冷却后复测。一次读数无法确定卡顿原因。")
    timeout = info.splitlines()[-1]
    if timeout.isdecimal():
        print(
            "自动熄屏",
            "永不" if timeout == "2147483647" else f"{int(timeout) / 1000:g} 秒",
        )
    print("\n推广类通知 · 仅显示已识别渠道，不代表应用总开关状态")
    if channels is None:
        print("通知渠道信息不可用，请在手机的通知设置中核对。")
    elif not channels:
        print("没有匹配的渠道。其他渠道不做判断。")
    for key, state in (channels or {}).items():
        print(f"  {state}  {CHANNELS[key][1]}  [open {key}]")
    print("\n应用内检查建议 · 未读取应用内开关")
    for pkg, guide in GUIDES.items():
        if pkg in installed:
            print("  " + guide)


def finish(args, parser):
    if not 0 <= args.saved_mib <= 99_999_999 or not (args.verified or args.saved_mib):
        parser.error("请只填写复查确认的改动或实测增加的可用空间。")
    if not all(importlib.util.find_spec(name) for name in ("PIL", "qrcode")):
        parser.error(
            "生成海报需要先运行 python3 -m pip install -r requirements-poster.txt"
        )
    items = []
    for key in dict.fromkeys(args.verified):
        if key in CHANNELS:
            title, name = CHANNELS[key][1].split(" · ")
            items.append((title, f"关闭{name}通知"))
        else:
            items.append(poster.CHANGES[key])
    checked = [poster.CHECKS[key] for key in dict.fromkeys(args.checked)]
    image = poster.render(items, args.saved_mib, args.repo, args.recipient, checked)
    folder = Path("local")
    folder.mkdir(exist_ok=True)
    path = folder / f"CleanYourPhone-{datetime.now():%Y%m%d-%H%M%S-%f}.png"
    with path.open("xb") as file:
        image.save(file, "PNG")
    print(f"海报已生成，未发送：{path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-t", metavar="ID", help="devices 列出的连接编号")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("devices", help="列出设备，不显示序列号")
    commands.add_parser("demo", help="离线查看虚构示例")
    commands.add_parser("scan", help="只读体检")
    commands.add_parser("open", help="打开一个通知类别的设置页").add_argument(
        "key", choices=CHANNELS
    )
    commands.add_parser("cache", help="预览回收目标，现场确认后执行")
    end = commands.add_parser("finish", help="用复查确认的改动生成分享海报")
    end.add_argument(
        "--verified", nargs="+", choices=[*CHANNELS, *poster.CHANGES], default=[]
    )
    end.add_argument(
        "--checked",
        nargs="+",
        choices=list(poster.CHECKS),
        default=[],
        help="已核对的体检指标和保留项，不计入调整",
    )
    end.add_argument(
        "--saved-mib", type=int, default=0, help="回收后实测增加的 MiB，取整数"
    )
    end.add_argument(
        "--recipient",
        choices=["妈妈", "爸爸"],
        default="",
        help="海报抬头，未指定时使用通用标题",
    )
    end.add_argument(
        "--repo",
        default="https://github.com/Norcy/CleanYourPhone",
        help="二维码指向的公开 GitHub 仓库主页",
    )
    args = parser.parse_args()
    if args.action == "finish":
        finish(args, parser)
        return
    if args.action == "demo":
        print("演示数据 · 未连接手机")
        report(
            "示例手机",
            "15\nMemAvailable: 3145728 kB\ntemperature: 336\nThermal Status: 0\n60000",
            (100 * 2**20, 9 * 2**20),
            {"mobile-ads": "未关闭", "shop-deals": "已关闭"},
            set(GUIDES),
        )
        return
    if not shutil.which("adb"):
        parser.error("请先安装 Android SDK Platform-Tools，并将 adb 加入 PATH。")
    found = devices()
    if args.action == "devices":
        if not found:
            print("没有发现带连接编号的设备，请检查数据线和调试授权。")
        for key, (_, state, model) in found.items():
            print(f"{key}  {model}  {state}")
        return
    if args.t not in found or found[args.t][1] != "device":
        parser.error("请先运行 devices，再用 -t ID 指定状态为 device 的手机。")
    serial, _, model = found[args.t]
    phone = Phone(args.t, serial, model)
    if phone.shell("am get-current-user") != "0":
        raise SystemExit("首版仅支持主用户，请切回主用户后重试。")
    print(f"目标 {model} · 连接 {args.t}")
    if args.action == "scan":
        phone.scan()
    elif args.action == "open":
        phone.open_channel(args.key)
    elif args.action == "cache":
        phone.cache()


if __name__ == "__main__":
    main()

# 手动操作指南

## 用电脑助手连接手机

如果助手无法自动下载，先[下载项目](https://github.com/Norcy/CleanYourPhone/archive/refs/heads/main.zip)并解压。选择包含 `AGENTS.md` 的文件夹。只授权这个目录。

- **WorkBuddy**　新建任务，将这个文件夹设为工作目录，使用支持本地终端的任务。
- **豆包工作**　在电脑端新建工作任务，运行环境选「本地电脑」，添加这个文件夹作为项目。
- **Codex / Claude Code**　在本机打开这个目录。

发送 [README 中的提示词](README.md#立即开始)。手机要连到执行任务的电脑上。若助手无法运行本地命令，可按下文自行操作，或直接看[应用设置清单](GUIDE.md)。

## 先试试看

进入解压后的项目目录，用 Python 3.10 或更新版本运行。基础体检仅使用标准库。

```sh
python3 cleanyourphone.py demo
```

演示使用虚构数据，离线可用。Windows 上如果使用 Python 启动器，将本指南里的 `python3` 换成 `py -3`，将 `.venv/bin/python` 换成 `.venv\Scripts\python.exe`。

## 自己操作

安装 [Android SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools)，让终端能找到 adb。在手机上开启 USB 调试，用数据线连接自己的电脑，解锁后核对并授权。无需开启额外的安全调试权限。用完可以关闭 USB 调试。

```sh
python3 cleanyourphone.py devices
python3 cleanyourphone.py -t 7 scan
```

把示例中的 7 换成当前连接编号。重新插线或重启 ADB 后先重新查看。多台同型号设备无法区分时，先断开无关设备。首版只支持 Android 主用户，建议用近期版本的 Platform-Tools。

| 看到的情况 | 可以怎么做 |
| --- | --- |
| 提示中国移动营销渠道未关闭 | 按下方示例打开设置，确认类别名称后再关。保留账户、订单和验证码 |
| 有截图弹窗或摇一摇广告 | 看[应用内设置清单](GUIDE.md)，按手机实际菜单调整 |
| 空间偏少 | 先看系统存储分类。需要时使用 cache 预览回收目标 |
| 温控等级较高 | 冷却后复测。单次温度或内存读数不能诊断故障 |

### 关闭或恢复一类通知

```sh
python3 cleanyourphone.py -t 7 open mobile-ads
python3 cleanyourphone.py -t 7 scan
```

仅使用本机 scan 输出中的代号。open 只打开系统页面，记下原状态，再由你切换。**如果跳转到整个 App 的总开关、名称不符或混有重要消息，直接返回。** 重新体检核对。想恢复就用同一个 open 命令调回原状态，之前已经关闭的不要重新打开。

首版识别小米推送中中国移动、小米商城、抖音和哔哩哔哩的部分渠道。其他品牌也能尝试基础体检。渠道状态不等于实际推送开关，系统总开关和应用内设置也会影响收信。输出格式随系统版本变化，找不到对应渠道时不猜。

### 可选的缓存回收

```sh
python3 cleanyourphone.py -t 7 cache
```

15% 是本项目的可用空间目标。已达目标时不会清理，非交互环境只预览。未达目标时仅在本地交互终端键入 `CLEAN` 后请求 Android 回收内部存储的应用缓存。目标是清理后希望剩余的空间，实际释放量以两次读取的差值为准，同时运行的应用也会影响结果。

**回收无法撤销，影响范围由系统决定，可能涉及其他用户的缓存。** 部分内容可能要重新下载。重要内容若仅保存在缓存中、设备由多人共用或无法确认，跳过此步。工具不会清空应用数据，也不会遍历相册和聊天目录。

## 完工海报

跟随 [AGENTS.md](AGENTS.md) 完成优化并复查后，`finish` 把同一份结果填入四款固定 HTML 模板，在本机用 Chromium 排版并导出 PNG。插画和文案随项目提供，无需调用 AI 绘图服务。调整数只统计确认改变的项目。可用 `--checked` 另列实测过的体检指标和确认保留的设置，代号见 [poster.py](poster.py) 的 `CHECKS`。只核对未调整时不出图。相同代号只计一次。不会自动发送。

首次生成前，在项目虚拟环境里安装海报依赖和无头浏览器。需要本机有简体中文字体，也可用环境变量 `CYP_FONT` 指定中文字体文件。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-poster.txt
.venv/bin/python -m playwright install chromium --only-shell
.venv/bin/python cleanyourphone.py finish -h
```

手动使用时，按本次实际成果填写。加上 `--recipient 妈妈` 或 `--recipient 爸爸` 可在标题里写上称呼，省略时使用「手机优化好啦！」。下面的命令仅适用于确认关闭了中国移动营销通知、首页弹窗和淘宝截图弹窗，且回收后可用空间实测增加 512 MiB 的情况。

```sh
.venv/bin/python cleanyourphone.py finish --verified mobile-ads mobile-popup taobao-shot --saved-mib 512
```

`finish` 只排版你提供的已核实项目，不连接设备，也不自行证明改动。应用内代号见 [poster.py](poster.py)，系统通知代号见 scan。没回收空间就省略 `--saved-mib`，只有缓存变化就省略 `--verified`。

打开命令输出的 `index.html`，点击图片可放大，选一款点「保存这张海报」。也可以直接告诉助手选 A、B、C 或 D。四张原图和选择页在同一个 `local/CleanYourPhone-…/` 目录中，已被 Git 忽略。转发前请核对应用名称和成果。

海报二维码默认指向 [CleanYourPhone 项目主页](https://github.com/Norcy/CleanYourPhone)。维护分支项目时，可用 `--repo` 指定自己的公开 GitHub 仓库主页。二维码在本地生成，不添加设备信息、跟踪参数或短链接。

## 隐私与贡献

工具在手机上过滤通知，只取推送渠道标识及重要性。为识别支持的应用，会在电脑内存中读取主用户包名列表。默认不保存报告、不上传数据。使用在线助手时，其可见的终端输出可能发送给模型服务。对隐私敏感时可独立运行。

欢迎补充机型和应用版本、设置入口、保留项、恢复方式，以及虚构的测试数据。不要上传设备标识、截图、完整日志或实际使用记录。开发者可在 macOS 或 Linux 上运行 `python3 -m unittest`，测试不连接设备。

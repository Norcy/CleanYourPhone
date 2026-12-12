import io
import sys
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

import cleanyourphone as app
import poster


class FinishTest(unittest.TestCase):
    def test_unverified(self):
        for extra in ([], ["--checked", "storage"]):
            with (
                self.subTest(extra=extra),
                patch.object(sys, "argv", ["tool", "finish", *extra]),
                redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                app.main()

    def test_summary(self):
        with (
            patch.object(
                sys,
                "argv",
                [
                    "tool",
                    "finish",
                    "--verified",
                    "mobile-ads",
                    "mobile-ads",
                    "taobao-shot",
                    "--saved-mib",
                    "320",
                    "--checked",
                    "memory",
                    "memory",
                    "wechat-call",
                    "--recipient",
                    "妈妈",
                ],
            ),
            patch.object(app, "adb") as adb,
            patch("importlib.util.find_spec", return_value=True),
            patch.object(poster, "render", side_effect=SystemExit) as render,
            self.assertRaises(SystemExit),
        ):
            app.main()
        render.assert_called_once_with(
            [("关闭多余通知", "营销推广", "中国移动"), poster.CHANGES["taobao-shot"]],
            320,
            "https://github.com/Norcy/CleanYourPhone",
            "妈妈",
            [poster.CHECKS["memory"], poster.CHECKS["wechat-call"]],
        )
        adb.assert_not_called()

    def test_group_by_feature(self):
        groups = poster.group_features(
            [
                ("关闭多余通知", "营销推广", "抖音"),
                poster.CHANGES["kuaishou-promos"],
                poster.CHECKS["wechat-message"],
                poster.CHECKS["sms"],
                poster.CHECKS["memory"],
            ]
        )
        self.assertEqual(
            groups,
            {
                "关闭多余通知": ["营销推广  ·  抖音、快手"],
                "保留重要提醒": ["新消息  ·  微信、短信"],
                "手机体检": ["当前可用内存"],
            },
        )

    def test_actual_stats(self):
        stats, cards = poster.summary(
            [("关闭多余通知", "营销推广", "抖音"), poster.CHANGES["kuaishou-promos"]],
            0,
            [poster.CHECKS["sms"]],
        )
        self.assertEqual(stats, [("完成优化", 2, "项"), ("关闭推广通知", 1, "类")])
        self.assertEqual(len(cards), 2)
        self.assertEqual(
            poster.summary([], 320, [])[0],
            [("完成优化", 1, "项"), ("释放空间", 320, "MiB")],
        )

    def test_all_features_have_cards(self):
        items = list(poster.CHANGES.values()) + list(poster.CHECKS.values())
        self.assertEqual(
            {title for title, _, _ in items},
            set(poster.ICONS) - {"清理手机空间", "清理与体检"},
        )

    def test_private_link(self):
        with self.assertRaises(SystemExit):
            poster.render([], 100, "https://github.com/example/project?private=sample")

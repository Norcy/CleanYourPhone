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
            [("中国移动", "关闭营销推广通知"), poster.CHANGES["taobao-shot"]],
            320,
            "https://github.com/Norcy/CleanYourPhone",
            "妈妈",
            [poster.CHECKS["memory"], poster.CHECKS["wechat-call"]],
        )
        adb.assert_not_called()

    def test_private_link(self):
        with self.assertRaises(SystemExit):
            poster.render([], 100, "https://github.com/example/project?private=sample")

import io
import subprocess
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import cleanyourphone as app


class PhoneTest(unittest.TestCase):
    def setUp(self):
        self.phone = app.Phone("7", "fictional", "Example")

    def query(self, sample):
        result = subprocess.run(
            ["sh", "-c", "dumpsys() { cat; }\n" + app.CHANNEL_QUERY],
            input=sample,
            text=True,
            capture_output=True,
            check=True,
        )
        return result.stdout

    def test_channel_filter(self):
        sample = """
      AppSettings: com.xiaomi.shop (10001)
        NotificationChannel{mId='mipush|com.xiaomi.shop|100093', mName=平台福利, mImportance=3, mDeleted=false}
        NotificationChannel{mId='mipush|com.xiaomi.shop|default', mName=订单, mImportance=4, mDeleted=false}
        NotificationChannel{mId='mipush|com.xiaomi.shop|msa_notification_ad_com.xiaomi.shop', mImportance=4, mDeleted=true}
      AppSettings: com.xiaomi.shop (110001)
        NotificationChannel{mId='mipush|com.xiaomi.shop|100093', mName=平台福利, mImportance=0, mDeleted=false}
"""
        output = self.query(sample)
        self.assertEqual(app.parse_channels(output), {"shop-deals": "未关闭"})
        self.assertNotIn("订单", output)
        self.assertEqual(
            app.parse_channels("mipush|com.xiaomi.shop|100093 0"),
            {"shop-deals": "已关闭"},
        )

    def test_missing_channel_info(self):
        unknown = self.query("Permission Denial")
        self.assertIsNone(app.parse_channels(unknown))
        replies = [
            "15\n60000",
            "package:android",
            "/dev/test 1000 900 100 90% /data",
            unknown,
        ]
        with (
            patch.object(self.phone, "shell", side_effect=replies),
            redirect_stdout(io.StringIO()) as out,
        ):
            self.phone.scan()
        self.assertIn("存储可用", out.getvalue())
        self.assertIn("通知渠道信息不可用", out.getvalue())
        with (
            patch.object(self.phone, "shell", return_value=unknown) as shell,
            self.assertRaises(SystemExit),
        ):
            self.phone.open_channel("mobile-ads")
        shell.assert_called_once_with(app.CHANNEL_QUERY)

    def test_wrong_transport(self):
        with (
            patch.object(
                app, "devices", return_value={"7": ("other", "device", "Example")}
            ),
            patch.object(app, "adb") as adb,
            self.assertRaises(SystemExit),
        ):
            self.phone.storage()
        adb.assert_not_called()

    def test_unrecognized_storage(self):
        with self.assertRaises(SystemExit):
            app.parse_storage("permission denied")

    def test_scan_is_read_only(self):
        replies = [
            "15\n60000",
            "package:android",
            "/dev/test 1000 900 100 90% /data",
            "",
        ]
        with (
            patch.object(self.phone, "shell", side_effect=replies) as shell,
            redirect_stdout(io.StringIO()),
        ):
            self.phone.scan()
        for call in shell.call_args_list:
            self.assertNotRegex(
                call.args[0], r"trim-caches|am start|settings put|pm clear|uninstall"
            )

    def test_cache(self):
        for free, tty, answer, expected in [
            (200, True, "CLEAN", False),
            (100, True, "", False),
            (100, False, "CLEAN\n", False),
            (100, True, "no\n", False),
            (100, True, "CLEAN\n", True),
        ]:
            with (
                self.subTest(free=free, answer=answer),
                patch.object(self.phone, "storage", return_value=(1000, free)),
                patch.object(self.phone, "shell", side_effect=["0", ""]) as shell,
                patch("sys.stdin", io.StringIO(answer)) as stdin,
                patch.object(stdin, "isatty", return_value=tty),
                redirect_stdout(io.StringIO()),
            ):
                self.phone.cache()
                if expected:
                    shell.assert_called_with("pm trim-caches 153600 internal")
                else:
                    shell.assert_not_called()

    def test_open(self):
        with (
            patch.object(self.phone, "channels", return_value={}),
            patch.object(self.phone, "shell") as shell,
            self.assertRaises(SystemExit),
        ):
            self.phone.open_channel("shop-deals")
        shell.assert_not_called()
        with (
            patch.object(self.phone, "channels", return_value={"shop-deals": "已关闭"}),
            patch.object(self.phone, "shell", return_value="Status: ok") as shell,
            redirect_stdout(io.StringIO()),
        ):
            self.phone.open_channel("shop-deals")
        self.assertIn("'mipush|com.xiaomi.shop|100093'", shell.call_args.args[0])

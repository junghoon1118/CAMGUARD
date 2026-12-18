import time
import unittest

from camguard_lab import safety
from camguard_lab.attacks import ATTACKS
from camguard_lab.config import load
from camguard_lab.lab import Lab


def fast(config):
    for a in config["attacks"].values():
        a["interval_s"] = 0   # 상한(safety.MIN_INTERVAL_S)으로 올라간다
    return config


class Safety(unittest.TestCase):
    def setUp(self):
        self.config = load()

    def test_refuses_outside_lab(self):
        for ip in ["8.8.8.8", "192.168.0.10", "10.0.0.5", "not-an-ip"]:
            with self.assertRaises(safety.SafetyError):
                safety.check_target(ip, self.config)

    def test_refuses_unregistered_lab_device(self):
        with self.assertRaises(safety.SafetyError):
            safety.check_target("192.168.50.77", self.config)

    def test_config_cannot_widen_targets(self):
        self.config["devices"]["camera"] = "1.1.1.1"
        with self.assertRaises(safety.SafetyError):
            ATTACKS["slow_scan"](self.config).target()

    def test_sink_must_be_configured_private(self):
        with self.assertRaises(safety.SafetyError):
            safety.check_sink("192.168.0.99", 9100, self.config)
        self.config["sink"]["ip"] = "8.8.8.8"
        with self.assertRaises(safety.SafetyError):
            safety.check_sink("8.8.8.8", 9100, self.config)

    def test_intensity_is_capped(self):
        s = safety.limit("slow_scan", {"interval_s": 0, "ports": list(range(1000)), "duration_s": 9999})
        self.assertGreaterEqual(s["interval_s"], 0.5)
        self.assertLessEqual(len(s["ports"]), safety.MAX_PORTS)
        self.assertLessEqual(s["duration_s"], safety.MAX_DURATION_S)


class DetectAndBlock(unittest.TestCase):
    def run_attack(self, name, autoblock=True, seconds=20):
        lab = Lab(fast(load()), mock=True)
        lab.set_autoblock(autoblock)
        lab.start_attack(name)
        end = time.time() + seconds
        while time.time() < end and not lab.firewall.blocked and lab.attack.sent < 30:
            time.sleep(0.1)
        lab.stop_attack()
        return lab

    def test_each_attack_is_detected_and_blocked(self):
        expect = {"slow_scan": "192.168.0.66", "slow_login": "192.168.0.66", "trickle": "192.168.0.50"}
        for name, ip in expect.items():
            with self.subTest(name=name):
                lab = self.run_attack(name)
                self.assertIn(ip, lab.firewall.blocked)
                self.assertNotIn("192.168.50.192", lab.firewall.blocked)   # 카메라는 막지 않는다

    def test_autoblock_off_only_alerts(self):
        lab = self.run_attack("slow_scan", autoblock=False, seconds=12)
        self.assertFalse(lab.firewall.blocked)
        self.assertTrue(lab.detector.alerted)

    def test_never_blocks_allowlist(self):
        lab = Lab(load(), mock=True)
        self.assertFalse(lab.firewall.block("192.168.50.1"))
        self.assertFalse(lab.firewall.blocked)


class Devices(unittest.TestCase):
    def test_device_values_from_traffic(self):
        lab = Lab(load(), mock=True)
        lab.run_background()
        time.sleep(2.5)
        d = lab.devices()
        lab.stop_event.set()
        self.assertTrue(d["camera"]["online"])
        self.assertGreater(d["camera"]["mbps"], 0)
        self.assertEqual(d["camera"]["share_other"], 0)        # 평소에는 휴대폰으로만
        self.assertGreater(d["phone"]["mbps"], 0)
        self.assertEqual(len(d["camera"]["hourly"]), 12)
        self.assertIn("192.168.50.192", [x["ip"] for x in d["router"]["devices"]])


if __name__ == "__main__":
    unittest.main()

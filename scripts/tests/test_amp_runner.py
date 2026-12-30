import configparser
from pathlib import Path
import subprocess
import tempfile
import unittest


AMP_RUNNER = Path(__file__).resolve().parents[2] / "bin" / "amp-runner"
UNIT = Path(__file__).resolve().parents[2] / "systemd" / "user" / "amp-runner.service"


class AmpRunnerTest(unittest.TestCase):
    def run_runner(self, present, links={}):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            home.mkdir()
            for name in present:
                (home / name).mkdir(parents=True)
            for name, target in links.items():
                (home / name).symlink_to(target)
            shims = home / ".local/share/mise/shims"
            shims.mkdir(parents=True)
            log = root / "calls"
            amp = shims / "amp"
            amp.write_text(
                '#!/bin/sh\npwd > "$TEST_LOG"\nfor a in "$@"; do echo "$a" >> "$TEST_LOG"; done\n'
            )
            amp.chmod(0o755)
            result = subprocess.run(
                ["bash", str(AMP_RUNNER)],
                env={
                    "HOME": str(home),
                    "PATH": "/usr/bin:/bin",
                    "AMP_RUNNER_ID": "box.example.com",
                    "TEST_LOG": str(log),
                },
                capture_output=True,
                text=True,
            )
            calls = log.read_text().splitlines() if log.exists() else []
            for i, arg in enumerate(calls):
                if arg == "--dir":
                    self.assertTrue(Path(calls[i + 1]).is_dir(), calls[i + 1])
            return result, [c.replace(str(home), "~") for c in calls]

    def test_serves_only_present_directories(self):
        result, calls = self.run_runner(["Work", ".dotfiles", "Dropbox/@taptap"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            calls,
            [
                "~/Work",
                "--no-tui",
                "--remote-control-terminal",
                "--desktop",
                "--share-network",
                "--amp-env",
                "--dir",
                "~/.dotfiles",
                "--dir",
                "~/Dropbox/@taptap",
                "--discover-dirs",
                "--runner-id",
                "box",
            ],
        )
        self.assertIn("skipping missing directory", result.stderr)

    def test_starts_in_first_present_directory_without_repos(self):
        result, calls = self.run_runner([".dotlocal"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls[0], "~/.dotlocal")
        self.assertNotIn("--dir", calls)

    def test_serves_lowercase_dropbox(self):
        result, calls = self.run_runner(["Work", "dropbox/@veronica"])
        self.assertEqual(result.returncode, 0, result.stderr)
        # On case-insensitive volumes the first candidate, Dropbox, also exists.
        self.assertEqual(calls.count("--dir"), 1)
        self.assertEqual(calls[calls.index("--dir") + 1].lower(), "~/dropbox/@veronica")

    def test_skips_directories_resolving_to_one_already_served(self):
        result, calls = self.run_runner(
            ["Work", ".dotfiles"], links={".dotlocal": ".dotfiles"}
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls.count("~/.dotfiles"), 1)
        self.assertNotIn("~/.dotlocal", calls)
        self.assertIn("skipping duplicate directory", result.stderr)

    def test_exits_config_error_when_nothing_exists(self):
        result, calls = self.run_runner([])
        self.assertEqual(result.returncode, 78)
        self.assertEqual(calls, [])


class AmpRunnerUnitTest(unittest.TestCase):
    def test_unit_leaves_start_directory_and_empty_exit_to_wrapper(self):
        lines = UNIT.read_text().splitlines()
        # systemd would fail before the wrapper runs if this directory is missing
        self.assertFalse([l for l in lines if l.startswith("WorkingDirectory=")])
        self.assertIn("RestartPreventExitStatus=78", lines)

    def test_herdr_startup_is_ordered_but_not_required(self):
        unit = configparser.ConfigParser(interpolation=None, strict=False)
        unit.read(UNIT)
        self.assertIn("herdr-server.service", unit["Unit"]["Wants"].split())
        self.assertIn("herdr-server.service", unit["Unit"]["After"].split())
        for dependency in ("Requires", "Requisite", "BindsTo", "PartOf"):
            self.assertNotIn(
                "herdr-server.service", unit["Unit"].get(dependency, "").split()
            )

    def test_dns_wait_cannot_block_startup(self):
        lines = UNIT.read_text().splitlines()
        waits = [l for l in lines if l.startswith("ExecStartPre=")]
        self.assertEqual(len(waits), 1)
        self.assertTrue(waits[0].startswith("ExecStartPre=-/usr/bin/timeout 30 "))


if __name__ == "__main__":
    unittest.main()

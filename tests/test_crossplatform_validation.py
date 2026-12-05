import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "validate_crossplatform_vst3.sh"


class CrossPlatformValidationTests(unittest.TestCase):
    def run_validator(self, platform, *, validator_status=0, missing=False):
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            bundle = cwd / "build/DelayPlugin_artefacts/Release/VST3/Skell-Delay.vst3"
            if not missing:
                (bundle / "Contents").mkdir(parents=True)
            validator = cwd / "pluginval.app/Contents/MacOS/pluginval"
            validator.parent.mkdir(parents=True)
            validator.write_text('#!/bin/bash\nprintf "%s\\n" "$@"\nexit "$TEST_STATUS"\n')
            validator.chmod(0o755)
            (cwd / "pluginval").symlink_to(validator)
            wrapper = cwd / "xvfb-run"
            wrapper.write_text('#!/bin/bash\n[[ "$1" == -a ]] || exit 91\nshift\nexec "$@"\n')
            wrapper.chmod(0o755)
            env = {**os.environ, "PATH": f"{tmp}:{os.environ['PATH']}", "TEST_STATUS": str(validator_status)}
            return subprocess.run(
                ["bash", str(RUNNER), platform], cwd=tmp, env=env, text=True,
                capture_output=True, check=False,
            )

    def test_macos_vst3_succeeds_without_au(self):
        run = self.run_validator("macOS")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("--strictness-level\n10\n--validate-in-process\n", run.stdout)
        self.assertIn("/Skell-Delay.vst3", run.stdout)

    def test_real_validator_failure_is_propagated_on_both_platforms(self):
        for platform in ("macOS", "Linux"):
            with self.subTest(platform=platform):
                self.assertEqual(self.run_validator(platform, validator_status=7).returncode, 7)

    def test_missing_vst3_fails_before_invoking_validator(self):
        run = self.run_validator("macOS", missing=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn("bundle is missing", run.stderr)
        self.assertNotIn("--strictness-level", run.stdout)

    def test_linux_success_uses_same_strictness(self):
        run = self.run_validator("Linux")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("--strictness-level\n10\n", run.stdout)


if __name__ == "__main__":
    unittest.main()

import importlib.util
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('doctor', Path(__file__).with_name('doctor.py'))
doctor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(doctor)


class DoctorTests(unittest.TestCase):
    def test_optional_tools_do_not_block_core_application(self):
        with patch.object(doctor.shutil, 'which', return_value=None):
            report = doctor.diagnose('native')
        self.assertTrue(report['passed'])
        self.assertEqual(report['checks'][0]['status'], 'skip')
        self.assertEqual(len([v for v in report['checks'] if v['status'] == 'optional_missing']), 6)

    def test_missing_engine_is_actionable_and_read_only(self):
        with patch.object(doctor.shutil, 'which', return_value='docker'), \
             patch.object(doctor, 'formatted_output', return_value=''), \
             patch.object(doctor, 'command_ok', return_value=True) as run:
            report = doctor.diagnose('docker')
        self.assertFalse(report['passed'])
        self.assertFalse(report['runtime_data_modified'])
        self.assertTrue(all(call.args[0][1:] == ['compose', 'version'] for call in run.call_args_list))

    def test_wrong_container_type_or_image_rejected(self):
        with patch.object(doctor.shutil, 'which', return_value='docker'), \
             patch.object(doctor, 'formatted_output', side_effect=['windows/amd64', 'linux/arm64']), \
             patch.object(doctor, 'command_ok', return_value=True):
            report = doctor.diagnose('docker', image='fixture')
        self.assertFalse(report['passed'])
        self.assertEqual({v['code'] for v in report['checks'] if v['status'] == 'fail'}, {'linux_engine', 'application_image'})

    def test_stderr_and_config_paths_not_reported(self):
        secret = 'fixture-credential-not-for-output'
        failure = subprocess.CompletedProcess([], 1, stdout=b'', stderr=secret.encode())
        with patch.object(doctor.subprocess, 'run', return_value=failure):
            self.assertEqual(doctor.formatted_output(['docker']), '')
            self.assertFalse(doctor.command_ok(['docker']))
        with patch.object(doctor.shutil, 'which', return_value='docker'), \
             patch.object(doctor, 'formatted_output', return_value='linux/amd64'), \
             patch.object(doctor, 'command_ok', return_value=False):
            report = doctor.diagnose('docker', compose_file=Path(secret), env_file=Path(secret))
        self.assertNotIn(secret, json.dumps(report))


if __name__ == '__main__':
    unittest.main()

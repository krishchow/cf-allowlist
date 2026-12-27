import unittest
from unittest.mock import patch

import manage


class ScheduleTests(unittest.TestCase):
    @patch("manage.subprocess.run")
    @patch("manage.crontab")
    def test_preserve_other_jobs_and_repeat(self, read, run):
        other = "# keep\n0 0 * * * /bin/true\n"
        scheduled = other + manage.JOB + "\n"
        read.return_value = other
        manage.schedule(True)
        self.assertEqual(run.call_args.kwargs["input"], scheduled)
        read.return_value = scheduled
        manage.schedule(True)
        self.assertEqual(run.call_count, 1)
        manage.schedule(False)
        self.assertEqual(run.call_args.kwargs["input"], other)

    @patch("manage.subprocess.run")
    def test_cron_error_does_not_replace_jobs(self, run):
        run.return_value.returncode = 1
        run.return_value.stderr = "permission denied"
        with self.assertRaises(SystemExit):
            manage.schedule(True)
        self.assertEqual(run.call_count, 1)

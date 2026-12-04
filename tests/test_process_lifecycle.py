import unittest
from unittest.mock import Mock, patch

from backend.tools.process_manager import ProcessManager
from backend.tools.subtitle_extractor_remote_call import SubtitleExtractorRemoteCall


class LifecycleTests(unittest.TestCase):
    def test_remote_stop_delivers_queued_error_before_return(self):
        caller = SubtitleExtractorRemoteCall()
        errors = []
        caller.register_error_callback(lambda error: errors.append(str(error)))
        caller.remote_call_catch_error(caller.queue, RuntimeError('OCR failed'))
        caller.stop()
        self.assertEqual(errors, ['OCR failed'])
        self.assertFalse(caller._thread.is_alive())

    def test_remote_stop_wakes_idle_reader(self):
        caller = SubtitleExtractorRemoteCall()
        caller.stop()
        self.assertFalse(caller._thread.is_alive())

    def test_shutdown_cleanup_does_not_start_threads(self):
        manager = ProcessManager()
        manager.processes = {'child': object(), 'pid': 123}
        with patch.object(manager, 'terminate_by_process') as by_process, \
             patch.object(manager, 'terminate_by_pid') as by_pid, \
             patch('concurrent.futures.ThreadPoolExecutor', side_effect=RuntimeError('shutting down')):
            manager.terminate_all()
        by_process.assert_called_once()
        by_pid.assert_called_once_with(123)
        self.assertFalse(manager.processes)


if __name__ == '__main__':
    unittest.main()

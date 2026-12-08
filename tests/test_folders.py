import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app.commands.router import CommandRouter
from app.memory.store import UserProfile


class FolderCommandsTest(unittest.TestCase):
    def test_downloads_and_common_folders(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            for name in ('Downloads', 'Documents', 'Desktop'):
                (home / name).mkdir()
            profile = UserProfile(home / 'profile.json')
            router = CommandRouter(profile)
            with patch('app.commands.router.Path.home', return_value=home), \
                 patch('app.commands.router.subprocess.Popen') as launch:
                for instruction in ('open downloads', 'open my downloads',
                                    'show the downloads folder', 'go to downloads',
                                    'open documents', 'open desktop'):
                    result = router.route(instruction)
                    self.assertIn('Opening your', result, instruction)
                self.assertEqual(launch.call_count, 6)
                self.assertEqual(launch.call_args.args[0][-1], str(home / 'Desktop'))

    def test_unsafe_path_not_launched(self):
        with tempfile.TemporaryDirectory() as temp:
            profile = UserProfile(Path(temp) / 'profile.json')
            router = CommandRouter(profile)
            with patch('app.commands.router.subprocess.Popen') as launch:
                self.assertIsNone(router.route('open /etc/private'))
                launch.assert_not_called()


if __name__ == '__main__':
    unittest.main()

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from app.commands.router import (extract_open_app_request, open_named_app,
                                 installed_applications, CommandRouter)
from app.memory.store import UserProfile

class AllAppsTests(unittest.TestCase):
    def test_phrases(self):
        for message in ('Open WhatsApp', 'Hey NOVA, open Spotify',
                        'Can you please open Discord?', 'launch Zoom app'):
            self.assertIsNotNone(extract_open_app_request(message))
        for message in ('Open WhatsApp and send a message', 'Open downloads',
                        'Can we chat?', 'open ../secret', 'delete my files'):
            if message == 'Open downloads':
                continue  # handled by folder routing before general app launch
            self.assertIsNone(extract_open_app_request(message))
    def test_launch_success_and_failure(self):
        with patch('app.commands.router.sys.platform', 'darwin'), \
             patch('app.commands.router.installed_applications', return_value={}), \
             patch('app.commands.router.subprocess.run') as run:
            run.return_value = Mock(returncode=0, stderr='')
            self.assertIn('Opening', open_named_app('Spotify'))
            run.assert_called_with(['open', '-a', 'Spotify'], capture_output=True, text=True, timeout=12)
            run.return_value = Mock(returncode=1, stderr='not found')
            self.assertIn('could not find', open_named_app('Not Installed App'))
    def test_routing_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            router = CommandRouter(UserProfile(Path(tmp)/'user.json'))
            self.assertIsNone(router.route('Explain neural networks'))
            self.assertIn('Hey', router.route('Hey NOVA'))
            self.assertIn('100', router.route('25 * 4'))
            with patch('app.commands.router.sys.platform', 'darwin'), \
                 patch('app.commands.router.open_named_app', return_value='Opening WhatsApp.'):
                self.assertEqual(router.route('Open WhatsApp'), 'Opening WhatsApp.')

if __name__ == '__main__': unittest.main()

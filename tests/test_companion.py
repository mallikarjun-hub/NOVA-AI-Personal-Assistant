import tempfile
import unittest
from pathlib import Path
from app.memory.store import UserProfile
from app.commands.router import CommandRouter
from app.utils.voice import available_mac_voices

class TestCompanion(unittest.TestCase):
    def test_settings_persist(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'profile.json'
            profile = UserProfile(path)
            self.assertEqual(profile.get_personality(), 'friendly')
            profile.set_personality('friendly')
            profile.set_voice('Victoria')
            new = UserProfile(path)
            self.assertEqual(new.get_personality(), 'friendly')
            self.assertEqual(new.get_voice(), 'Victoria')
    def test_greeting_and_commands(self):
        with tempfile.TemporaryDirectory() as temp:
            profile = UserProfile(Path(temp) / 'profile.json')
            router = CommandRouter(profile)
            self.assertIn('hey', router.route('hey nova').lower())
            self.assertIn('100',router.route('25 * 4'))
            profile.set_personality('friendly')
            self.assertNotIn('sweetheart', router.route('hey nova').lower())
    def test_voice_choices(self):
        self.assertTrue(available_mac_voices())
if __name__ == '__main__': unittest.main()

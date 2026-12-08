import tempfile
import unittest
from pathlib import Path
from app.commands.router import safe_calculate, CommandRouter
from app.memory.store import ConversationMemory, UserProfile


class TestCore(unittest.TestCase):
    def test_calculator(self):
        self.assertEqual(safe_calculate('25 * 4'), 100)
        self.assertEqual(safe_calculate('2 + 3 * 4'), 14)
        self.assertRaises(ValueError, safe_calculate, '__import__("os")')
        self.assertRaises(ZeroDivisionError, safe_calculate, '4/0')

    def test_memory(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / 'history.json'
            m = ConversationMemory(max_messages=2, file_path=file)
            m.add('user', 'hello')
            m.add('assistant', 'hi')
            m.add('user', 'bye')
            self.assertEqual(len(ConversationMemory(max_messages=2, file_path=file).get_messages()), 2)

    def test_generic_file_authoring(self):
        from unittest.mock import patch
        from app.commands.file_authoring import create_text_file, is_file_creation_request
        self.assertTrue(is_file_creation_request('open VS Code and create a file called factorial.py with factorial code'))
        self.assertTrue(is_file_creation_request('create an HTML webpage for my portfolio'))
        self.assertFalse(is_file_creation_request('Hey NOVA, how are you?'))
        with tempfile.TemporaryDirectory() as temp:
            with patch('app.commands.file_authoring.WORKSPACE', Path(temp)):
                draft={'filename':'different_program.py','content':'print("hello")\n',
                       'summary':'Python demo created','open_vscode':False}
                result=create_text_file(draft)
                self.assertIn('Saved:',result)
                self.assertEqual((Path(temp)/'different_program.py').read_text(),'print("hello")\n')
                again=create_text_file(draft)
                self.assertIn('NOT overwritten',again)
                bad=create_text_file({**draft,'filename':'../outside.py'})
                self.assertIn('unsafe filename',bad)

    def test_name_and_routing(self):
        with tempfile.TemporaryDirectory() as d:
            profile = UserProfile(Path(d) / 'profile.json')
            router = CommandRouter(profile)
            self.assertIn('Chethan', router.route('my name is Chethan'))
            self.assertIn('Chethan', router.route('what is my name'))
            self.assertIn('100', router.route('25 * 4'))
            self.assertIsNone(router.route('Explain machine learning in simple language'))
            self.assertTrue(UserProfile(Path(d) / 'profile.json').has_name())


if __name__ == '__main__':
    unittest.main()

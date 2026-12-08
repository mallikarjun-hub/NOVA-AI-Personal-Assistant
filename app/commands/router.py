"""Explicit, safe local commands; anything else goes to the AI worker."""
import ast
import math
import os
import operator
import platform
import re
import subprocess
import sys
import webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

_OPERATORS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow, ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def safe_calculate(expression):
    """AST-based calculator: no eval(), names or function calls."""
    if len(expression) > 100:
        raise ValueError('Expression is too long')
    tree = ast.parse(expression, mode='eval')

    def walk(node, depth=0):
        if depth > 16:
            raise ValueError('Expression is too complex')
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            if abs(node.value) > 1e12:
                raise ValueError('Number too large')
            return node.value
        if isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
            return _OPERATORS[type(node.op)](walk(node.operand, depth + 1))
        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            left = walk(node.left, depth + 1)
            right = walk(node.right, depth + 1)
            if isinstance(node.op, ast.Pow) and (abs(right) > 12 or abs(left) > 1e6):
                raise ValueError('Exponent is too large')
            outcome = _OPERATORS[type(node.op)](left, right)
            if not math.isfinite(outcome) or abs(outcome) > 1e15:
                raise ValueError('Result is too large')
            return outcome
        raise ValueError('Please enter an arithmetic expression only')

    return walk(tree.body)


# ---------- Desktop tools (macOS) ----------



# General application discovery: launch apps by their installed .app bundle name.
# No shell, AppleScript, arbitrary executable or AI-generated command is run.
_APP_SEARCH_ROOTS = (
    Path('/Applications'), Path.home() / 'Applications', Path('/System/Applications'),
    Path('/System/Library/CoreServices'),
)
_APP_ALIASES = {
    'vscode': 'Visual Studio Code', 'vs code': 'Visual Studio Code',
    'visual studio': 'Visual Studio Code', 'google chrome': 'Google Chrome',
    'chrome': 'Google Chrome', 'finder': 'Finder', 'settings': 'System Settings',
    'preferences': 'System Settings', 'app store': 'App Store',
}


def installed_applications():
    """Return normalized app names mapped to .app bundles; skip nested contents."""
    apps = {}
    for root in _APP_SEARCH_ROOTS:
        if not root.is_dir():
            continue
        for current, dirs, _files in os.walk(root):
            rel_depth = len(Path(current).relative_to(root).parts)
            if rel_depth > 4:
                dirs[:] = []
                continue
            for item in list(dirs):
                if item.lower().endswith('.app'):
                    path = Path(current) / item
                    apps.setdefault(item[:-4].casefold(), path)
                    dirs.remove(item)
    return apps


def open_named_app(requested):
    """Find apps using their installed names, falling back to Launch Services."""
    raw = str(requested).strip()
    if not re.fullmatch(r'[\w .+&()\-]{1,65}', raw, re.UNICODE):
        return 'Please give the name of an app, such as Open Spotify.'
    if sys.platform != 'darwin':
        return 'General application launching is currently supported on macOS only.'
    wanted = _APP_ALIASES.get(raw.casefold(), raw)
    apps = installed_applications()
    target = apps.get(wanted.casefold())
    # Resolve a unique partial match for familiar app name variants.
    if target is None:
        matches = [path for key, path in apps.items() if key.startswith(wanted.casefold() + ' ')]
        if len(matches) == 1:
            target = matches[0]
    args = ['open', '-a', str(target) if target is not None else wanted]
    try:
        completed = subprocess.run(args, capture_output=True, text=True, timeout=12)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f'Could not launch {wanted}: {exc}'
    if completed.returncode:
        return f'I could not find or launch {wanted}. Please check that it is installed. ' + completed.stderr.strip()[:130]
    return f'Opening {target.stem if target else wanted}.'


def extract_open_app_request(text):
    """Accept natural app-opening phrasing without swallowing complex tasks."""
    text = str(text).strip().rstrip('!?., ')
    text = re.sub(r'^(?:(?:hey|hi|hello)[, ]+)?nova[,! ]*', '', text, flags=re.I).strip()
    match = re.fullmatch(
        r'(?:(?:please\s+)?|(?:can|could|would)\s+you\s+(?:please\s+)?)'
        r'(?:open|launch|start|run)\s+(?:the\s+)?(.+?)(?:\s+app)?(?:\s+please)?',
        text, flags=re.I)
    if not match:
        return None
    name = match.group(1).strip()
    # Don't mistakenly execute one action from an unhandled multi-step request.
    if re.search(r'\b(?:and|then|send|message|delete|remove|install|download)\b', name, flags=re.I):
        return None
    if not re.fullmatch(r'[\w .+&()\-]{1,65}', name, flags=re.UNICODE):
        return None
    return name

class CommandRouter:
    def __init__(self, profile):
        self.profile = profile

    def route(self, command):
        """Returns text for a local command; None means AI conversation."""
        raw = str(command).strip()
        txt = raw.lower().strip().rstrip('?.!')
        if not raw:
            return 'Please enter a command.'

        for pattern in (r'^(?:my name is|call me|i am|i\'m)\s+([a-z][a-z\s-]{0,45})[.!]?$',):
            match = re.fullmatch(pattern, raw, re.IGNORECASE)
            if match:
                name = match.group(1).strip().title()
                self.profile.set_name(name)
                return f'Nice to meet you, {name}! I will remember your name.'
        if txt in ('what is my name', "what's my name", 'who am i', 'do you remember my name'):
            return (f'Your name is {self.profile.get_name()}.' if self.profile.has_name()
                    else 'Tell me your name using: My name is ...')
        if txt in ('forget my name', 'clear my name'):
            self.profile.clear()
            return 'Your saved name has been cleared.'
        if txt in ('show conversation history', 'show chat history'):
            return 'Your recent messages are shown in the conversation panel.'
        if txt in ('what can you do', 'help', 'commands'):
            return ('I can talk with you, answer questions using OpenAI, create requested text/code files, calculate expressions, open Google, YouTube, Safari, '
                    'Calculator and Finder, open installed Mac applications by name, run web searches, show system details, and remember your name.')
        if txt in ('hello', 'hi', 'hey', 'hello nova', 'hi nova', 'hey nova', 'hey, nova', 'nova', 'hi there', 'good morning nova', 'good evening nova'):
            suffix = f', {self.profile.get_name()}' if self.profile.has_name() else ''
            return f'Hey{suffix}! How’s it going?'
        if txt in ('what time is it', 'current time', 'time'):
            return 'Local time: ' + datetime.now().strftime('%I:%M %p')
        if txt in ('what is the date', "today's date", 'current date', 'date'):
            return 'Today is ' + datetime.now().strftime('%A, %d %B %Y')
        if txt in ('system information', 'system info', 'computer information'):
            return f'Operating system: {platform.system()} {platform.release()}\nMachine: {platform.machine()}\nPython: {platform.python_version()}'
        if txt in ('battery status', 'battery level', 'battery'):
            try:
                import psutil
                status = psutil.sensors_battery()
                return (f'Battery: {status.percent:.0f}%.' if status else 'Battery details are unavailable.')
            except ImportError:
                return 'Optional package psutil is required for battery status.'
        if txt in ('open google', 'google'):
            return self._url('https://www.google.com', 'Google')
        if txt in ('open youtube', 'youtube'):
            return self._url('https://www.youtube.com', 'YouTube')
        if txt in ('open browser', 'open web'):
            return self._url('https://www.google.com', 'your browser')
        if txt.startswith(('search google for ', 'google search for ', 'search web for ', 'search for ')):
            query = re.sub(r'^(?:search google for|google search for|search web for|search for)\s+', '', raw, flags=re.I).strip()
            if not query:
                return 'Tell me what to search for.'
            return self._url('https://www.google.com/search?q=' + quote_plus(query), f'search results for {query}')
        if txt.startswith('search youtube for '):
            query = raw[len('search youtube for '):].strip()
            return self._url('https://www.youtube.com/results?search_query=' + quote_plus(query), f'YouTube results for {query}')
        # Common user folders: handled locally rather than sent to OpenAI.
        # Do not accept arbitrary paths or shell commands from conversational input.
        folder_aliases = {
            'download': 'Downloads', 'downloads': 'Downloads',
            'document': 'Documents', 'documents': 'Documents',
            'desktop': 'Desktop', 'home': None, 'home folder': None,
            'pictures': 'Pictures', 'photos folder': 'Pictures',
            'music folder': 'Music', 'movies': 'Movies',
        }
        folder_request = re.fullmatch(
            r'(?:open|show|go to|take me to|launch)\s+(?:(?:my|the)\s+)?'
            r'([a-z ]+?)(?:\s+folder)?', txt
        )
        if folder_request:
            folder_name = folder_request.group(1).strip()
            if folder_name in folder_aliases:
                target_name = folder_aliases[folder_name]
                target = Path.home() / target_name if target_name else Path.home()
                return self._open_folder(target, target_name or 'Home')

        if txt in ('open finder', 'open files', 'files', 'open project folder'):
            try:
                project = Path(__file__).resolve().parents[2]
                if sys.platform == 'darwin':
                    subprocess.Popen(['open', str(project)])
                elif sys.platform == 'win32':
                    subprocess.Popen(['explorer', str(project)])
                else:
                    subprocess.Popen(['xdg-open', str(project)])
                return 'Opening the NOVA project folder.'
            except OSError as exc:
                return f'Could not open files: {exc}'
        if txt in ('open calculator', 'calculator'):
            return self._app('Calculator' if sys.platform == 'darwin' else 'calculator')
        if txt in ('open safari', 'safari'):
            if sys.platform != 'darwin':
                return 'Safari launch is available on macOS only.'
            return self._app('Safari')
        if txt in ('open notes', 'notes'):
            if sys.platform != 'darwin':
                return 'Notes launch is configured for macOS.'
            return self._app('Notes')
        if txt in ('open vs code', 'open vscode', 'open visual studio code',
                   'open visual studio', 'launch visual studio code'):
            return self._open_vscode()
        # Open an installed macOS app by its name, not a hard-coded allowlist.
        # All names are validated and passed as argv, never a shell command.
        if txt in ('list apps', 'list installed apps', 'show installed apps'):
            apps = sorted(path.stem for path in installed_applications().values())
            return ('Installed apps: ' + ', '.join(apps[:90]) if apps
                    else 'No applications found in the standard macOS application folders.')
        requested_app = extract_open_app_request(raw)
        if requested_app:
            return open_named_app(requested_app)
        # Convert arithmetic wording without attempting to execute other Python.
        expression = re.sub(r'^(?:calculate|what is|what\'s)\s+', '', txt)
        expression = expression.replace(' multiplied by ', ' * ').replace(' times ', ' * ')
        expression = expression.replace(' divided by ', ' / ').replace(' x ', ' * ')
        if re.fullmatch(r'[\d.\s+\-*/()%]+', expression or ' ') and re.search(r'\d', expression):
            try:
                result = safe_calculate(expression)
                return f'The result is {result:g}.' if isinstance(result, (int, float)) else str(result)
            except (SyntaxError, ValueError, ZeroDivisionError, OverflowError) as exc:
                return f'Calculation error: {exc}'
        return None

    @staticmethod
    def _open_folder(path, name):
        """Open an allowlisted user folder with the OS file manager."""
        if not path.is_dir():
            return f'{name} folder was not found at {path}.'
        try:
            if sys.platform == 'darwin':
                command = ['open', str(path)]
            elif sys.platform == 'win32':
                command = ['explorer', str(path)]
            else:
                command = ['xdg-open', str(path)]
            subprocess.Popen(command)
            return f'Opening your {name} folder.'
        except (OSError, ValueError) as exc:
            return f'Could not open {name}: {exc}'

    @staticmethod
    def _open_vscode(file_path=None):
        """Launch the actual VS Code application; do not claim success on failure."""
        if sys.platform != 'darwin':
            return 'This VS Code launcher is currently configured for macOS.'
        args = ['open', '-a', 'Visual Studio Code']
        if file_path is not None:
            args.append(str(file_path))
        completed = subprocess.run(args, capture_output=True, text=True, timeout=8)
        if completed.returncode != 0:
            return ('The file is ready, but Visual Studio Code could not be opened. '
                    'Install VS Code or open the file manually. '
                    + completed.stderr.strip()[:250])
        return 'Opened Visual Studio Code.'

    @staticmethod
    def _url(url, title):
        try:
            if webbrowser.open(url):
                return f'Opening {title} in your browser.'
            return f'Browser launch was requested for {title}; please check your default browser.'
        except Exception as exc:
            return f'Browser could not open: {exc}'

    @staticmethod
    def _app(name):
        try:
            if sys.platform == 'darwin':
                return open_named_app(name)
            if sys.platform == 'win32' and name == 'calculator':
                subprocess.Popen(['calc.exe'])
                return 'Opening Calculator.'
            if sys.platform.startswith('linux') and name == 'calculator':
                subprocess.Popen(['gnome-calculator'])
                return 'Opening Calculator.'
            return f'{name} launching is not configured on this operating system.'
        except OSError as exc:
            return f'Unable to open {name}: {exc}'

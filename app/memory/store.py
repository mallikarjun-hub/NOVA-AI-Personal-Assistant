"""Simple local JSON persistence. Only the UI writes chat messages."""
import json
import os
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data'


def _read(path, default):
    try:
        with path.open('r', encoding='utf-8') as file:
            return json.load(file)
    except (OSError, ValueError, TypeError):
        return default


def _write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    staging = path.with_suffix(path.suffix + '.tmp')
    with staging.open('w', encoding='utf-8') as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)
    os.replace(staging, path)


class ConversationMemory:
    def __init__(self, max_messages=60, file_path=None):
        self.path = Path(file_path) if file_path else DATA / 'conversation.json'
        self.max_messages = max_messages
        data = _read(self.path, [])
        self.messages = data[-max_messages:] if isinstance(data, list) else []

    def add(self, role, content):
        self.messages.append({'role': role, 'content': str(content),
                              'timestamp': datetime.now(timezone.utc).isoformat()})
        self.messages = self.messages[-self.max_messages:]
        _write(self.path, self.messages)

    def get_messages(self):
        return list(self.messages)

    def clear(self):
        self.messages = []
        _write(self.path, self.messages)


class UserProfile:
    def __init__(self, file_path=None):
        self.path = Path(file_path) if file_path else DATA / 'user_profile.json'
        value = _read(self.path, {})
        self.profile = value if isinstance(value, dict) else {}

    def get_name(self):
        return str(self.profile.get('name', ''))

    def has_name(self):
        return bool(self.get_name().strip())

    def set_name(self, name):
        self.profile['name'] = str(name).strip()[:70]
        _write(self.path, self.profile)

    def clear(self):
        self.profile['name'] = ''
        _write(self.path, self.profile)

    def get_avatar(self):
        return self.profile.get('avatar', 'elastic')

    def set_avatar(self, avatar):
        self.profile['avatar'] = avatar
        _write(self.path, self.profile)

    def get_personality(self):
        value = self.profile.get('personality', 'friendly')
        return 'friendly'  # Previous romantic preference is safely retired.

    def set_personality(self, personality):
        if personality != 'friendly':
            raise ValueError('Unknown personality')
        self.profile['personality'] = personality
        _write(self.path, self.profile)

    def get_voice(self):
        return str(self.profile.get('voice', 'Samantha'))

    def set_voice(self, name):
        self.profile['voice'] = str(name)[:60]
        _write(self.path, self.profile)

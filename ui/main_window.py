"""NOVA Studio v3 — aesthetic AI desktop assistant (PySide6)."""
import os
import sys
from datetime import datetime

from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QLineEdit, QVBoxLayout, QHBoxLayout, QScrollArea, QGridLayout,
    QSizePolicy, QGraphicsDropShadowEffect, QComboBox,
)

import app.config  # noqa: F401; loads optional local .env
from app.ai.openai_assistant import ask_openai
from app.commands.router import CommandRouter
from app.commands.file_authoring import is_file_creation_request, perform_file_request
from app.memory.store import ConversationMemory, UserProfile
from app.utils.voice import listen, speak, available_mac_voices
from ui.avatars import AnimatedAvatar


AVATARS = {
    'elastic': 'Elastic Ring', 'orb': 'Cosmic Orb', 'wave': 'Neon Wave',
    'pulse': 'Pulse Core', 'holo': 'Holo Sphere', 'infinity': 'Infinity',
    'aurora': 'Aurora', 'star': 'Star Core', 'neural': 'Neural Net',
}


class TaskWorker(QThread):
    success = Signal(str)
    failed = Signal(str)

    def __init__(self, function, *args, parent=None):
        super().__init__(parent)
        self.function = function
        self.args = args

    def run(self):
        try:
            self.success.emit(str(self.function(*self.args)))
        except Exception as exc:
            self.failed.emit(str(exc))


def vertical(*widgets, spacing=0, margins=(0, 0, 0, 0)):
    layout = QVBoxLayout()
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    for widget in widgets:
        layout.addWidget(widget)
    return layout


def label(text, object_name='', alignment=None):
    obj = QLabel(text)
    if object_name:
        obj.setObjectName(object_name)
    if alignment is not None:
        obj.setAlignment(alignment)
    return obj


def button(text, object_name='', callback=None):
    obj = QPushButton(text)
    obj.setCursor(Qt.PointingHandCursor)
    if object_name:
        obj.setObjectName(object_name)
    if callback:
        obj.clicked.connect(callback)
    return obj


def with_shadow(widget, blur=32, opacity=90):
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, 8)
    effect.setColor(QColor(0, 0, 0, opacity))
    widget.setGraphicsEffect(effect)
    return widget


class NovaWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.memory = ConversationMemory(max_messages=60)
        self.profile = UserProfile()
        self.router = CommandRouter(self.profile)
        self.avatar_type = self.profile.get_avatar()
        if self.avatar_type not in AVATARS:
            self.avatar_type = 'elastic'
        self.pending_avatar = self.avatar_type
        self.workers = {}
        self.pending_ai = False
        self.voice_enabled = True
        self.setWindowTitle('NOVA  •  AI Companion & Desktop Assistant')
        self.resize(1460, 880)
        self.setMinimumSize(1080, 690)
        self.setObjectName('window')
        self.build_interface()
        self.setStyleSheet(STYLESHEET)
        self.apply_avatar(self.avatar_type)
        self.set_status('READY', 'Assistant is standing by')
        self.add_message('assistant', self.greeting(), persist=False, sound=False)

    def build_interface(self):
        main = QWidget()
        main.setObjectName('main')
        self.setCentralWidget(main)
        shell = QHBoxLayout(main)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)
        shell.addWidget(self.build_sidebar())
        shell.addWidget(self.build_workspace(), 1)
        self.inspector = self.build_inspector()
        shell.addWidget(self.inspector)

    def build_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName('sidebar')
        sidebar.setFixedWidth(232)
        panel = QVBoxLayout(sidebar)
        panel.setContentsMargins(21, 28, 19, 22)
        panel.setSpacing(7)

        brand = QHBoxLayout()
        mini = AnimatedAvatar('elastic')
        mini.setFixedSize(44, 44)
        self.sidebar_avatar = mini
        brand.addWidget(mini)
        words = QWidget()
        words_layout = vertical(label('NOVA', 'brand'), label('A I   S T U D I O', 'brandCaption'), spacing=0)
        words.setLayout(words_layout)
        brand.addWidget(words)
        brand.addStretch()
        panel.addLayout(brand)
        panel.addSpacing(25)
        panel.addWidget(label('WORKSPACE', 'navCaption'))

        self.navs = {}
        for key, title, action in [
            ('home', '⌂    Overview', self.home),
            ('chat', '◉    AI Chat', self.focus_chat),
            ('voice', '◉    Voice Assistant', self.start_voice),
            ('files', '▣    File Explorer', lambda: self.run_command('open files')),
            ('web', '◎    Open Web', lambda: self.run_command('open google')),
        ]:
            control = button(title, 'navButton', action)
            control.setMinimumHeight(49)
            panel.addWidget(control)
            self.navs[key] = control
        panel.addSpacing(20)
        panel.addWidget(label('PREFERENCES', 'navCaption'))
        settings = button('⚙    Appearance', 'navButton', self.toggle_settings)
        settings.setMinimumHeight(49)
        panel.addWidget(settings)
        self.navs['settings'] = settings
        panel.addStretch()

        online = QFrame()
        online.setObjectName('sidebarCard')
        info = QVBoxLayout(online)
        info.setContentsMargins(13, 15, 13, 15)
        info.setSpacing(7)
        info.addWidget(label('✦  NOVA ONLINE', 'greenLabel'))
        info.addWidget(label('HYBRID AI SYSTEM', 'mutedSmall'))
        info.addWidget(label('Local tools + OpenAI', 'cardSmall'))
        panel.addWidget(online)
        panel.addSpacing(12)
        panel.addWidget(label('VERSION 3.0   ·   MCA PROJECT', 'footerLabel'))
        self.activate('chat')
        return sidebar

    def build_workspace(self):
        area = QFrame()
        area.setObjectName('workspace')
        column = QVBoxLayout(area)
        column.setContentsMargins(34, 27, 34, 26)
        column.setSpacing(18)

        top = QHBoxLayout()
        left = QWidget()
        left.setLayout(vertical(label('Your personal AI assistant.', 'heroTitle'),
                                label('NOVA blends intelligent conversation with real desktop actions.', 'heroSubtitle'),
                                spacing=5))
        top.addWidget(left)
        top.addStretch()
        self.status_pill = label('●   READY', 'statusPill')
        top.addWidget(self.status_pill)
        column.addLayout(top)

        hero = with_shadow(QFrame())
        hero.setObjectName('heroCard')
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(24, 11, 30, 11)
        hero_layout.setSpacing(20)
        self.main_avatar = AnimatedAvatar(self.avatar_type)
        self.main_avatar.setFixedSize(166, 166)
        hero_layout.addWidget(self.main_avatar)
        card_text = QWidget()
        card_layout = QVBoxLayout(card_text)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(7)
        card_layout.addWidget(label('✦   M E E T   N O V A', 'eyebrow'))
        card_layout.addWidget(label('Think. Ask. Create.', 'bigTitle'))
        self.state_label = label('Your assistant is standing by.', 'heroDescription')
        self.state_label.setWordWrap(True)
        card_layout.addWidget(self.state_label)
        hero_layout.addWidget(card_text, 1)
        column.addWidget(hero)

        conv_heading = QHBoxLayout()
        conv_heading.addWidget(label('CONVERSATION', 'sectionTitle'))
        conv_heading.addStretch()
        clear = button('Clear chat', 'textButton', self.clear_conversation)
        conv_heading.addWidget(clear)
        column.addLayout(conv_heading)

        chat_frame = QFrame()
        chat_frame.setObjectName('chatFrame')
        chat_box = QVBoxLayout(chat_frame)
        chat_box.setContentsMargins(5, 5, 5, 5)
        self.scroll = QScrollArea()
        self.scroll.setObjectName('chatScroll')
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        container = QWidget()
        container.setObjectName('chatBody')
        self.chat_layout = QVBoxLayout(container)
        self.chat_layout.setSpacing(16)
        self.chat_layout.setContentsMargins(17, 17, 17, 17)
        self.chat_layout.addStretch()
        self.scroll.setWidget(container)
        chat_box.addWidget(self.scroll)
        column.addWidget(chat_frame, 1)

        column.addWidget(label('QUICK ACTIONS', 'sectionTitle'))
        quick = QHBoxLayout()
        quick.setSpacing(10)
        for text, command in [
            ('⊞   Calculator', 'open calculator'),
            ('◎   Google', 'open google'),
            ('▶   YouTube', 'open youtube'),
            ('▤   System', 'system information'),
        ]:
            item = button(text, 'quickButton', lambda checked=False, c=command: self.run_command(c))
            item.setMinimumHeight(46)
            quick.addWidget(item)
        column.addLayout(quick)

        input_box = QFrame()
        input_box.setObjectName('inputBox')
        input_layout = QHBoxLayout(input_box)
        input_layout.setContentsMargins(9, 9, 9, 9)
        input_layout.setSpacing(9)
        self.entry = QLineEdit()
        self.entry.setObjectName('entry')
        self.entry.setPlaceholderText('Ask NOVA anything, or try “open Google” ...')
        self.entry.setMinimumHeight(48)
        self.entry.returnPressed.connect(self.send)
        input_layout.addWidget(self.entry, 1)
        self.mic_button = button('🎙', 'micButton', self.start_voice)
        self.mic_button.setFixedSize(49, 49)
        input_layout.addWidget(self.mic_button)
        self.send_button = button('Send  ➜', 'sendButton', self.send)
        self.send_button.setMinimumSize(96, 49)
        input_layout.addWidget(self.send_button)
        column.addWidget(input_box)
        return area

    def build_inspector(self):
        self.inspector = QFrame()
        self.inspector.setObjectName('inspector')
        self.inspector.setFixedWidth(280)
        panel = QVBoxLayout(self.inspector)
        panel.setContentsMargins(21, 27, 21, 21)
        panel.setSpacing(14)
        header = QHBoxLayout()
        header.addWidget(label('CONTROL CENTER', 'sectionTitle'))
        header.addStretch()
        header.addWidget(button('×', 'closeButton', self.hide_settings))
        panel.addLayout(header)
        panel.addWidget(label('Personalize NOVA', 'inspectorTitle'))
        desc = label('Choose your avatar, voice and conversation style.', 'inspectorHint')
        desc.setWordWrap(True)
        panel.addWidget(desc)
        panel.addSpacing(9)
        grid = QGridLayout()
        grid.setSpacing(10)
        self.avatar_buttons = {}
        for index, (kind, title) in enumerate(AVATARS.items()):
            item = button(title, 'avatarChoice', lambda checked=False, name=kind: self.choose_avatar(name))
            item.setMinimumHeight(48)
            grid.addWidget(item, index // 2, index % 2)
            self.avatar_buttons[kind] = item
        panel.addLayout(grid)
        panel.addSpacing(12)
        self.avatar_hint = label('Selected: Elastic Ring', 'selectedLabel')
        panel.addWidget(self.avatar_hint)
        panel.addWidget(label('CONVERSATION STYLE', 'sectionTitle'))
        self.personality_combo = QComboBox()
        self.personality_combo.addItem('Natural conversation', 'friendly')
        self.personality_combo.setCurrentIndex(0)
        panel.addWidget(self.personality_combo)
        panel.addWidget(label('VOICE (macOS)', 'sectionTitle'))
        self.voice_combo = QComboBox()
        choices = available_mac_voices()
        self.voice_combo.addItems(choices)
        chosen = self.profile.get_voice()
        if chosen not in choices:
            self.voice_combo.addItem(chosen + ' (not installed)')
            chosen = next((n for n in ('Samantha', 'Ava', 'Victoria') if n in choices), 'System default')
        self.voice_combo.setCurrentText(chosen)
        panel.addWidget(self.voice_combo)
        panel.addWidget(button('Preview voice  ▶', 'outlineButton', self.preview_voice))
        panel.addWidget(button('Apply Settings  ✓', 'primaryButton', self.save_avatar))
        panel.addWidget(button('Cancel', 'outlineButton', self.hide_settings))
        panel.addStretch()
        panel.addWidget(label('PRIVACY', 'navCaption'))
        hint = label('Conversations are stored locally. AI questions are sent to OpenAI when enabled.', 'privacyText')
        hint.setWordWrap(True)
        panel.addWidget(hint)
        self.inspector.hide()
        return self.inspector

    def activate(self, name):
        for key, nav in self.navs.items():
            nav.setProperty('active', key == name)
            nav.style().unpolish(nav)
            nav.style().polish(nav)

    def home(self):
        self.activate('home')
        self.hide_settings()
        self.scroll.verticalScrollBar().setValue(0)
        self.set_status('READY', 'Welcome to your workspace')

    def focus_chat(self):
        self.activate('chat')
        self.hide_settings()
        self.entry.setFocus()

    def toggle_settings(self):
        if self.inspector.isVisible():
            self.hide_settings()
        else:
            self.inspector.show()
            self.activate('settings')
            self.choose_avatar(self.avatar_type)

    def hide_settings(self):
        self.inspector.hide()
        self.activate('chat')

    def choose_avatar(self, name):
        self.pending_avatar = name
        self.avatar_hint.setText('Selected: ' + AVATARS[name])
        for key, btn in self.avatar_buttons.items():
            btn.setProperty('chosen', key == name)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def apply_avatar(self, name):
        self.avatar_type = name
        self.main_avatar.set_avatar(name)
        self.sidebar_avatar.set_avatar(name)
        self.choose_avatar(name)

    def save_avatar(self):
        self.apply_avatar(self.pending_avatar)
        self.profile.set_avatar(self.pending_avatar)
        self.profile.set_personality(self.personality_combo.currentData())
        self.profile.set_voice(self.voice_combo.currentText())
        self.hide_settings()
        self.set_status('READY', 'Appearance and voice settings saved')

    def preview_voice(self):
        self.start_speaking('Hey! How is your day going?', self.voice_combo.currentText())

    def greeting(self):
        name = self.profile.get_name()
        return (f'Hey {name}! How is your day going?' if name else 'Hey! How is your day going?')

    def set_status(self, state, description):
        self.status_pill.setText('●   ' + state)
        self.state_label.setText(description)

    def add_message(self, role, message, persist=True, sound=False):
        row = QWidget()
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        align_right = role == 'user'
        if align_right:
            line.addStretch(1)
        bubble = QFrame()
        bubble.setObjectName('userBubble' if align_right else 'aiBubble')
        bubble.setMaximumWidth(690)
        b = QVBoxLayout(bubble)
        b.setContentsMargins(17, 13, 17, 13)
        b.setSpacing(8)
        identity = label('YOU   ·   ' + datetime.now().strftime('%H:%M') if align_right
                         else '✦   NOVA   ·   ' + datetime.now().strftime('%H:%M'),
                         'userIdentity' if align_right else 'aiIdentity')
        b.addWidget(identity)
        content = label(str(message), 'bubbleText')
        content.setTextFormat(Qt.PlainText)
        content.setWordWrap(True)
        content.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse)
        b.addWidget(content)
        line.addWidget(bubble)
        if not align_right:
            line.addStretch(1)
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, row)
        if persist:
            try:
                self.memory.add(role, message)
            except Exception as exc:
                print('Local memory write error:', exc)
        QTimer.singleShot(0, lambda: self.scroll.verticalScrollBar().setValue(self.scroll.verticalScrollBar().maximum()))
        if sound and role == 'assistant':
            self.start_speaking(message)

    def send(self):
        command = self.entry.text().strip()
        if command:
            self.entry.clear()
            self.run_command(command)

    def run_command(self, command):
        command = str(command).strip()
        if not command:
            return
        if self.pending_ai:
            self.set_status('BUSY', 'Please finish the current AI response first')
            return
        self.add_message('user', command)
        try:
            answer = self.router.route(command)
        except Exception as exc:
            answer = f'Local command failed: {exc}'
        if answer is not None:
            self.add_message('assistant', answer, sound=True)
            self.set_status('READY', 'Task completed by NOVA local tools')
            return
        if is_file_creation_request(command):
            self.start_file_authoring(command)
        else:
            self.start_ai(command)

    def start_file_authoring(self, command):
        self.pending_ai = True
        self.entry.setEnabled(False)
        self.send_button.setEnabled(False)
        self.set_status('CREATING', 'NOVA is preparing your file...')
        worker = TaskWorker(perform_file_request, command, parent=self)
        worker.success.connect(self.file_result)
        worker.failed.connect(self.ai_error)
        worker.finished.connect(lambda w=worker: self.finished_worker('ai', w))
        self.workers['ai'] = worker
        worker.start()

    def file_result(self, answer):
        self.add_message('assistant', answer, sound=False)
        self.set_status('READY', 'File authoring finished')

    def start_ai(self, command):
        self.pending_ai = True
        self.entry.setEnabled(False)
        self.send_button.setEnabled(False)
        self.set_status('THINKING', 'Consulting OpenAI for a helpful response...')
        history = self.memory.get_messages()
        # Last user message was already saved above; do not send it twice.
        if history and history[-1].get('role') == 'user' and history[-1].get('content') == command:
            history = history[:-1]
        worker = TaskWorker(ask_openai, command, history, self.profile.get_name(), self.profile.get_personality(), parent=self)
        worker.success.connect(self.ai_result)
        worker.failed.connect(self.ai_error)
        worker.finished.connect(lambda w=worker: self.finished_worker('ai', w))
        self.workers['ai'] = worker
        worker.start()

    def ai_result(self, answer):
        self.add_message('assistant', answer, sound=True)
        self.set_status('READY', 'AI response delivered')

    def ai_error(self, reason):
        print('OpenAI API error:', reason)
        if 'OPENAI_API_KEY' in reason:
            msg = 'AI is not configured yet. Add your OpenAI API key to .env or your Terminal environment.'
        elif any(word in reason.lower() for word in ('401', 'authentication', 'incorrect api key')):
            msg = 'OpenAI rejected the API key. Check the key and account settings.'
        elif '429' in reason or 'quota' in reason.lower():
            msg = 'OpenAI rate limit or billing quota reached. Local tools still work.'
        elif 'no readable text' in reason.lower():
            msg = ('OpenAI returned no text. Set NOVA_AI_MODEL=gpt-4.1-mini in .env '
                   '(for example gpt-4.1-mini), then restart NOVA. Local tools still work.')
        else:
            msg = 'OpenAI could not respond right now. Check your internet connection and API access.'
        self.add_message('assistant', msg, sound=False)
        self.set_status('OFFLINE AI', 'Local commands are still available')

    def start_voice(self):
        if 'voice' in self.workers and self.workers['voice'].isRunning():
            return
        if self.pending_ai:
            return
        self.activate('voice')
        self.mic_button.setEnabled(False)
        self.set_status('LISTENING', 'Speak a command into your microphone')
        worker = TaskWorker(listen, parent=self)
        worker.success.connect(self.voice_result)
        worker.failed.connect(self.voice_error)
        worker.finished.connect(lambda w=worker: self.finished_worker('voice', w))
        self.workers['voice'] = worker
        worker.start()

    def voice_result(self, content):
        if content.strip():
            self.run_command(content.strip())
        else:
            self.add_message('assistant', 'I could not understand that. Please try again.', sound=False)
            self.set_status('READY', 'Microphone ready')

    def voice_error(self, message):
        print('Microphone error:', message)
        self.add_message('assistant', 'Voice input unavailable: ' + message, sound=False)
        self.set_status('READY', 'Text input is available')

    def start_speaking(self, message, voice_name=None):
        # Never discard an active QThread. Spoken responses are optional.
        if 'speech' in self.workers and self.workers['speech'].isRunning():
            return
        worker = TaskWorker(speak, message, voice_name or self.profile.get_voice(), parent=self)
        worker.failed.connect(lambda err: print('Speech output error:', err))
        worker.finished.connect(lambda w=worker: self.finished_worker('speech', w))
        self.workers['speech'] = worker
        worker.start()

    def finished_worker(self, kind, worker):
        if self.workers.get(kind) is worker:
            self.workers.pop(kind, None)
        if kind == 'ai':
            self.pending_ai = False
            self.entry.setEnabled(True)
            self.send_button.setEnabled(True)
            self.entry.setFocus()
        elif kind == 'voice':
            self.mic_button.setEnabled(True)
            if not self.pending_ai:
                self.activate('chat')
        worker.deleteLater()

    def clear_conversation(self):
        if self.pending_ai or any(w.isRunning() for w in self.workers.values()):
            self.set_status('BUSY', 'Finish the current operation before clearing chat')
            return
        while self.chat_layout.count() > 1:
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.memory.clear()
        self.add_message('assistant', 'Conversation cleared. What would you like to explore next?',
                         persist=False, sound=False)
        self.set_status('READY', 'New conversation started')

    def closeEvent(self, event):
        active = [w for w in self.workers.values() if w.isRunning()]
        if active:
            self.set_status('BUSY', 'Complete active voice or AI operations before closing NOVA')
            event.ignore()  # Avoid "QThread: Destroyed while thread is still running"
            return
        event.accept()


STYLESHEET = r'''
QWidget { color: #E7ECF9; font-family: "Arial", "Helvetica Neue", sans-serif; font-size: 13px; }
QMainWindow, #main { background: #070A13; }
#sidebar { background: #0C101C; border-right: 1px solid #1C2638; }
#brand { color: #FFFFFF; font-size: 25px; font-weight: 900; letter-spacing: 3px; }
#brandCaption { color: #7184A5; font-size: 9px; font-weight: 700; letter-spacing: 1.8px; }
#navCaption { color: #586A8B; font-size: 10px; font-weight: 800; letter-spacing: 2px; padding: 6px 7px; }
#navButton { border: 1px solid transparent; background: transparent; padding: 12px 13px; color: #96A6C1; text-align: left; border-radius: 11px; font-weight: 600; }
#navButton:hover { background: #17263B; color: #FFFFFF; }
#navButton[active="true"] { background: #132F4C; color: #62DDFD; border: 1px solid #245779; }
#sidebarCard { border: 1px solid #21394A; border-radius: 13px; background: #111E29; }
#greenLabel { color: #59EFC4; font-size: 11px; font-weight: 800; }
#mutedSmall { color: #66819A; font-size: 10px; letter-spacing: 1px; }
#cardSmall { color: #C5DAEB; font-size: 11px; }
#footerLabel { color: #52647C; font-size: 9px; }
#workspace { background: #070A13; }
#heroTitle { font-size: 25px; font-weight: 800; color: #F5F8FF; }
#heroSubtitle { font-size: 12px; color: #8192AF; }
#statusPill { color: #73F3D1; background: #0C282C; border: 1px solid #1A625B; border-radius: 13px; font-weight: 700; font-size: 10px; padding: 11px 15px; }
#heroCard { background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #111B34, stop:0.5 #111D38, stop:1 #162039); border: 1px solid #2A3D62; border-radius: 22px; min-height: 182px; }
#eyebrow { color: #6AE7EF; font-size: 10px; font-weight: 800; letter-spacing: 2px; }
#bigTitle { color: #FFFFFF; font-size: 29px; font-weight: 800; }
#heroDescription { color: #A9BDDD; font-size: 12px; }
#sectionTitle { color: #8D9CB9; font-size: 10px; font-weight: 800; letter-spacing: 1.7px; }
#textButton { color: #72CFFE; background: transparent; border: none; padding: 5px; font-size: 11px; }
#textButton:hover { color: #FFFFFF; }
QComboBox { background: #141D30; color: #F7E9FC; border: 1px solid #324263; border-radius: 9px; padding: 9px; min-height: 20px; }
QComboBox QAbstractItemView { background: #141D30; color: white; selection-background-color: #704A9E; }
#chatFrame { background: #0D1322; border: 1px solid #263148; border-radius: 17px; }
#chatScroll, #chatBody { background: #0D1322; border: none; }
QScrollBar:vertical { border: none; background: #11192A; width: 7px; }
QScrollBar::handle:vertical { background: #2C4965; border-radius: 3px; min-height: 35px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
#aiBubble { background: #15223A; border: 1px solid #293D5F; border-radius: 15px; }
#userBubble { background: #18334A; border: 1px solid #2A6375; border-radius: 15px; }
#aiIdentity { font-size: 10px; font-weight: 800; color: #5DE4D9; letter-spacing: 0.5px; }
#userIdentity { font-size: 10px; font-weight: 800; color: #8EB5FF; letter-spacing: 0.5px; }
#bubbleText { color: #E7F0FC; font-size: 13px; line-height: 1.4; }
#quickButton { color: #C8D8EB; background: #111C2E; border: 1px solid #293A55; border-radius: 11px; font-weight: 700; padding: 9px; }
#quickButton:hover { background: #1A3050; border-color: #3F88AF; color: #FFFFFF; }
#inputBox { background: #101827; border: 1px solid #273950; border-radius: 15px; }
#entry { background: transparent; border: none; color: #F7FCFF; font-size: 13px; padding: 0px 9px; }
#micButton { background: #1B2D42; border: 1px solid #36506A; border-radius: 11px; font-size: 20px; }
#micButton:hover { background: #254A65; }
#sendButton, #primaryButton { color: #FFFFFF; background: #267CB3; border: 1px solid #3799CF; border-radius: 11px; font-weight: 800; }
#sendButton:hover, #primaryButton:hover { background: #3499CD; }
#sendButton:disabled { background: #344558; color: #92A0B1; }
#inspector { background: #0B111E; border-left: 1px solid #233149; }
#inspectorTitle { font-size: 19px; font-weight: 800; color: #FFFFFF; }
#inspectorHint, #privacyText { color: #899BB5; font-size: 11px; }
#closeButton { background: #192337; color: #B5C4DF; border: none; border-radius: 8px; min-width: 29px; min-height: 29px; font-size: 19px; }
#avatarChoice { background: #142036; border: 1px solid #30435F; border-radius: 10px; color: #C4D3EB; padding: 9px; font-size: 10px; font-weight: 700; }
#avatarChoice:hover { border-color: #38A6D2; }
#avatarChoice[chosen="true"] { background: #173E55; border: 2px solid #48CFF3; color: #FFFFFF; }
#selectedLabel { color: #6DDEEE; font-size: 11px; font-weight: 700; }
#primaryButton, #outlineButton { min-height: 44px; }
#outlineButton { background: transparent; border: 1px solid #30425B; border-radius: 10px; color: #AABCD4; }
#outlineButton:hover { background: #172236; }
'''


def main():
    app = QApplication(sys.argv)
    app.setApplicationName('NOVA AI Studio')
    app.setFont(QFont('Arial', 10))
    win = NovaWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()

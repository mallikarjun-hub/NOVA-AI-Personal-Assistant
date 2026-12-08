"""Optional microphone capture and local text-to-speech."""
import subprocess
import sys


def listen():
    try:
        import speech_recognition as sr
    except ImportError as exc:
        raise RuntimeError('Voice support not installed. Install requirements-voice.txt.') from exc
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        audio = recognizer.listen(source, timeout=6, phrase_time_limit=8)
    try:
        return recognizer.recognize_google(audio)
    except sr.UnknownValueError:
        return ''
    except sr.RequestError as exc:
        raise RuntimeError(f'Speech recognition service is unavailable: {exc}') from exc


def available_mac_voices():
    """Discover installed macOS voices, without depending on a single name."""
    if sys.platform != 'darwin':
        return ['System default']
    try:
        result = subprocess.run(['say', '-v', '?'], capture_output=True, text=True, timeout=5, check=True)
        names = [line.split('#', 1)[0].strip().split()[0] for line in result.stdout.splitlines() if line.strip()]
        # Prioritize commonly available female-sounding macOS voices.
        favorites = ['Samantha', 'Ava', 'Victoria', 'Karen', 'Moira', 'Tessa', 'Zosia', 'Serena']
        preferred = [v for v in favorites if v in names]
        rest = sorted(set(names) - set(preferred))
        return ['System default'] + preferred + rest
    except (OSError, subprocess.SubprocessError):
        return ['System default']


def speak(text, voice='Samantha'):
    """Speak a NOVA answer locally. A voice name is a preference, never a guarantee."""
    text = str(text)[:700]
    if sys.platform == 'darwin':
        installed = available_mac_voices()
        selected = voice if voice in installed else next((v for v in ('Samantha', 'Ava', 'Victoria', 'Karen', 'Moira') if v in installed), 'System default')
        command = ['say']
        if selected != 'System default':
            command += ['-v', selected]
        # Slightly relaxed pace for warm conversation.
        command += ['-r', '165', text]
        subprocess.run(command, check=False, timeout=45)
        return
    try:
        import pyttsx3
    except ImportError:
        return
    engine = pyttsx3.init()
    if voice != 'System default':
        for candidate in engine.getProperty('voices'):
            if voice.lower() in (candidate.name or '').lower():
                engine.setProperty('voice', candidate.id)
                break
    engine.setProperty('rate', 165)
    engine.say(text)
    engine.runAndWait()

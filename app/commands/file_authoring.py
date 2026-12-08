"""Safe workspace-only file authoring. No shell execution, no overwrite."""
from pathlib import Path
import re
import subprocess
import sys

ALLOWED_SUFFIXES = {'.py','.txt','.md','.html','.htm','.css','.js','.mjs','.jsx','.ts',
 '.tsx','.json','.csv','.xml','.yaml','.yml','.toml','.ini','.sql','.java','.c','.h',
 '.cpp','.hpp','.cs','.go','.rs','.rb','.php','.sh','.bat','.ps1','.swift','.kt',
 '.r','.ipynb','.svg','.tex','.log','.gitignore'}
WORKSPACE = Path.home() / 'Documents' / 'NOVA_Generated_Code'


def is_file_creation_request(text):
    """Only invoke the AI author when the user explicitly asks to create/write a file."""
    s = str(text).lower()
    action = bool(re.search(r'\b(create|write|make|generate|build|save|prepare)\b', s))
    file_signal = bool(re.search(r'\b(file|script|program|code|webpage|website|html page|document)\b', s)
                       or re.search(r'\b[\w-]+\.(?:py|txt|md|html|css|js|json|java|cpp|c|csv|sql|xml|yaml|yml|ts|tsx|jsx|sh|swift|go|rs)\b', s))
    return action and file_signal


def create_text_file(data):
    """Write a newly generated text file into a fixed workspace; never overwrite."""
    filename = str(data.get('filename','')).strip()
    content = data.get('content','')
    if not isinstance(content,str) or not content.strip():
        return 'No file was created because the generated content was empty.'
    if len(content.encode('utf-8')) > 90000:
        return 'No file was created because the generated content is too large.'
    if not filename or filename != Path(filename).name or '/' in filename or '\\' in filename or filename in ('.','..'):
        return 'No file was created: unsafe filename.'
    if filename.startswith('.') and filename != '.gitignore':
        return 'No file was created: hidden filenames are not supported.'
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}', filename) and filename != '.gitignore':
        return 'No file was created: filename must contain letters, digits, underscores, periods or hyphens.'
    if Path(filename).suffix.lower() not in ALLOWED_SUFFIXES and filename != '.gitignore':
        return 'This version creates text/code files only (such as .py, .html, .java, .cpp, .txt and .md), not binary files.'
    try:
        WORKSPACE.mkdir(parents=True, exist_ok=True)
        destination = WORKSPACE / filename
        with destination.open('x', encoding='utf-8') as file:
            file.write(content)
    except FileExistsError:
        return f'The file already exists and was NOT overwritten: {destination}. Choose a different filename.'
    except OSError as exc:
        return f'Could not create the file: {exc}'
    summary = str(data.get('summary','Created your file.'))[:300]
    note = f'{summary}\nSaved: {destination}\nThe generated code has NOT been executed.'
    if data.get('open_vscode'):
        if sys.platform == 'darwin':
            try:
                run = subprocess.run(['open','-a','Visual Studio Code',str(destination)],
                    capture_output=True,text=True,timeout=10)
                note += ('\nOpened in VS Code.' if run.returncode == 0 else
                         '\nFile saved; could not launch VS Code: '+run.stderr.strip()[:180])
            except (OSError,subprocess.TimeoutExpired) as exc:
                note += f'\nFile saved; VS Code launch error: {exc}'
        else:
            note += '\nThe VS Code launcher is currently configured for macOS.'
    return note


def perform_file_request(request):
    """Called within UI worker thread."""
    from app.ai.openai_assistant import author_text_file
    return create_text_file(author_text_file(request))

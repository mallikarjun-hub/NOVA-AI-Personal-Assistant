"""NOVA conversational AI and narrowly scoped text-file authoring."""
import json
import os
import re

SYSTEM = """You are NOVA, a friendly, warm desktop assistant and conversation companion.
Talk naturally like a helpful friend while staying accurate. Respond to greetings naturally.
Answer questions, help with coding, study topics, planning and everyday conversations.
Use recent dialogue to understand follow-ups. Be concise for casual chat, detailed when requested.
Never pretend to have opened an app, written a file, searched the web, or run code.
Your real desktop actions are performed by separate trusted Python functions.
Never claim you have access to local files or live current events unless a tool has supplied them.
The project uses Python, PySide6, OpenAI API, local JSON conversation history and an animated avatar.
"""


def _client():
    from openai import OpenAI
    if not os.getenv('OPENAI_API_KEY', '').strip():
        raise RuntimeError('OPENAI_API_KEY is not set. Add a valid API key in .env.')
    return OpenAI(timeout=40.0, max_retries=1)


def _call(instructions, messages, max_tokens=2400, **kwargs):
    client = _client()
    model = os.getenv('NOVA_AI_MODEL', 'gpt-4.1-mini')
    result = client.responses.create(model=model, instructions=instructions,
        input=messages, max_output_tokens=max_tokens, store=False, **kwargs)
    answer = (result.output_text or '').strip()
    if not answer:
        detail = getattr(result, 'incomplete_details', None)
        raise RuntimeError(f'OpenAI returned empty output (model={model}, status={getattr(result, "status", "unknown")}, detail={detail}). Try NOVA_AI_MODEL=gpt-4.1-mini.')
    return answer


def ask_openai(message, context=None, user_name='', personality='friendly'):
    history = []
    for item in (context or [])[-14:]:
        if item.get('role') in ('user', 'assistant') and item.get('content'):
            history.append({'role': item['role'], 'content': str(item['content'])[:2200]})
    instruction = SYSTEM + (f'\nThe user prefers to be called {user_name} when natural.' if user_name else '')
    instruction += """
Be a relaxed, genuine conversational assistant. For short greetings, respond briefly
and naturally (for example: 'Hey! How's it going?'). Do not use romantic pet names,
flirting, love hearts, or a fixed marketing-style introduction. Do not call yourself
a girlfriend or make relationship claims. Be helpful and friendly, like someone easy
to talk to. Answer ordinary questions directly and help with supported desktop tasks.
"""
    return _call(instruction, history + [{'role': 'user', 'content': message}], max_tokens=1800)


FILE_SCHEMA = {
    'type':'object', 'properties':{
        'filename': {'type':'string'},
        'content': {'type':'string'},
        'summary': {'type':'string'},
        'open_vscode': {'type':'boolean'},
    }, 'required':['filename','content','summary','open_vscode'], 'additionalProperties':False,
}


def author_text_file(request):
    """Generate a text-based file draft; never executes generated code."""
    instruction = """You are NOVA's file-writing assistant. The user explicitly requested a new file.
Return a JSON object matching the schema. Write the COMPLETE requested text or source code
in `content` and choose a concise filename with extension. If the user supplied a filename,
use exactly that filename (without directory traversal). If user asks for a Python program,
produce runnable Python with reasonable input handling. Never include markdown fences in content.
Write useful content, not placeholders. If they ask to open Visual Studio Code set open_vscode true.
Do not include shell commands for execution. Do not request sensitive credentials.
Only one text-based file can be made per call. No binary formats (.pdf, .docx, images, .exe).
Keep files modest in size; no more than 10,000 characters."""
    output = _call(instruction, [{'role':'user','content':request}], max_tokens=6000,
        text={'format':{'type':'json_schema','name':'file_draft','strict':True,'schema':FILE_SCHEMA}})
    data = json.loads(output)
    if not isinstance(data,dict): raise ValueError('Invalid file draft')
    return data

"""
Listen to the voiceover with another model: transcribe every vo/NN.mp3 and compare
with the script. Catches audio tags read aloud, skipped/garbled words, wrong language.

  python3 stt_check.py script.json [--model openai/gpt-audio-mini]

Prints a similarity score per line and flags anything below 0.85. Similarity ignores
case and punctuation; small differences (ё/е, a dropped «А» at the start) are normal
transcription noise — re-synthesize only lines that are clearly wrong.
"""
import base64
import difflib
import json
import re
import sys
import urllib.request

from tts import api_key


# Transcribers write numbers as digits ("120,000"), scripts often spell them out. Number words
# and digit tokens are dropped from both sides before comparing (English + Russian lists).
NUMBER_WORDS = set("""
zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen
eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion and
ноль один одна два две три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать
четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать двадцать тридцать сорок пятьдесят
шестьдесят семьдесят восемьдесят девяносто сто двести триста четыреста пятьсот шестьсот семьсот восемьсот
девятьсот тысяча тысячи тысяч миллион миллиона миллионов
""".split())


def norm(s):
    s = re.sub(r'\[[^\]]*\]', ' ', s.lower()).replace('ё', 'е')
    words = re.sub(r'[^\w\s-]', ' ', s.replace(',', '')).replace('-', ' ').split()
    return ' '.join(w for w in words if not re.search(r'\d', w) and w not in NUMBER_WORDS)


def transcribe(path, model):
    b64 = base64.b64encode(open(path, 'rb').read()).decode()
    body = {'model': model, 'messages': [{'role': 'user', 'content': [
        {'type': 'text', 'text': 'Transcribe this audio verbatim, in its original language. Output only the transcript.'},
        {'type': 'input_audio', 'input_audio': {'data': b64, 'format': 'mp3'}}]}]}
    req = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', data=json.dumps(body).encode(),
                                 headers={'Authorization': f'Bearer {api_key()}', 'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=180))['choices'][0]['message']['content'].strip()


def main():
    cfg = json.load(open(sys.argv[1]))
    model = sys.argv[sys.argv.index('--model') + 1] if '--model' in sys.argv else 'openai/gpt-audio-mini'
    bad = 0
    for i, ln in enumerate(cfg['lines']):
        heard = transcribe(f'vo/{i:02d}.mp3', model)
        sim = difflib.SequenceMatcher(None, norm(ln['text']), norm(heard)).ratio()
        mark = '✓' if sim >= 0.85 else '✗'
        bad += sim < 0.85
        print(f'{mark} {i:02d} {sim:.2f} | {heard}')
    print('all lines sound right' if not bad else f'{bad} line(s) to re-synthesize (delete vo/NN.mp3 and rerun tts.py)')


if __name__ == '__main__':
    main()

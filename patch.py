"""Mutants of the fix: the same file with one part changed. Any other name leaves the file alone."""
import sys

PATH = 'src/crawlee/statistics/_error_tracker.py'
SWAPS = {
    'm-noint': (' and isinstance(error.errno, int)', ''),
    'm-nonone': (' and error.strerror is not None', ''),
    'm-nonumber': ("f'[Errno {error.errno}] {error.strerror}'", 'error.strerror'),
    'm-str': ("f'[Errno {error.errno}] {error.strerror}'", 'str(error)'),
    'm-unicode': ('UnicodeDecodeError | UnicodeEncodeError | UnicodeTranslateError', 'UnicodeError'),
    'm-nodec': ('UnicodeDecodeError | ', ''),
    'm-noenc': ('UnicodeEncodeError | ', ''),
    'm-notrans': (' | UnicodeTranslateError', ''),
}
if sys.argv[1] in SWAPS:
    old, new = SWAPS[sys.argv[1]]
    text = open(PATH, encoding='utf-8').read()
    assert text.count(old) == 1, old
    open(PATH, 'w', encoding='utf-8', newline='\n').write(text.replace(old, new))
if sys.argv[1] == 'm-master':  # the production file as on master
    text = open(PATH, encoding='utf-8').read()
    start, last = text.index('            if isinstance(error, OSError)'), 'error_content = error.__context__ or str(error)\n'
    text = (text[:start] + '            error_content = error.args[0] if error.args else error.__context__\n'
            + text[text.index(last) + len(last):])
    open(PATH, 'w', encoding='utf-8', newline='\n').write(text)

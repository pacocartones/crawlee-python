"""Variants of the fix: the same file with one condition changed. Any other name leaves the file alone."""
import sys

PATH = 'src/crawlee/statistics/_error_tracker.py'
text = open(PATH, encoding='utf-8').read()


def swap(old, new):
    global text
    assert text.count(old) == 1, old
    text = text.replace(old, new)


if sys.argv[1] == 'textargs':
    swap('isinstance(error.errno, int):', 'isinstance(error.errno, int) and not isinstance(next(iter(error.args), None), str):')
    swap('UnicodeTranslateError):', 'UnicodeTranslateError) and len(error.args) != 1:')
elif sys.argv[1] == 'number':
    swap('error_content = error.strerror', "error_content = f'[Errno {error.errno}] {error.strerror}'")
open(PATH, 'w', encoding='utf-8', newline='\n').write(text)

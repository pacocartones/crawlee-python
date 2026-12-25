"""Twenty requests per case through a real crawler: how many groups, and what the first one says."""
import asyncio
import json
import logging
import re
import socket
import subprocess
import urllib.error

from pydantic import BaseModel

from crawlee.crawlers import BasicCrawler
from crawlee.errors import SessionError

try:
    from crawlee.storage_backends import MemoryStorageBackend
    STORAGE = {'storage_backend': MemoryStorageBackend()}
except ImportError:
    from crawlee.storage_clients import MemoryStorageClient
    STORAGE = {'storage_client': MemoryStorageClient()}

TITLES = [
    'Blue shirt', 'Red wool socks for the winter, pack of three', 'Mug', 'Garden chair with a soft green cushion',
    'Desk lamp', 'The complete guide to bread', 'Notebook, A5, ruled', 'Bike', 'Rain coat for children, yellow',
    'Tea', 'Wooden spoon set of five', 'Phone case', 'Black leather belt 110 cm', 'Chess board and pieces',
    'Candle', 'Large cotton towel', 'Running shoes for men, size 44, grey', 'Bag', 'Water bottle 1 l', 'Soft pillow',
]


class Product(BaseModel):
    price: float
    name: str


held = socket.socket()
held.bind(('127.0.0.1', 0))
PORT = held.getsockname()[1]


async def file_by_id(n): open(f'data_{n}.json')
async def file_by_title(n): open(f'/tmp/none/{TITLES[n]}.json')
async def name_too_long(n): open('/tmp/' + f'{TITLES[n]} ' * 40)
async def connect(n): await asyncio.open_connection('127.0.0.1', PORT)
async def connect_hosts(n): await asyncio.open_connection(f'127.0.0.{n + 1}', PORT)
async def connect_blocking(n): socket.create_connection(('127.0.0.1', PORT))
async def dns(n): socket.getaddrinfo(f'no-such-host-{n}.invalid', 80)
async def os_text_only(n): raise OSError('Proxy closed the connection')
async def decode(n): (b'caf\xe9' + [b'', b' au lait', b'\xff'][n % 3]).decode('utf-8')
async def decode_far(n): (b'a' * n + b'\xff').decode('utf-8')
async def encode(n): ('a' * n + ['\xe9', '\xe9\xe8'][n % 2]).encode('ascii')
async def model(n): Product.model_validate([{'price': 'sold out', 'name': 'x'}, {'price': 1}, {}][n % 3])
async def model_in_except(n):
    try:
        {}['price']
    except KeyError:
        Product.model_validate({})
async def http_error(n): raise urllib.error.HTTPError(f'https://x.test/{n}', 404, 'Not Found', None, None)
async def http_error_in_except(n):
    try:
        {}['price']
    except KeyError:
        raise urllib.error.HTTPError('https://x.test/', 404, 'Not Found', None, None)
async def url_error(n): raise urllib.error.URLError(ConnectionRefusedError(111, 'Connection refused'))
async def code_and_url(n): raise RuntimeError(404, f'https://x.test/item/{n}')
async def code_and_text(n): raise RuntimeError(2003, "Can't connect to MySQL server on 'db'")
async def code_and_duplicate(n): raise RuntimeError(1062, f"Duplicate entry '{TITLES[n]}' for key 'title'")
async def code_and_page(n): raise RuntimeError(500, f'<html><h1>{TITLES[n]}</h1><p>' + 'x y ' * n)
async def state_and_text(n): raise RuntimeError('23000', '[23000] Duplicate key')
async def command(n): subprocess.run(['false', TITLES[n]], check=True)
async def command_split(n): subprocess.run(['false', *TITLES[n].split()], check=True)
async def command_timeout(n): subprocess.run(['sleep', '5'], timeout=0.01)
async def plain(n): raise ValueError('Price not found')
async def plain_title(n): raise ValueError(f'No price for {TITLES[n]}')
async def key(n): {}['price']
async def int_key(n): {}[7]
async def not_json(n): json.loads('<html>')
async def bare(n): raise ValueError
async def none_arg(n): raise ValueError(None)
async def zero(n): raise ValueError(0)
async def empty_text(n): raise ValueError('')
async def bare_from(n):
    try:
        {}['price']
    except KeyError as e:
        raise ValueError from e
async def session(n): raise SessionError('Blocked by the site')
async def session_bare(n): raise SessionError
async def group(n): raise ExceptionGroup('Two failed', [ValueError('a'), ValueError('b')])


CASES = [
    file_by_id, file_by_title, name_too_long, connect, connect_hosts, connect_blocking, dns, os_text_only, decode,
    decode_far, encode, model, model_in_except, http_error, http_error_in_except, url_error, code_and_url,
    code_and_text, code_and_duplicate, code_and_page, state_and_text, command, command_split, command_timeout, plain,
    plain_title, key, int_key, not_json, bare, none_arg, zero, empty_text, bare_from, session, session_bare, group,
]


# --- respuestas-35: who puts what in an OSError, and a text with something after it ---
import gzip
import inspect
import os
import shutil
import smtplib
import ssl
import tempfile

TMP = tempfile.mkdtemp()


def url(n): return f'https://shop-{n}.test/item/{n * 7}'


class PassesBoth(ConnectionError):
    def __init__(self, message, url):
        super().__init__(message, url)


class KeepsUrl(ConnectionError):
    def __init__(self, message, url):
        super().__init__(message)
        self.url = url


class NoSuper(ConnectionError):
    def __init__(self, message, url):
        self.message, self.url = message, url


class SetsTextErrno(OSError):
    def __init__(self, message, url):
        super().__init__(message)
        self.errno, self.strerror = 'E_UPSTREAM', url


class SetsBoth(OSError):
    def __init__(self, message, code):
        super().__init__(message)
        self.errno, self.strerror = code, message


class SetsStrerrorOnly(OSError):
    def __init__(self, url):
        super().__init__(url)
        self.strerror = 'Upstream API is down'


class KeywordOnly(Exception):
    def __init__(self, *, url):
        self.url = url

    def __str__(self):
        return f'No answer from {self.url}'


class KeywordShort(KeywordOnly):
    def __str__(self):
        return f'Failed: {self.url}'


class DecodeWithFile(UnicodeDecodeError):
    def __init__(self, file, *args):
        super().__init__(*args)
        self.file = file


# Text first
async def text_url(n): raise ConnectionError('Upstream API is down', url(n))
async def text_url_timeout(n): raise TimeoutError('Upstream API is down', url(n))
async def text_title(n): raise OSError('Price list is missing', TITLES[n])
async def text_url_file(n): raise OSError('Download failed', url(n), f'data_{n}.json')
async def text_code(n): raise OSError('Upstream API is down', 500 + n)
async def text_same_url(n): raise ConnectionError('Upstream API is down', 'https://api.test/')
async def word_code_text(n): raise OSError('E_CONN', 'Upstream API is down')
async def object_url(n): raise ConnectionError(ValueError('bad reply'), url(n))
async def tuple_first(n): raise OSError(('a', 1), url(n))
async def empty_url(n): raise OSError('', url(n))
# Number first, not a message after it
async def number_url(n): raise OSError(404, url(n))
async def number_number(n): raise OSError(404, n)
async def number_empty(n): raise OSError(5, '')
async def none_text(n): raise OSError(None, 'No route to the API')
async def none_url(n): raise OSError(None, url(n))
async def bool_url(n): raise OSError(True, url(n))
async def number_text_url(n): raise OSError(404, f'Not Found: {url(n)}')
async def number_long_text_url(n): raise OSError(404, f'The item page was not found: {url(n)}')
async def number_text(n): raise OSError(503, 'Upstream API is down')
async def unicode_word_url(n): raise UnicodeError('Unreadable', url(n))
async def keyword_short(n): raise KeywordShort(url=url(n))
async def unicode_url_full(n): raise UnicodeError('Page is not text', url(n))
# One argument, none
async def os_number_only(n): raise OSError(5)
async def os_bare(n): raise OSError
async def os_none(n): raise OSError(None)
async def timeout_asyncio(n):
    async with asyncio.timeout(0.001): await asyncio.sleep(5)
async def timeout_socket(n):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(('127.0.0.1', 0)); s.settimeout(0.001); s.recv(1)
# From the system
async def rename_two_names(n): os.rename(f'/tmp/none/{TITLES[n]}', f'/tmp/other/{url(n)[8:]}')
async def link_two_names(n): os.symlink('/tmp', TMP)
async def directory(n): open('/tmp')
async def tls_handshake(n):
    incoming = ssl.MemoryBIO(); incoming.write(b'HTTP/1.1 400 Bad Request\r\n\r\n' * 5)
    ssl.create_default_context().wrap_bio(incoming, ssl.MemoryBIO(), server_hostname='x.test').do_handshake()
async def connect_name(n): await asyncio.open_connection('localhost', PORT)
async def copytree(n):
    src = tempfile.mkdtemp(); os.symlink(f'/tmp/none/{n}', f'{src}/link'); shutil.copytree(src, tempfile.mkdtemp() + '/x')
async def bad_gzip(n): gzip.decompress(b'<html>')
async def smtp(n): raise smtplib.SMTPResponseException(550, f'Mailbox {n} unavailable')
# Libraries
async def l_requests_refused(n):
    import requests
    requests.get(f'http://127.0.0.1:{PORT}/{n}', timeout=5)
async def l_requests_status(n):
    import requests
    r = requests.Response(); r.status_code, r.url, r.reason = 404, url(n), 'Not Found'; r.raise_for_status()
async def l_requests_json(n):
    import requests
    r = requests.Response(); r._content, r.status_code = b'<html>', 200; r.json()
async def l_requests_text_url(n):
    import requests
    raise requests.ConnectionError('Upstream API is down', url(n))
async def l_curl(n):
    from curl_cffi.requests import AsyncSession
    async with AsyncSession() as s: await s.get(f'http://127.0.0.1:{PORT}/{n}')
async def l_curl_http(n):
    from curl_cffi.requests import Response
    r = Response(); r.status_code, r.reason, r.ok, r.url = 404, 'Not Found', False, url(n); r.raise_for_status()
async def l_aiohttp_refused(n):
    import aiohttp
    async with aiohttp.ClientSession() as s: await s.get(f'http://127.0.0.1:{PORT}/{n}')
async def l_aiohttp_dns(n):
    import aiohttp
    async with aiohttp.ClientSession() as s: await s.get(f'http://no-such-host-{n}.invalid/')
async def l_aiohttp_disconnected(n):
    import aiohttp
    raise aiohttp.ServerDisconnectedError
async def l_paramiko(n):
    from paramiko.ssh_exception import NoValidConnectionsError
    raise NoValidConnectionsError({(f'10.0.0.{n}', 22): ConnectionRefusedError(111, 'Connection refused')})
async def l_urllib3(n):
    import urllib3
    urllib3.PoolManager(retries=False).request('GET', f'http://127.0.0.1:{PORT}/{n}')
# Subclasses that set the attributes
async def sub_passes_both(n): raise PassesBoth('Upstream API is down', url(n))
async def sub_keeps_url(n): raise KeepsUrl('Upstream API is down', url(n))
async def sub_no_super(n): raise NoSuper('Upstream API is down', url(n))
async def sub_text_errno(n): raise SetsTextErrno('Upstream API is down', url(n))
async def sub_sets_both(n): raise SetsBoth('Upstream API is down', 503)
async def sub_strerror_only(n): raise SetsStrerrorOnly(url(n))
# Unicode
async def unicode_text(n): raise UnicodeError('Page is not text')
async def unicode_text_url(n): raise UnicodeError('Page is not text', url(n))
async def unicode_bare(n): raise UnicodeError
async def unicode_bare_from(n):
    try:
        {}['price']
    except KeyError as e:
        raise UnicodeError from e
async def unicode_translate(n): raise UnicodeTranslateError('caf\xe9', 3, 4, 'no such character')
async def unicode_idna(n): ('a.' + '.' * (n + 1) + 'b').encode('idna')
async def unicode_subclass(n):
    try:
        b'\xff'.decode()
    except UnicodeDecodeError as e:
        raise DecodeWithFile(url(n), *e.args) from None
# No arguments, or the full message
async def keyword_only(n): raise KeywordOnly(url=url(n))
async def model_full(n): Product.model_validate({'price': url(n), 'name': 'x'})
async def model_same_full(n): Product.model_validate({'price': 'sold out', 'name': 'x'})
async def text_url_full(n): raise ConnectionError('Upstream API is down', url(n))


CASES += [v for k, v in list(globals().items()) if inspect.iscoroutinefunction(v) and k != 'main' and v not in CASES]


async def main():
    logging.disable(logging.CRITICAL)
    for act in CASES:
        crawler = BasicCrawler(**STORAGE, max_request_retries=0)
        crawler.statistics.error_tracker.show_full_message = act.__name__.endswith('_full')

        @crawler.router.default_handler
        async def handler(context, act=act):
            await act(int(context.request.url.rsplit('/', 1)[1]))

        final = await crawler.run([f'https://example.com/{act.__name__}/{n}' for n in range(20)])
        tracker = crawler.statistics.error_tracker
        shown, count = tracker.get_most_common_errors(1)[0]
        shown = re.sub(r'^[\w.<>]*:\d+:', '', shown).replace(str(PORT), 'PORT')
        failed = getattr(final, 'requests_failed', None)
        print(f'{act.__name__}\t{tracker.total} errors, {failed} failed, {tracker.unique_error_count} groups; '
              f'largest {count}: {shown[:170]!r}')


asyncio.run(main())

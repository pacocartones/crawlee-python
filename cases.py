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


async def main():
    logging.disable(logging.CRITICAL)
    for act in CASES:
        crawler = BasicCrawler(**STORAGE, max_request_retries=0)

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

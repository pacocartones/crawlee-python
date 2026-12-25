"""Twenty requests per case through a real crawler: how many groups, and what the first two say."""
import asyncio
import enum
import inspect
import logging
import re
import socket
import ssl
import xml.etree.ElementTree as ET

from crawlee.crawlers import BasicCrawler

try:
    from crawlee.storage_backends import MemoryStorageBackend
    STORAGE = {'storage_backend': MemoryStorageBackend()}
except ImportError:
    from crawlee.storage_clients import MemoryStorageClient
    STORAGE = {'storage_client': MemoryStorageClient()}

held = socket.socket()
held.bind(('127.0.0.1', 0))
PORT = held.getsockname()[1]


def url(n): return f'https://shop-{n}.test/item/{n * 7}'


class Code(enum.IntEnum):
    DOWN = 503


class NoTruth:
    def __bool__(self): raise ValueError('no truth value')


class KeywordShort(Exception):
    def __init__(self, *, url): self.url = url
    def __str__(self): return f'Failed: {self.url}'


# Controls: the answer is known from earlier runs
async def control_text_url(n): raise ConnectionError('Upstream API is down', url(n))
async def control_number_url(n): raise OSError(404, url(n))
async def control_keyword_short(n): raise KeywordShort(url=url(n))
async def control_refused(n): socket.create_connection(('127.0.0.1', PORT))
# Two system errors from one line
async def net_down_unreachable(n): raise OSError(*[(100, 'Network is down'), (101, 'Network is unreachable')][n % 2])
async def asyncio_two_numbers(n): raise OSError([101, 113][n % 2], "Connect call failed ('192.0.2.1', 443)")
async def tls_host_mismatch(n):
    raise ssl.SSLCertVerificationError(1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname '
                                       f"mismatch, certificate is not valid for 'shop-{n}.test'. (_ssl.c:1087)")
# Arguments replaced after the raise
async def args_replaced_os(n):
    try:
        socket.create_connection(('127.0.0.1', PORT))
    except OSError as e:
        e.args = (f'Price service: {e}',)
        raise
async def args_emptied_os(n):
    try:
        socket.create_connection(('127.0.0.1', PORT))
    except OSError as e:
        e.args = ()
        raise
async def args_replaced_unicode(n):
    try:
        b'\xff'.decode()
    except UnicodeDecodeError as e:
        e.args = ('Price page has a bad charset',)
        raise
async def note_os(n):
    try:
        socket.create_connection(('127.0.0.1', PORT))
    except OSError as e:
        e.add_note('Price service')
        raise
# Other first arguments
async def enum_text(n): raise OSError(Code.DOWN, 'Upstream API is down')
async def enum_url(n): raise OSError(Code.DOWN, url(n))
async def text_no_truth(n): raise OSError('Upstream API is down', NoTruth())
async def number_no_truth(n): raise OSError(5, NoTruth())
async def number_exception(n): raise OSError(5, ValueError('bad reply'))
async def number_bytes(n): raise OSError(5, b'bad reply')
async def text_code_text(n): raise OSError('http error', 404, 'Not Found')
async def digits_url(n): raise OSError('404', url(n))
# No arguments; two lengths
async def bare_syntax(n): raise SyntaxError
async def bare_parse(n): raise ET.ParseError
async def decode_two_lengths(n): [b'a\xe9b', b'a\xe2\x82b'][n % 2].decode('utf-8')
# Libraries
async def l_httpx_refused(n):
    import httpx
    async with httpx.AsyncClient() as c: await c.get(f'http://127.0.0.1:{PORT}/{n}')
async def l_impit_refused(n):
    import impit
    async with impit.AsyncClient() as c: await c.get(f'http://127.0.0.1:{PORT}/{n}')
async def l_playwright(n):
    from playwright.async_api import Error
    raise Error(f'net::ERR_CONNECTION_REFUSED at {url(n)}')
async def l_curl_error(n):
    from curl_cffi import CurlError
    raise CurlError('Failed to perform', 7)
async def l_aiohttp_two_families(n):
    import aiohttp
    async with aiohttp.ClientSession() as s: await s.get(f'http://localhost:{PORT}/{n}')
async def l_aiohttp_certificate(n):
    import aiohttp
    from aiohttp.client_reqrep import ConnectionKey
    key = ConnectionKey(f'shop-{n}.test', 443, True, True, None, None, None)
    raise aiohttp.ClientConnectorCertificateError(key, ssl.SSLCertVerificationError(1, 'certificate verify failed'))
async def l_aiohttp_timeout(n):
    import aiohttp
    raise aiohttp.ServerTimeoutError(f'Connection timeout to host {url(n)}')


CASES = [v for v in list(globals().values()) if inspect.iscoroutinefunction(v)]


async def main():
    logging.disable(logging.CRITICAL)
    for act in CASES:
        crawler = BasicCrawler(**STORAGE, max_request_retries=0)

        @crawler.router.default_handler
        async def handler(context, act=act):
            await act(int(context.request.url.rsplit('/', 1)[1]))

        try:
            await crawler.run([f'https://example.com/{act.__name__}/{n}' for n in range(20)])
        except Exception as e:
            print(f'{act.__name__}\tRUN ENDED: {type(e).__name__}: {e}')
            continue
        tracker = crawler.statistics.error_tracker
        shown = [f'{c}x ' + repr(re.sub(r'^[^:]*:[0-9]+:', '', s).replace(str(PORT), 'PORT')[:130])
                 for s, c in tracker.get_most_common_errors(2)]
        print(f'{act.__name__}\t{tracker.total} errors, {tracker.unique_error_count} groups: ' + ' | '.join(shown))


asyncio.run(main())

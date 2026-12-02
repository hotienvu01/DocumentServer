#!/usr/bin/env python3
"""Use polling when the outer proxy cannot forward WebSocket frames."""
import gzip
from pathlib import Path

MARKER = '// AI Assistant deployment: polling-only Office transport.\n'
FIRST = 'transports:["websocket","polling"]'
FALLBACK = 'transports=["polling","websocket"]'


def rewrite(source):
    if source.startswith(MARKER):
        return source
    if source.count(FIRST) != 1 or source.count(FALLBACK) != 1:
        raise ValueError('Unsupported Office SDK transport layout')
    return MARKER + source.replace(FIRST, 'transports:["polling"]').replace(FALLBACK, 'transports=["polling"]')


def main():
    root = Path('/var/www/onlyoffice/documentserver/sdkjs')
    paths = [root / kind / 'sdk-all-min.js' for kind in ('word', 'cell', 'slide')]
    # Check all inputs before writing. Preserve upstream copyright and licenses.
    updated = [(path, rewrite(path.read_text(encoding='utf8'))) for path in paths]
    for path, source in updated:
        path.write_text(source, encoding='utf8')
        Path(str(path) + '.gz').write_bytes(gzip.compress(source.encode(), mtime=0))
    print('Office SDK polling transport configured')


if __name__ == '__main__':
    main()

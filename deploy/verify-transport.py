#!/usr/bin/env python3
# Run against the public gateway; fresh Engine.IO sessions avoid replaying stale sid values.
import argparse
import json
import time
import uuid
import requests

parser = argparse.ArgumentParser()
parser.add_argument('origin')
args = parser.parse_args()
for attempt in range(3):
    url = args.origin.rstrip('/') + '/office/doc/transport-' + uuid.uuid4().hex + '/c/'
    with requests.Session() as session:
        params = {'EIO': 4, 'transport': 'polling'}
        response = session.get(url, params=params, timeout=15)
        response.raise_for_status()
        handshake = json.loads(response.text[1:])
        params['sid'] = handshake['sid']
        started = time.monotonic()
        response = session.get(url, params=params, timeout=75)
        response.raise_for_status()
        assert response.text == '2', 'Expected Engine.IO heartbeat'
        duration = time.monotonic() - started
        assert duration > 6, 'Poll did not exercise the former gateway timeout'
        response = session.post(url, params=params, data='3', headers={'Content-Type': 'text/plain;charset=UTF-8'}, timeout=15)
        response.raise_for_status()
        assert response.text == 'ok'
        session.post(url, params=params, data='1', timeout=15).raise_for_status()
        print(f'Session {attempt+1}: heartbeat after {duration:.1f}s, pong accepted', flush=True)

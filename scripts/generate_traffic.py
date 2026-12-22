"""Sends normal, failing and slow requests to the Notes API.

Usage: python scripts/generate_traffic.py [rounds]
"""
import json
import sys
import time
import urllib.error
import urllib.request

URL = "http://localhost:5000"


def send(method, path, body=None):
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(URL + path, data, {"Content-Type": "application/json"}, method=method)
    try:
        return urllib.request.urlopen(req, timeout=10).status
    except urllib.error.HTTPError as error:
        return error.code


for i in range(1, int(sys.argv[1]) + 1 if len(sys.argv) > 1 else 21):
    results = [
        send("POST", "/notes", {"title": f"Note {i}", "content": "generated"}),  # 201
        send("GET", "/notes"),                                                    # 200
        send("GET", f"/notes?id={i}"),                                            # 200
        send("GET", "/notes?id=9999"),                                            # 404 -> WARNING log
        send("POST", "/notes", {"content": "missing title"}),                     # 400 -> WARNING log
        send("GET", "/notes?fail=1"),                                             # 500 -> ERROR log, alert
    ]
    if i % 5 == 0:
        results.append(send("GET", "/notes?delay=2"))                             # slow request for Jaeger
    print(f"round {i}: {results}")
    time.sleep(1)

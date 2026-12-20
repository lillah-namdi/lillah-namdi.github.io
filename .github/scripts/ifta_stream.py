# -*- coding: utf-8 -*-
import json, io

def iter_array(text_fh, chunk=1<<20):
    dec = json.JSONDecoder()
    buf = ''
    pos = 0
    started = False
    while True:
        data = text_fh.read(chunk)
        if data:
            buf += data
        else:
            eof = True
        # skip whitespace/comma/[
        if not started:
            while pos < len(buf) and buf[pos] in ' \r\n\t\ufeff': pos += 1
            if pos < len(buf):
                if buf[pos] == '[': pos += 1; started = True
                else: raise ValueError('not array')
        while True:
            while pos < len(buf) and buf[pos] in ' \r\n\t,': pos += 1
            if pos >= len(buf):
                break
            if buf[pos] == ']' and not data:
                return
            try:
                obj, end = dec.raw_decode(buf, pos)
            except json.JSONDecodeError:
                if not data:
                    return
                break
            pos = end
            yield obj
        if not data:
            return
        # compact buffer
        if pos > 0:
            buf = buf[pos:]
            pos = 0

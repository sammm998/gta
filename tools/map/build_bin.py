"""Binärformatet som src/world/format.ts läser."""
import os, json, gzip, numpy as np

class Bin:
    """[u32 headerlängd][JSON][data] gzippat. Läses av src/world/format.ts."""
    def __init__(self): self.h = {}; self.b = bytearray()
    def put(self, name, arr):
        a = np.ascontiguousarray(arr)
        t = {'float32': 'f4', 'uint8': 'u1', 'int8': 'i1', 'uint16': 'u2', 'int16': 'i2', 'uint32': 'u4', 'int32': 'i4'}[a.dtype.name]
        while len(self.b) % 4: self.b.append(0)
        self.h[name] = [t, len(self.b), int(a.size)]; self.b += a.tobytes()
    def save(self, path, **meta):
        j = json.dumps({'a': self.h, **meta}, separators=(',', ':')).encode()
        while (len(j) + 4) % 4: j += b' '
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f: f.write(gzip.compress(len(j).to_bytes(4, 'little') + j + bytes(self.b), 9, mtime=0))

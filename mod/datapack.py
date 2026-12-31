"""Opens rio-data.pack, the part of the mod that derives from the game (subtitles, voice commands, room data).
It is locked: the key is made from the contents of files converted from your own SLUS-20848 disc, so it cannot be opened without them.

    python datapack.py open <game>/data rio-data.pack <folder>     (what install.py does)
"""
import hashlib, hmac, io, lzma, os, sys, tarfile

MAGIC = b'LRPACK1\0'
FROM_DISC = ('speech/engine/acoustics.bin', 'script/programs/captionframe.cf', 'script/programs/englang.lng',
             'script/programs/entry_000.cb', 'script/programs/entry_001.cb')


def disc_key(data, salt):
    h = hashlib.sha256(b'lifeline-rio/1' + salt)
    for name in FROM_DISC:
        path = os.path.join(data, *name.split('/'))
        if not os.path.isfile(path):
            raise SystemExit('The game data is not complete: missing %s. Convert the USA disc (SLUS-20848) first.' % path)
        with open(path, 'rb') as f:
            h.update(hashlib.sha256(f.read()).digest())
    return h.digest()


def _xor(key, body):
    stream = hashlib.shake_256(b'stream' + key).digest(len(body))
    return (int.from_bytes(body, 'little') ^ int.from_bytes(stream, 'little')).to_bytes(len(body), 'little')


def close_pack(content, data, target):
    salt = hashlib.sha256(content).digest()[:16]
    key = disc_key(data, salt)
    body = _xor(key, content)
    with open(target, 'wb') as f:
        f.write(MAGIC + salt + hmac.digest(key, body, 'sha256') + body)


def open_pack(pack, data):
    with open(pack, 'rb') as f:
        raw = f.read()
    if raw[:8] != MAGIC:
        raise SystemExit('%s is not a valid data pack: download the repository again.' % pack)
    salt, mark, body = raw[8:24], raw[24:56], raw[56:]
    key = disc_key(data, salt)
    if not hmac.compare_digest(mark, hmac.digest(key, body, 'sha256')):
        raise SystemExit('The data pack does not open with this game. It needs the USA disc, SLUS-20848, converted with version 1.0.2 of the port.')
    return _xor(key, body)


def unpack(pack, data, folder):
    with tarfile.open(fileobj=io.BytesIO(lzma.decompress(open_pack(pack, data)))) as t:
        t.extractall(folder, filter='data')
        return len(t.getmembers())


if __name__ == '__main__':
    if len(sys.argv) != 5 or sys.argv[1] != 'open':
        raise SystemExit(__doc__)
    print(unpack(sys.argv[3], sys.argv[2], sys.argv[4]), 'files')

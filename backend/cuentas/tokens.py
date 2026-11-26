import hashlib


def hash_token(raw):
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()

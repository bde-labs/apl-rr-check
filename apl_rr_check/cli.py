import os
import sys


def ascii_digits(text: str) -> bool:
    return bool(text) and all('0' <= char <= '9' for char in text)


def ipv4(address: str) -> bool:
    parts = address.split('.')
    return len(parts) == 4 and all(
        1 <= len(part) <= 3 and ascii_digits(part) and int(part) <= 255
        for part in parts
    )


def ipv6(address: str) -> bool:
    if address.count('::') > 1:
        return False
    compressed = '::' in address
    sides = address.split('::') if compressed else [address]
    fields = []
    for side in sides:
        if side:
            fields.extend(side.split(':'))
        elif not compressed:
            return False
    if any(not field for field in fields):
        return False
    dotted = bool(fields and '.' in fields[-1])
    if dotted:
        if not address.endswith(fields[-1]) or not ipv4(fields.pop()):
            return False
    for field in fields:
        if not 1 <= len(field) <= 4 or any(
            char not in '0123456789abcdefABCDEF' for char in field
        ):
            return False
    count = len(fields) + (2 if dotted else 0)
    return count < 8 if compressed else count == 8


def item_error(token: str) -> 'str | None':
    if token.startswith('!'):
        token = token[1:]
    colon = token.find(':')
    if colon < 0:
        return 'bad-shape'
    family = token[:colon]
    if not 1 <= len(family) <= 5 or not ascii_digits(family):
        return 'bad-shape'
    remainder = token[colon + 1:]
    address = remainder.split('/', 1)[0]
    if not address or remainder.count('/') > 1:
        return 'bad-shape'
    if '/' not in remainder:
        return 'bad-prefix'
    prefix = remainder.split('/', 1)[1]
    if not 1 <= len(prefix) <= 5 or not ascii_digits(prefix):
        return 'bad-prefix'
    family_number = int(family)
    if family_number not in (1, 2):
        return 'unknown-family'
    if int(prefix) > (32 if family_number == 1 else 128):
        return 'bad-prefix'
    if not (ipv4(address) if family_number == 1 else ipv6(address)):
        return 'bad-address'
    return None


def check_bytes(data: bytes) -> tuple[int, bytes]:
    def error(code: str) -> tuple[int, bytes]:
        return 1, ('error ' + code + '\n').encode('ascii')

    if len(data) > 4096:
        return error('too-long')
    if b'\0' in data:
        return error('bad-encoding')
    try:
        line = data.decode('utf-8')
    except UnicodeDecodeError:
        return error('bad-encoding')
    if line.startswith('\ufeff'):
        return error('bad-shape')
    if line.endswith('\n'):
        line = line[:-1]
        if line.endswith('\r'):
            line = line[:-1]
    if '\n' in line or '\r' in line:
        return error('bad-shape')
    tokens = line.replace('\t', ' ').split(' ')
    tokens = [token for token in tokens if token]
    if tokens and all('A' <= char <= 'Z' or 'a' <= char <= 'z' for char in tokens[0]):
        if tokens[0].lower() != 'apl':
            return error('bad-type')
        tokens = tokens[1:]
    for token in tokens:
        code = item_error(token)
        if code:
            return error(code)
    return 0, b''


def main() -> int:
    if len(sys.argv) != 2:
        sys.stderr.write('usage\n')
        return 2
    try:
        descriptor = os.open(sys.argv[1], os.O_RDONLY)
        try:
            data = b''
            while len(data) < 4097:
                chunk = os.read(descriptor, 4097 - len(data))
                if not chunk:
                    break
                data += chunk
        finally:
            try:
                os.close(descriptor)
            except OSError:
                pass
    except OSError:
        sys.stderr.write('unreadable\n')
        return 2
    code, output = check_bytes(data)
    sys.stdout.buffer.write(output)
    return code


if __name__ == '__main__':
    sys.exit(main())

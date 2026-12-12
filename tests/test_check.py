import os
import subprocess
import unittest

from apl_rr_check.cli import check_bytes


class CheckTests(unittest.TestCase):
    def verdicts(self, values, code=None):
        expected = (0, b'') if code is None else (1, ('error ' + code + '\n').encode())
        for value in values:
            with self.subTest(value=value):
                self.assertEqual(check_bytes(value.encode('utf-8')), expected)

    def command(self, *args, module='apl_rr_check'):
        result = subprocess.run(['python3', '-B', '-m', module, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return result.returncode, result.stdout, result.stderr

    def test_clean_empty_list_and_items(self):
        self.verdicts(['', ' \t ', '\n', '\r\n', 'APL', 'apl', 'Apl', 'APL\n', 'APL\r\n',
            '1:198.51.100.10/24', '1:0.0.0.0/0', '1:255.255.255.255/32', '1:198.51.100.010/24',
            '1:198.51.100.000/24', '1:198.051.100.1/24', '01:198.51.100.1/32', '00001:198.51.100.1/24',
            '1:198.51.100.1/00032', '1:198.51.100.1/00000', '1:198.51.100.1/08', '!1:203.0.113.4/32',
            '!1:203.0.113.4/32 !1:203.0.113.4/32', '1:198.51.100.0/24 2:2001:db8::1/64',
            '2:2001:db8:1:2:3:4:5:6/128', '2:2001:DB8::a/64', '2:2001:0db8::1/64', '2:::/0',
            '2:2001:db8::/0', '2:2001:db8::1/128', '2:ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff/128',
            '2:1:2:3:4:5:6::/64', '2:1::2:3:4:5:6:7/64', '2:::1/128', '!2:::1/128',
            '2:::192.0.2.1/96', '2:::192.0.2.010/96', '2:2001:db8::192.0.2.1/96',
            '2:1:2:3:4:5::192.0.2.1/96', '2:1:2:3:4:5:6:192.0.2.1/96',
            '2:0:0:0:0:0:ffff:192.0.2.1/128', '2:::ffff:192.0.2.1/96',
            'APL 1:198.51.100.10/24 !1:203.0.113.4/32 2:2001:db8:1:2::a/64\n'])

    def test_usage_missing_extra_and_dash_h(self):
        self.assertEqual(self.command(), (2, b'', b'usage\n'))
        self.assertEqual(self.command('a', 'b'), (2, b'', b'usage\n'))
        self.assertEqual(self.command('-h'), (2, b'', b'unreadable\n'))

    def test_unreadable_missing_and_directory(self):
        for path in ('missing-file', '.'):
            self.assertEqual(self.command(path), (2, b'', b'unreadable\n'))

    def test_too_long_beats_nul(self):
        for data in (b'A' * 4097, b'\0' + b'A' * 4096):
            self.assertEqual(check_bytes(data), (1, b'error too-long\n'))
        self.verdicts(['A' * 4096], 'bad-type')

    def test_bad_encoding_nul_and_non_utf8(self):
        for data in (b'\0', bytes([255])):
            self.assertEqual(check_bytes(data), (1, b'error bad-encoding\n'))

    def test_bad_shape_lines_bom_and_tokens(self):
        self.verdicts(['\n\n', '\r', 'A\rPL', '\r\n\n', '\ufeffAPL', 'APL APL', '!',
            '!!1:198.51.100.1/32', '1:198.51.100.1/32/1', '3:198.51.100.1/32/1',
            '1:/32', '1:', '2:', ':198.51.100.1/32', '/32', '198.51.100.1/24', 'TYPE42',
            '108 1:198.51.100.1/32', 'foo.example. 1:198.51.100.1/32', '+1:198.51.100.1/32',
            '1!:198.51.100.1/32', '123456:198.51.100.1/32', '000001:198.51.100.1/32',
            'APL 1:198.51.100.1/32 FOO', '1:198.51.100.1/32 ; note', '(1:198.51.100.1/32)',
            'APL\x0b1:198.51.100.1/32', '1:198.51.100.1/32\u00a01:198.51.100.1/32',
            '\u0661:198.51.100.1/32'], 'bad-shape')

    def test_bad_type(self):
        self.verdicts(['FOO', 'foo', 'IN', 'TXT', 'A', 'AP', 'APLX', 'AAAA',
            'FOO 1:198.51.100.1/32', 'IN APL 1:198.51.100.1/32', 'TXT 1:198.51.100.1/32'], 'bad-type')

    def test_unknown_family_before_later_checks(self):
        self.verdicts(['0:198.51.100.1/32', '3:198.51.100.1/32', '4:2001:db8::1/64',
            '42:not-an-ip/99', '65535:198.51.100.1/32', '00000:198.51.100.1/32',
            '00003:999.1.1.1/99', '!9:198.51.100.1/32'], 'unknown-family')
        self.verdicts(['3:host/no'], 'bad-prefix')

    def test_bad_prefix_before_address(self):
        self.verdicts(['1:198.51.100.1', '1:198.51.100.1/', '1:198.51.100.1/33', '2:2001:db8::1/129',
            '2:2001:db8::/1280', '1:198.51.100.1/00033', '1:198.51.100.1/000000',
            '1:198.51.100.1/+8', '1:198.51.100.1/32a', '1:999.1.1.1/99', '2:gggg::/129',
            '1:198.51.100.1/32;', '1:198.51.100.1/32\x0b'], 'bad-prefix')

    def test_bad_address_ipv4(self):
        self.verdicts(['1:198.51.100/24', '1:198.51.100.256/24', '1:198.51.100.0256/24',
            '1:198.51.100.0255/24', '1:198.51..1/24', '1:(198.51.100.1)/32'], 'bad-address')

    def test_bad_address_ipv6(self):
        self.verdicts(['2:1:2:3:4:5:6:7::8/128', '2:192.0.2.1/96', '2:::192.0.2.256/96',
            '2:::1%eth0/128', '2:[::1]/128', '2:192.0.2.1::/96', '2:1:::2/64'], 'bad-address')

    def test_family_colon_consumes_one(self):
        self.verdicts(['2:::1/128', '2:::192.0.2.1/96'])
        self.verdicts(['2::1/128', '2::192.0.2.1/96'], 'bad-address')

    def test_ordinary_characters_stay_in_the_token(self):
        self.verdicts(['1:198.51.100.1/32;', '1:198.51.100.1/32\x0b'], 'bad-prefix')
        self.verdicts(['APL\x0b1:198.51.100.1/32', '1:198.51.100.1/32\u00a01:198.51.100.1/32'], 'bad-shape')

    def test_address_not_echoed(self):
        for line, code in [('APL 1:198.51.100.1/32 extra', 'bad-shape'), ('FOO 1:198.51.100.5a/32', 'bad-type')]:
            read_fd, write_fd = os.pipe()
            try:
                os.write(write_fd, line.encode())
                os.close(write_fd)
                write_fd = -1
                result = subprocess.run(['python3', '-B', '-m', 'apl_rr_check', '/dev/fd/' + str(read_fd)],
                                        pass_fds=(read_fd,), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (1, ('error ' + code + '\n').encode(), b''))
            finally:
                os.close(read_fd)
                if write_fd != -1:
                    os.close(write_fd)

    def test_commands_match_on_samples(self):
        for path, expected in [('samples/clean.txt', (0, b'', b'')), ('samples/failing.txt', (1, b'error bad-prefix\n', b''))]:
            for module in ('apl_rr_check', 'apl_rr_check.cli'):
                self.assertEqual(self.command(path, module=module), expected)


if __name__ == '__main__':
    unittest.main()

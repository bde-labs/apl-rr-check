Check one saved APL line for family, prefix length, and address text.

[![Checks](https://github.com/bde-labs/apl-rr-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/apl-rr-check/actions/workflows/checks.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## Quickstart

Create a sample input in the current directory:

```sh
printf 'APL 1:198.51.100.10/33\n' > failing.txt
```

Run directly with uvx:

```sh
uvx --from git+https://github.com/bde-labs/apl-rr-check apl-rr-check failing.txt
```

Or install with pipx and run the command:

```sh
pipx install git+https://github.com/bde-labs/apl-rr-check
apl-rr-check failing.txt
```

From a checkout, use Python:

```sh
python3 -B -m apl_rr_check failing.txt
```

Each command prints:

```text
error bad-prefix
```

A clean line prints nothing and exits 0. The first error exits 1. Usage and unreadable paths exit 2.

## What it checks

The tool reads one saved line and checks item shape, family, prefix length, and IPv4 or IPv6 address text. It never prints an address.

## Scope

This is an offline text check. It does not query DNS, publish zones, parse owner names, TTLs, classes or continuation lines, check wire format, or interpret the meaning of items.

## Contributing

Run `bash check` from the project directory before submitting changes.

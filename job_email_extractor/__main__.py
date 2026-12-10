"""job-email-extractor posting.html [--domain company.com] [--json] ; reads stdin with '-'."""
import argparse, json, sys
from . import extract


def _read(path):
    with open(path, 'rb') as fh:
        return fh.read().decode('utf-8', 'replace')


def main(argv=None):
    p = argparse.ArgumentParser(prog='job-email-extractor', description='Find the address to apply to in a job posting (text or HTML).')
    p.add_argument('files', nargs='+', help="text or HTML files, '-' for stdin")
    p.add_argument('--domain', help="the employer's domain, to prefer its own addresses")
    p.add_argument('--json', action='store_true', help='one JSON object per file')
    a = p.parse_args(argv)
    code = 1
    for f in a.files:
        text = sys.stdin.read() if f == '-' else _read(f)
        r = extract(text, a.domain)
        code = 0 if r['email'] else code
        if a.json:
            print(json.dumps({'file': f, **r}, ensure_ascii=False))
        else:
            how = 'asks for e-mail applications' if r['apply_by_email'] else 'no e-mail application wording'
            print(f"{f}: {r['email'] or 'no application address'} ({r['kind'] or '-'}; {how})"
                  + (f"  others: {', '.join(r['all'][1:])}" if len(r['all']) > 1 else ''))
    return code


if __name__ == '__main__':
    sys.exit(main())

"""Checks what is inside a Maple Intelligence package before it is published: no private key, no Admin signing code,
no test key, no personal data of the developer, friends edition, version 3.1.0. Usage: scan.py <app.asar> <name>
Personal strings are matched by SHA-256 only, so they are not written here."""
import hashlib, json, os, re, subprocess, sys, tempfile, glob

asar, name = sys.argv[1], sys.argv[2]
out = tempfile.mkdtemp()
subprocess.run(['npx', '--yes', '@electron/asar@4', 'extract', asar, out], check=True, shell=(os.name == 'nt'))
files = [os.path.relpath(f, out).replace('\\', '/') for f in glob.glob(out + '/**/*', recursive=True) if os.path.isfile(f)]
text = {f: open(os.path.join(out, f), 'rb').read() for f in files if f.endswith(('.js', '.json', '.html', '.txt', '.md', '.pem', '.css'))}
SECRET = {'9a8ceb9ea6ffd8a1594fe85858735f6a6c4e0c1e890e4021b06a045700a0a3f2', '94175d4b36ba2927c5c13ff499e4de87d6126528a58dba82dd1f7dcba7829107'}
tokens = lambda d: {hashlib.sha256(t.lower()).hexdigest() for t in re.findall(rb'[A-Za-z0-9]{6,}', d)}
hit = lambda s: [f for f, d in text.items() if s in d]
pkg = json.loads(text.get('package.json', b'{}'))
checks = {
    'version 3.1.0': pkg.get('version') == '3.1.0',
    'friends edition': b'"friends"' in text.get('dist/main/main.js', b''),
    'no private key': not hit(b'PRIVATE KEY') and not [f for f in files if f.endswith(('.pem', '.key', '.p12', '.pfx'))],
    'no Admin signing code': 'dist/main/admin-main.js' not in files,
    'no test key': not hit(b'mi-license-test'),
    'no personal data': not [f for f, d in text.items() if tokens(d) & SECRET] and not hit(b'/Users/'),
    'no game screenshots or character data': not [f for f in files if '/look/' in f or 'frames/' in f or f.endswith('character.png') or 'fixtures' in f or 'backup' in f.lower()],
}
for k, v in checks.items(): print(('PASS' if v else 'FAIL'), name, k)
json.dump(checks, open(f'scan-{name}.json', 'w'), indent=1)
sys.exit(0 if all(checks.values()) else 1)

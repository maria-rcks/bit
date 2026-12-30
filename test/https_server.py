"""https_server.py FOLDER [--tls CERT KEY] [--port N] [--break HOW]: serves the repositories in FOLDER with git's own http-backend, HTTP/1.1 with
kept connections. Prints its port. HOW spoils the answers to one path: `cut` ends the connection in the middle of a pack, `flip` changes a byte in it,
`login` asks for one, `move` sends to the same server under /moved, `html` answers with a web page, `slow` and `crawl` send a pack in small pieces, `noend` leaves out the end of the first answer, `extra` adds a line behind the end of each. These make a pack of their own from everything the repository has: `named` with deltas
that name their base, `lack` without one random object, `spoil` with one random byte changed, `short` cut short at a random place but ended properly.
What they did goes to standard error. ASKED names a file for all that clients ask."""
import argparse, gzip, hashlib, http.server, os, random, socketserver, ssl, subprocess, sys, time
P = argparse.ArgumentParser(); P.add_argument('folder'); P.add_argument('--tls', nargs=2); P.add_argument('--port', type=int, default=0); P.add_argument('--break', dest='how', default=''); P.add_argument('--git', default='/opt/git-2.47.3/bin/git'); A = P.parse_args()
class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): print(self.command, self.path, self.headers.get('Git-Protocol'), file=sys.stderr, flush=True)
    def simple(self, code, kind, body, **more):
        self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body))); [self.send_header(k.replace('_', '-'), v) for k, v in more.items()]; self.end_headers(); self.wfile.write(body)
    def do_GET(self): self.answer(b'')
    def do_POST(self): self.answer(self.rfile.read(int(self.headers['Content-Length'])))
    def answer(self, body):
        path, _, query = self.path.partition('?'); asked = gzip.decompress(body) if self.headers.get('Content-Encoding') == 'gzip' else body
        if os.environ.get('ASKED') and asked: open(os.environ['ASKED'], 'ab').write(self.headers.get('User-Agent', '').encode() + b' ' + path.encode() + b'\n' + asked + b'\n')
        if A.how == 'login' and not self.headers.get('Authorization'): return self.simple(401, 'text/plain', b'login', WWW_Authenticate='Basic realm="x"')
        if A.how == 'html': return self.simple(200, 'text/html', b'<html>hello</html>')
        if A.how == 'move' and not path.startswith('/moved/'): return self.simple(301, 'text/plain', b'', Location='/moved' + self.path)
        if path.startswith('/moved/'): path = path[6:]
        if A.how in ('named', 'lack', 'spoil', 'short') and b'command=fetch' in (gzip.decompress(body) if self.headers.get('Content-Encoding') == 'gzip' else body): return self.own(os.path.abspath(A.folder) + path.rsplit('/', 1)[0])
        env = dict(PATH='/usr/bin:/bin', GIT_PROJECT_ROOT=os.path.abspath(A.folder), GIT_HTTP_EXPORT_ALL='1', PATH_INFO=path, QUERY_STRING=query, REQUEST_METHOD=self.command, CONTENT_TYPE=self.headers.get('Content-Type', ''), CONTENT_LENGTH=str(len(body)), GIT_PROTOCOL=self.headers.get('Git-Protocol', ''), REMOTE_ADDR='127.0.0.1', HTTP_CONTENT_ENCODING=self.headers.get('Content-Encoding', ''), HOME='/nonexistent', GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='safe.directory', GIT_CONFIG_VALUE_0='*')
        p = subprocess.Popen([A.git, 'http-backend'], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE); 
        import threading; threading.Thread(target=lambda: (p.stdin.write(body), p.stdin.close())).start()
        code = 200; heads = []
        while (l := p.stdout.readline().rstrip(b'\r\n')): k, v = l.decode().split(': ', 1); code = int(v.split()[0]) if k == 'Status' else code; heads += [(k, v)] if k != 'Status' else []
        if A.how in ('noend', 'extra'): d = p.stdout.read(); p.wait(); return self.simple(code, dict(heads).get('Content-Type', ''), d[:-4] if A.how == 'noend' and self.command == 'GET' else d + b'0009more\n' if A.how == 'extra' else d)
        self.send_response(code); [self.send_header(*h) for h in heads]; self.send_header('Transfer-Encoding', 'chunked'); self.end_headers(); sent = 0; pack = b'command=fetch' in (gzip.decompress(body) if self.headers.get('Content-Encoding') == 'gzip' else body)
        while (d := p.stdout.read1(1 << 16 if A.how not in ('slow', 'crawl') or not pack else 700)):
            if A.how == 'flip' and pack and sent + len(d) > 400: d = bytearray(d); d[-9] ^= 1; d = bytes(d)
            if A.how == 'cut' and pack and sent + len(d) > 2000: self.wfile.write(b'%x\r\n' % len(d) + d[:len(d) // 2]); self.wfile.flush(); self.close_connection = True; p.kill(); self.connection.close(); return
            self.wfile.write(b'%x\r\n' % len(d) + d + b'\r\n'); sent += len(d)
            if A.how in ('slow', 'crawl') and pack: self.wfile.flush(); time.sleep(.002 if A.how == 'slow' else .03)
        self.wfile.write(b'0\r\n\r\n'); p.wait()
    def own(self, repo):
        g = lambda *a, inp=None: subprocess.run([A.git, '-c', 'safe.directory=*', *a], cwd=repo, input=inp, capture_output=True, check=True).stdout
        ids = [l.split()[0] for l in g('rev-list', '--objects', '--all').splitlines()]; note = ''
        if A.how == 'lack': gone = random.choice(ids); ids.remove(gone); note = 'without a ' + g('cat-file', '-t', gone.decode()).decode().strip()
        p = g('pack-objects', '--stdout', '-q', '--depth=60', '--window=20', '--no-reuse-delta', *([] if A.how == 'named' or random.random() < .3 else ['--delta-base-offset']), inp=b'\n'.join(ids) + b'\n')
        if A.how == 'spoil': k = random.randrange(len(p)); p = p[:k] + bytes([p[k] ^ (1 << random.randrange(8))]) + p[k + 1:]; note = 'byte %d of %d' % (k, len(p)); p = p[:-20] + hashlib.sha1(p[:-20]).digest() if random.random() < .7 else p
        if A.how == 'short': k = random.randrange(len(p)); note = '%d of %d' % (k, len(p)); p = p[:k]
        print('own', A.how, note, file=sys.stderr, flush=True); out = b'000dpackfile\n'
        while p: d, p = p[:60000], p[60000:]; out += b'%04x\x01' % (len(d) + 5) + d
        self.simple(200, 'application/x-git-upload-pack-result', out + b'0000')
class Server(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True; allow_reuse_address = True
s = Server(('127.0.0.1', A.port), Handler)
if A.tls: c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(*A.tls); s.socket = c.wrap_socket(s.socket, server_side=True)
print(s.server_port, flush=True); s.serve_forever()

"""Read-only loopback HTTP/DAV subset for trusted local fixtures, not an ACL."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import quote, unquote, urlsplit
import re
import xml.etree.ElementTree as ET
from sfs.manifest import encode
from sfs.model import _parts
from sfs.registry import Conflict
from sfs.custody import Unresolved

ALLOW = 'OPTIONS, GET, HEAD, PROPFIND'


def make_server(snapshot, registry, policy, expected, port=0):
    """Expose a fixed logical view and expected registry stamp on loopback only.

    Any local process can connect. Use only trusted disposable/public fixtures.
    No native mount, authentication, live writes, or complete WebDAV support.
    """
    encode(snapshot)
    files = {p for p,r,_ in snapshot.entries if r in policy.refs}
    dirs = {''}
    for p in files:
        parts = p.split('/')
        dirs.update('/'.join(parts[:i]) for i in range(1,len(parts)))

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args): pass

        def reply(self, status, body=b'', content_type='application/octet-stream', **headers):
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            for k,v in headers.items(): self.send_header(k,v)
            self.end_headers()
            if self.command != 'HEAD': self.wfile.write(body)

        def target(self):
            u = urlsplit(self.path)
            if u.scheme or u.netloc or u.query or u.fragment or not u.path.startswith('/') or '//' in u.path or re.search(r'%(?![0-9a-fA-F]{2})|%2f|%5c',u.path,re.I):
                raise ValueError('invalid request target')
            p = unquote(u.path,errors='strict')[1:].removesuffix('/')
            if p:
                _parts(p)
                if any(ord(c)<32 or ord(c)==127 for c in p): raise ValueError('control character')
            return p

        def do_GET(self):
            try: p=self.target()
            except ValueError: return self.reply(400)
            if p not in files: return self.reply(404)
            try: values,_=registry.resolve_batch(snapshot,(p,),policy,expected)
            except Conflict: return self.reply(409)
            except PermissionError: return self.reply(403)
            except (Unresolved,ValueError,OSError): return self.reply(503)
            return self.reply(200,values[0])

        do_HEAD=do_GET

        def do_OPTIONS(self):
            return self.reply(200,Allow=ALLOW)

        def do_PROPFIND(self):
            try: p=self.target()
            except ValueError: return self.reply(400)
            if p not in files and p not in dirs: return self.reply(404)
            depth=self.headers.get('Depth','infinity')
            if depth not in ('0','1'): return self.reply(403)
            # Empty requests only; do not claim support for arbitrary DAV properties.
            if self.headers.get('Transfer-Encoding') or self.headers.get('Content-Length','0') != '0': return self.reply(400)
            if registry.stamp()!=expected: return self.reply(409)
            paths=[p]
            if depth=='1' and p in dirs:
                paths.extend(sorted(q for q in files|dirs if q and q!=p and q.rpartition('/')[0]==p))
            root=ET.Element('{DAV:}multistatus')
            for q in paths:
                row=ET.SubElement(root,'{DAV:}response')
                ET.SubElement(row,'{DAV:}href').text='/'+quote(q,safe='/')+('/' if q and q in dirs else '')
                props=ET.SubElement(row,'{DAV:}propstat')
                prop=ET.SubElement(props,'{DAV:}prop')
                kind=ET.SubElement(prop,'{DAV:}resourcetype')
                if q in dirs: ET.SubElement(kind,'{DAV:}collection')
                ET.SubElement(props,'{DAV:}status').text='HTTP/1.1 200 OK'
                if q in files:
                    error = None
                    try:
                        payloads,_ = registry.resolve_batch(snapshot,(q,),policy,expected)
                        ET.SubElement(prop,'{DAV:}getcontentlength').text=str(len(payloads[0]))
                    except Conflict: return self.reply(409)
                    except PermissionError: error='403 Forbidden'
                    except (Unresolved,ValueError,OSError): error='503 Service Unavailable'
                    if error:
                        failed=ET.SubElement(row,'{DAV:}propstat')
                        ET.SubElement(ET.SubElement(failed,'{DAV:}prop'),'{DAV:}getcontentlength')
                        ET.SubElement(failed,'{DAV:}status').text='HTTP/1.1 '+error
            if registry.stamp()!=expected: return self.reply(409)
            return self.reply(207,ET.tostring(root,encoding='utf-8',xml_declaration=True),'application/xml; charset=utf-8')

        def deny(self): return self.reply(405,Allow=ALLOW)
        do_PUT=do_DELETE=do_POST=do_PATCH=do_MKCOL=do_COPY=do_MOVE=do_PROPPATCH=do_LOCK=do_UNLOCK=deny

    return HTTPServer(('127.0.0.1',port),Handler)

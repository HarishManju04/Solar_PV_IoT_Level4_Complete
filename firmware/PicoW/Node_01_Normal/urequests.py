# Minimal MicroPython HTTP(S) POST helper for the Solar PV Wokwi nodes.
# For production deployments, use a maintained MicroPython requests library and
# validate the server TLS certificate using a supported CA configuration.
import usocket
try:
    import ussl
except ImportError:
    ussl = None

class Response:
    def __init__(self, sock, status_code, body=b""):
        self._sock = sock
        self.status_code = status_code
        self.content = body
        try:
            self.text = body.decode("utf-8")
        except Exception:
            self.text = ""
    def close(self):
        try:
            self._sock.close()
        except Exception:
            pass

def post(url, data=None, headers=None):
    if not (url.startswith("http://") or url.startswith("https://")):
        raise ValueError("URL must start with http:// or https://")
    secure = url.startswith("https://")
    scheme_len = 8 if secure else 7
    rest = url[scheme_len:]
    host_port, sep, path = rest.partition("/")
    path = "/" + path if sep else "/"
    if "?" in host_port:
        raise ValueError("Invalid URL")
    if ":" in host_port:
        host, port_text = host_port.rsplit(":", 1)
        port = int(port_text)
    else:
        host, port = host_port, (443 if secure else 80)
    payload = data if isinstance(data, bytes) else str(data or "").encode("utf-8")
    hdrs = {"Content-Type": "application/json", "Connection": "close"}
    if headers:
        hdrs.update(headers)
    hdrs["Host"] = host
    hdrs["Content-Length"] = str(len(payload))
    addr = usocket.getaddrinfo(host, port, 0, usocket.SOCK_STREAM)[0][-1]
    sock = usocket.socket()
    try:
        sock.connect(addr)
        if secure:
            if ussl is None:
                raise RuntimeError("TLS is not available in this MicroPython build")
            # Wokwi's MicroPython TLS wrapper uses server_hostname for SNI.
            sock = ussl.wrap_socket(sock, server_hostname=host)
        request = "POST {} HTTP/1.0\r\n".format(path)
        for key, value in hdrs.items():
            request += "{}: {}\r\n".format(key, value)
        request += "\r\n"
        request_bytes = request.encode("utf-8")
        if hasattr(sock, "sendall"):
            sock.sendall(request_bytes)
            if payload:
                sock.sendall(payload)
        else:
            sent = 0
            while sent < len(request_bytes):
                sent += sock.send(request_bytes[sent:])
            sent = 0
            while sent < len(payload):
                sent += sock.send(payload[sent:])
        chunks=[]
        while True:
            chunk=sock.recv(512)
            if not chunk:
                break
            chunks.append(chunk)
        raw=b"".join(chunks)
        head, _, body=raw.partition(b"\r\n\r\n")
        first=head.split(b"\r\n",1)[0].split()
        status=int(first[1]) if len(first)>1 else 0
        return Response(sock,status,body)
    except Exception:
        try: sock.close()
        except Exception: pass
        raise

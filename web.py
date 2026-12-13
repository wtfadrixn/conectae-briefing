"""Servidor local do Conectaê Briefing. Usa só a biblioteca padrão do Python."""
import argparse
import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError

import briefing

BASE = Path(__file__).resolve().parent
HOST = "127.0.0.1"
DEFAULT_PORT = 8765
MAX_BODY = 256 * 1024
ASSETS = BASE / "assets"
ASSET_FILES = {"logo-conectae.png", "favicon-16.png", "favicon-32.png"}
LOCAL_NAMES = {"127.0.0.1", "localhost"}
CSP = (
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self'; "
    "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


def groq_http_message(code):
    if code in (401, 403):
        return "A Groq recusou a chave. Confira se GROQ_API_KEY está correta e ativa."
    if code in (400, 404):
        return "A Groq não aceitou o pedido. Confira se GROQ_MODEL existe na sua conta e aceita saída em JSON."
    if code == 429:
        return "Limite de uso da Groq atingido. Aguarde um pouco e tente de novo."
    if code >= 500:
        return f"A Groq está com problema (erro {code}). Tente de novo em instantes."
    return f"A Groq respondeu com o erro {code}."


def build_response(transcript):
    """Devolve (status, payload) para uma transcrição já validada."""
    try:
        data = briefing.build(transcript)
    except briefing.ConfigError as error:
        names = " e ".join(error.missing)
        return 503, {
            "tipo": "config",
            "erro": f"Falta configurar {names} no ambiente. Defina a variável e abra o iniciar.bat de novo.",
        }
    except HTTPError as error:
        return 502, {"tipo": "groq", "erro": groq_http_message(error.code)}
    except TimeoutError:
        return 504, {"tipo": "groq", "erro": "A Groq demorou mais de 30 segundos para responder. Tente de novo."}
    except URLError:
        return 502, {"tipo": "groq", "erro": "Sem conexão com a Groq. Verifique a internet e tente de novo."}
    except briefing.ResponseError as error:
        return 502, {"tipo": "resposta", "erro": f"{error} Tente gerar de novo."}
    except Exception:  # noqa: BLE001 - nunca derruba o servidor por causa de um pedido
        return 500, {"tipo": "interno", "erro": "Erro inesperado ao gerar o briefing. Tente de novo."}
    return 200, {"briefing": data, "markdown": briefing.render(data)}


class Handler(BaseHTTPRequestHandler):
    server_version = "ConectaeBriefing"

    def log_message(self, format, *args):  # noqa: A002 - não registra o conteúdo dos pedidos
        pass

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def host_is_local(self):
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].lower()
        return host in LOCAL_NAMES

    def origin_is_local(self):
        origin = self.headers.get("Origin")
        if origin is None:
            return True
        port = self.server.server_port
        return origin in {f"http://{name}:{port}" for name in LOCAL_NAMES}

    def do_GET(self):
        if not self.host_is_local():
            return self.send_json(403, {"erro": "Acesso permitido só pelo endereço local."})
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            try:
                body = (BASE / "index.html").read_bytes()
            except OSError:
                return self.send_json(500, {"erro": "index.html não encontrado ao lado de web.py."})
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", CSP)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return None
        if path.startswith("/assets/") and path[len("/assets/"):] in ASSET_FILES:
            try:
                body = (ASSETS / path[len("/assets/"):]).read_bytes()
            except OSError:
                return self.send_json(404, {"erro": "Arquivo não encontrado."})
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return None
        if path == "/api/exemplo":
            try:
                text = (BASE / "exemplo.txt").read_text(encoding="utf-8-sig").strip()
            except OSError:
                return self.send_json(404, {"tipo": "exemplo", "erro": "Não encontrei exemplo.txt ao lado de web.py."})
            data = briefing.normalize(briefing.DEMO)
            return self.send_json(200, {"transcricao": text, "briefing": data, "markdown": briefing.render(data)})
        return self.send_json(404, {"erro": "Página não encontrada."})

    def do_POST(self):
        if not self.host_is_local() or not self.origin_is_local():
            return self.send_json(403, {"erro": "Acesso permitido só pelo endereço local."})
        if self.path.split("?", 1)[0] != "/api/briefing":
            return self.send_json(404, {"erro": "Página não encontrada."})
        if not (self.headers.get("Content-Type") or "").lower().startswith("application/json"):
            return self.send_json(415, {"tipo": "entrada", "erro": "O pedido precisa ser JSON."})
        try:
            length = int(self.headers.get("Content-Length") or "")
        except ValueError:
            return self.send_json(411, {"tipo": "entrada", "erro": "Pedido sem tamanho definido."})
        if not 0 <= length <= MAX_BODY:
            return self.send_json(413, {"tipo": "entrada", "erro": "O pedido é grande demais."})
        try:
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise ValueError
        except ValueError:
            return self.send_json(400, {"tipo": "entrada", "erro": "O pedido não é um JSON válido."})
        try:
            transcript = briefing.clean_transcript(payload.get("transcricao"))
        except ValueError as error:
            return self.send_json(400, {"tipo": "entrada", "erro": str(error)})
        status, body = build_response(transcript)
        return self.send_json(status, body)


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # no Windows, reuso permitiria dois servidores na mesma porta
    daemon_threads = True


def open_server(first_port):
    for port in range(first_port, first_port + 20):
        try:
            return Server((HOST, port), Handler)
        except OSError:
            continue
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--porta", type=int, default=DEFAULT_PORT)
    parser.add_argument("--sem-navegador", action="store_true", help="Não abre o navegador.")
    args = parser.parse_args()
    server = open_server(args.porta)
    if server is None:
        print("Nao foi possivel abrir uma porta local livre.", file=sys.stderr)
        return 1
    url = f"http://{HOST}:{server.server_port}/"
    print(f"Conectae Briefing em {url}")
    print("Feche esta janela para encerrar o servidor.")
    if not args.sem_navegador:
        threading.Timer(0.4, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

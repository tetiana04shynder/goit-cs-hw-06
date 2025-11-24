import socket
import multiprocessing
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import mimetypes
from pathlib import Path
import datetime
import json


BASE_DIR = Path(__file__).parent
HOST = "localhost"
HTTP_PORT = 3000
SOCKET_PORT = 5000


# ---------- SOCKET SERVER ----------
def run_socket_server():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # UDP
    sock.bind((HOST, SOCKET_PORT))
    print(f"Socket server running on port {SOCKET_PORT}")

    while True:
        data, addr = sock.recvfrom(1024)
        message = json.loads(data.decode())

        message["date"] = str(datetime.datetime.now())

        # Save to MongoDB
        from pymongo import MongoClient
        client = MongoClient("mongodb://mongo:27017/")
        db = client["messages_db"]
        collection = db["messages"]
        collection.insert_one(message)
        print("Saved:", message)


# ---------- HTTP SERVER ----------
class MyServer(BaseHTTPRequestHandler):

    def do_GET(self):
        route = urlparse(self.path).path

        if route == "/":
            return self.render_page("index.html")

        if route == "/message":
            return self.render_page("message.html")

        # static files
        static_file = BASE_DIR / "static" / route.lstrip("/")
        if static_file.exists():
            self.send_response(200)
            mime_type, _ = mimetypes.guess_type(static_file)
            self.send_header("Content-type", mime_type)
            self.end_headers()
            self.wfile.write(static_file.read_bytes())
            return

        return self.render_page("error.html", status=404)

    def do_POST(self):
        if self.path == "/submit":
            length = int(self.headers["Content-Length"])
            form_data = self.rfile.read(length).decode()
            parsed = parse_qs(form_data)

            payload = {
                "username": parsed.get("username", [""])[0],
                "message": parsed.get("message", [""])[0]
            }

            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.sendto(json.dumps(payload).encode(), (HOST, SOCKET_PORT))

            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()

    def render_page(self, page, status=200):
        file_path = BASE_DIR / "templates" / page
        self.send_response(status)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(file_path.read_bytes())


def run_http_server():
    server = HTTPServer((HOST, HTTP_PORT), MyServer)
    print(f"HTTP server running on port {HTTP_PORT}")
    server.serve_forever()


# ---------- START BOTH SERVERS ----------
if __name__ == "__main__":
    p = multiprocessing.Process(target=run_socket_server)
    p.start()

    run_http_server()


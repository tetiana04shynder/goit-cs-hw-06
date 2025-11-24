from flask import Flask, render_template, request
from pymongo import MongoClient
from datetime import datetime
import threading
import socket
import json

app = Flask(__name__)

# ---------- Підключення до MongoDB ----------
client = MongoClient("mongodb://mongo:27017/")
db = client.my_database
messages_collection = db.messages

# ---------- Flask маршрути ----------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/message", methods=["GET", "POST"])
def message():
    if request.method == "POST":
        username = request.form.get("username")
        message_text = request.form.get("message")
        data = {"username": username, "message": message_text}

        # Надсилаємо дані на Socket-сервер
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect(("0.0.0.0", 5001))
            sock.sendall(json.dumps(data).encode())
            sock.close()
        except Exception as e:
            print("Socket error:", e)

    # Беремо всі повідомлення з бази і сортуємо за датою
    messages = list(messages_collection.find().sort("date", 1))
    return render_template("message.html", messages=messages)

# ---------- Socket-сервер ----------
def socket_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("0.0.0.0", 5001))
    server.listen(5)
    print("Socket server running on port 5001...")

    while True:
        conn, addr = server.accept()
        data = conn.recv(1024)
        if not data:
            conn.close()
            continue

        message_dict = json.loads(data.decode())
        message_dict["date"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        messages_collection.insert_one(message_dict)
        print("Message saved:", message_dict)
        conn.close()

# ---------- Запуск ----------
if __name__ == "__main__":
    threading.Thread(target=socket_server, daemon=True).start()
    app.run(host="0.0.0.0", port=3000)


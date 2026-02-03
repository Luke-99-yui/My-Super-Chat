import socket
import threading
import tkinter as tk
from tkinter import simpledialog, scrolledtext, messagebox
import pyaudio
from win10toast import ToastNotifier
import json
import os

CONFIG_FILE = "config.json"

class UltimateApp:
    def __init__(self, master):
        self.master = master
        self.master.title("Python Super Messenger")
        self.master.geometry("500x750")
        self.master.configure(bg="#7494C0")

        self.toaster = ToastNotifier()
        self.is_calling = False

        # --- UI作成 ---
        self.chat_area = scrolledtext.ScrolledText(master, state='disabled', font=("MS Gothic", 15), bg="#7494C0", fg="white")
        self.chat_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.call_btn = tk.Button(master, text="📞 通話開始", font=("MS Gothic", 14), bg="#00C300", fg="white", command=self.toggle_call)
        self.call_btn.pack(fill=tk.X, padx=10, pady=5)

        self.entry = tk.Entry(master, font=("MS Gothic", 18))
        self.entry.pack(fill=tk.X, side=tk.BOTTOM, padx=10, pady=20)
        self.entry.bind("<Return>", lambda e: self.send_text())

        # --- 音声設定 ---
        self.p = pyaudio.PyAudio()
        self.stream = self.p.open(format=pyaudio.paInt16, channels=1, rate=44100, input=True, output=True, frames_per_buffer=1024)

        # --- ログイン & 接続 ---
        self.load_or_ask_login()
        self.connect_to_server()

    def load_or_ask_login(self):
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r") as f:
                data = json.load(f)
                self.name = data["name"]
                self.pwd = data["pwd"]
        else:
            self.name = simpledialog.askstring("登録", "ユーザー名を決めてね")
            self.pwd = simpledialog.askstring("登録", "パスワードを決めてね", show="*")
            if self.name and self.pwd:
                with open(CONFIG_FILE, "w") as f:
                    json.dump({"name": self.name, "pwd": self.pwd}, f)
            else:
                os._exit(0)

    def connect_to_server(self):
        self.conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            # ★ サーバーのIPアドレスをここに入れる！
            self.conn.connect(('192.168.90.178', 50007))
            # 認証情報を送信
            self.conn.sendall(f"{self.name}:{self.pwd}".encode('utf-8'))
            
            resp = self.conn.recv(1024).decode('utf-8')
            if resp == "AUTH_OK":
                threading.Thread(target=self.receive_loop, daemon=True).start()
                self.display(f"【システム】{self.name}としてログインしました")
            else:
                messagebox.showerror("エラー", "認証に失敗しました。パスワードが違います。")
                os.remove(CONFIG_FILE) # 間違った情報を削除
                os._exit(0)
        except:
            self.display("【システム】サーバーに接続できません。")

    def toggle_call(self):
        self.is_calling = not self.is_calling
        if self.is_calling:
            self.call_btn.config(text="🔴 通話中 (切断)", bg="#FF4B4B")
            threading.Thread(target=self.voice_sender, daemon=True).start()
        else:
            self.call_btn.config(text="📞 通話開始", bg="#00C300")

    def voice_sender(self):
        while self.is_calling:
            try:
                data = self.stream.read(1024, exception_on_overflow=False)
                self.conn.sendall(b"V:" + data)
            except: break

    def send_text(self):
        txt = self.entry.get()
        if txt:
            try:
                self.conn.sendall(f"T:{txt}".encode('utf-8'))
                self.display(f"自分: {txt}")
                self.entry.delete(0, tk.END)
            except: pass

    def receive_loop(self):
        while True:
            try:
                data = self.conn.recv(4096)
                if not data: break
                header = data[:2].decode('utf-8', errors='ignore')
                if header == "T:":
                    msg = data[2:].decode('utf-8')
                    self.display(msg)
                    self.toaster.show_toast("SuperChat", msg, duration=2, threaded=True)
                elif header == "V:":
                    self.stream.write(data[2:])
            except: break

    def display(self, msg):
        self.chat_area.config(state='normal')
        self.chat_area.insert(tk.END, msg + "\n")
        self.chat_area.config(state='disabled')
        self.chat_area.yview(tk.END)

root = tk.Tk()
app = UltimateApp(root)
root.mainloop()
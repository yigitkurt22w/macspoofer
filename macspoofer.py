#!/usr/bin/env python3
"""
MAC Değiştirici - tek tıkla MAC değiştir, tek tıkla orijinale dön.

Özellikler:
  - Orijinal MAC adresi ilk açılışta kaydedilir (/var/lib/macspoofer/state.json)
    ve uygulama kapansa / sistem yeniden başlasa bile hatırlanır.
  - "MAC'i Değiştir": rastgele, yerel yönetimli (locally administered) bir MAC atar.
  - "Orijinale Dön": kaydedilen gerçek MAC adresini geri yükler.

Gereksinimler:
  sudo apt install python3-tk iproute2 ethtool

Çalıştırma:
  python3 macspoofer.py      (root değilsen otomatik olarak sudo ister)

Not: Yalnızca kendi cihazınızda / kendi ağınızda kullanın.
"""

import json
import os
import random
import re
import subprocess
import sys
import time
import tkinter as tk
from tkinter import ttk, messagebox

STATE_DIR = "/var/lib/macspoofer"
STATE_FILE = os.path.join(STATE_DIR, "state.json")
MAC_RE = re.compile(r"^([0-9a-f]{2}:){5}[0-9a-f]{2}$")


# ---------------------------------------------------------------- yardımcılar
def ensure_root():
    """Root değilsek kendimizi sudo -E ile yeniden başlat (DISPLAY korunur)."""
    if os.geteuid() == 0:
        return
    try:
        os.execvp("sudo", ["sudo", "-E", sys.executable] + sys.argv)
    except OSError:
        print("Bu program root yetkisi gerektirir. Şöyle çalıştır:")
        print(f"  sudo -E python3 {sys.argv[0]}")
        sys.exit(1)


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"Komut başarısız: {' '.join(cmd)}")
    return result.stdout


def list_interfaces():
    try:
        names = sorted(os.listdir("/sys/class/net"))
    except OSError:
        return []
    return [n for n in names if n != "lo"]


def get_mac(iface):
    try:
        with open(f"/sys/class/net/{iface}/address") as f:
            return f.read().strip().lower()
    except OSError:
        return "bilinmiyor"


def get_permanent_mac(iface):
    """Donanıma yazılı gerçek MAC adresi (ethtool -P). Bulunamazsa None."""
    try:
        out = subprocess.run(["ethtool", "-P", iface], capture_output=True, text=True).stdout
        m = re.search(r"([0-9a-f]{2}(?::[0-9a-f]{2}){5})", out.lower())
        if m and m.group(1) != "00:00:00:00:00:00":
            return m.group(1)
    except FileNotFoundError:
        pass
    return None


def random_mac():
    """Rastgele, unicast + locally administered MAC üretir."""
    first = (random.randint(0x00, 0xFF) & 0xFE) | 0x02
    rest = [random.randint(0x00, 0xFF) for _ in range(5)]
    return ":".join(f"{b:02x}" for b in [first] + rest)


def set_mac(iface, mac):
    """Arayüzü kapat -> MAC ata -> arayüzü aç."""
    if not MAC_RE.match(mac):
        raise ValueError(f"Geçersiz MAC: {mac}")
    run(["ip", "link", "set", "dev", iface, "down"])
    try:
        run(["ip", "link", "set", "dev", iface, "address", mac])
    finally:
        run(["ip", "link", "set", "dev", iface, "up"])


# ---------------------------------------------------------------- durum dosyası
def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def save_state(state):
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def remember_original(iface):
    """Bu arayüz için orijinal MAC daha önce kaydedilmediyse kaydet."""
    state = load_state()
    if iface not in state:
        state[iface] = get_permanent_mac(iface) or get_mac(iface)
        save_state(state)
    return state[iface]


# ---------------------------------------------------------------- arayüz
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MAC Değiştirici")
        self.geometry("460x420")
        self.resizable(False, False)

        pad = {"padx": 14, "pady": 6}

        ttk.Label(self, text="Ağ arayüzü:").pack(anchor="w", **pad)
        self.iface_var = tk.StringVar()
        interfaces = list_interfaces()
        self.combo = ttk.Combobox(self, textvariable=self.iface_var,
                                  values=interfaces, state="readonly")
        if interfaces:
            # Wi-Fi arayüzünü (wl*) varsa öncelikli seç
            preferred = next((i for i in interfaces if i.startswith("wl")), interfaces[0])
            self.iface_var.set(preferred)
        self.combo.pack(fill="x", **pad)
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.refresh())

        frame = ttk.Frame(self)
        frame.pack(fill="x", **pad)
        ttk.Label(frame, text="Şu anki MAC:").grid(row=0, column=0, sticky="w")
        self.current_lbl = ttk.Label(frame, text="-", font=("monospace", 11, "bold"))
        self.current_lbl.grid(row=0, column=1, sticky="w", padx=10)
        ttk.Label(frame, text="Orijinal MAC:").grid(row=1, column=0, sticky="w", pady=4)
        self.orig_lbl = ttk.Label(frame, text="-", font=("monospace", 11))
        self.orig_lbl.grid(row=1, column=1, sticky="w", padx=10)
        ttk.Label(frame, text="Durum:").grid(row=2, column=0, sticky="w")
        self.status_lbl = ttk.Label(frame, text="-")
        self.status_lbl.grid(row=2, column=1, sticky="w", padx=10)

        btns = ttk.Frame(self)
        btns.pack(fill="x", **pad)
        self.change_btn = ttk.Button(btns, text="🎲  MAC'i Değiştir", command=self.on_change)
        self.change_btn.pack(side="left", expand=True, fill="x", padx=(0, 5), ipady=8)
        self.restore_btn = ttk.Button(btns, text="↩  Orijinale Dön", command=self.on_restore)
        self.restore_btn.pack(side="left", expand=True, fill="x", padx=(5, 0), ipady=8)

        ttk.Label(self, text="Günlük:").pack(anchor="w", padx=14)
        self.log = tk.Text(self, height=9, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True, padx=14, pady=(0, 12))

        self.refresh()
        self.write_log("Hazır. Orijinal MAC otomatik olarak kaydedilir.")

    # -- yardımcılar
    def write_log(self, msg):
        self.log.configure(state="normal")
        self.log.insert("end", f"[{time.strftime('%H:%M:%S')}] {msg}\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def refresh(self):
        iface = self.iface_var.get()
        if not iface:
            self.current_lbl.config(text="-")
            self.orig_lbl.config(text="-")
            self.status_lbl.config(text="Arayüz bulunamadı")
            return
        original = remember_original(iface)
        current = get_mac(iface)
        self.current_lbl.config(text=current)
        self.orig_lbl.config(text=original)
        if current == original:
            self.status_lbl.config(text="Orijinal adres kullanılıyor", foreground="#2e7d32")
        else:
            self.status_lbl.config(text="Sahte (değiştirilmiş) adres aktif", foreground="#c62828")

    def busy(self, state):
        s = "disabled" if state else "normal"
        self.change_btn.config(state=s)
        self.restore_btn.config(state=s)
        self.combo.config(state="disabled" if state else "readonly")
        self.update_idletasks()

    def apply(self, iface, mac, label):
        self.busy(True)
        try:
            old = get_mac(iface)
            set_mac(iface, mac)
            time.sleep(0.5)
            self.write_log(f"{iface}: {old} -> {get_mac(iface)} ({label})")
        except Exception as e:
            self.write_log(f"HATA: {e}")
            messagebox.showerror("Hata", str(e))
        finally:
            self.busy(False)
            self.refresh()

    # -- düğme olayları
    def on_change(self):
        iface = self.iface_var.get()
        if not iface:
            return
        remember_original(iface)  # değiştirmeden önce orijinal garanti altında
        self.apply(iface, random_mac(), "rastgele MAC atandı")

    def on_restore(self):
        iface = self.iface_var.get()
        if not iface:
            return
        original = load_state().get(iface)
        if not original:
            messagebox.showwarning("Uyarı", "Bu arayüz için kayıtlı orijinal MAC yok.")
            return
        if get_mac(iface) == original:
            self.write_log("Zaten orijinal MAC kullanılıyor.")
            return
        self.apply(iface, original, "orijinal MAC geri yüklendi")


if __name__ == "__main__":
    ensure_root()
    App().mainloop()

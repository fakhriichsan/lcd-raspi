#!/usr/bin/env python3
"""Putar GIF (atau tampilkan gambar) di LCD ST7789 240x240.

File ini memakai tes_lcd.py, jadi simpan keduanya di folder yang sama.

Pakai:
  python3 gif_lcd.py animasi.gif               layar terisi penuh, tepi dipotong
  python3 gif_lcd.py animasi.gif --muat        seluruh gambar terlihat, sisanya hitam
  python3 gif_lcd.py animasi.gif --putar 180   kalau gambarnya terbalik
  python3 gif_lcd.py animasi.gif --mhz 16      kalau gambarnya berbintik
"""
import argparse
import signal
import sys
import time

try:
    import numpy as np
    from PIL import Image, ImageOps, ImageSequence
except ImportError as err:
    sys.exit(f"Modul belum ada: {err.name}\n"
             "Jalankan: sudo apt install -y python3-pil python3-numpy")

from tes_lcd import UKURAN, Layar

MAKS_FRAME = 600    # sekitar 70 MB memori
SISI = (UKURAN, UKURAN)


def ke_rgb565(gambar):
    a = np.asarray(gambar, dtype=np.uint16)
    warna = ((a[..., 0] & 0xF8) << 8) | ((a[..., 1] & 0xFC) << 3) | (a[..., 2] >> 3)
    return warna.astype(">u2").tobytes()


def muat_frame(path, muat, putar):
    hasil = []
    with Image.open(path) as sumber:
        for frame in ImageSequence.Iterator(sumber):
            if len(hasil) == MAKS_FRAME:
                print(f"GIF terlalu panjang, hanya {MAKS_FRAME} frame pertama yang diputar")
                break
            jeda = frame.info.get("duration", 100) or 100
            rgba = frame.convert("RGBA")
            latar = Image.new("RGBA", rgba.size, "black")
            rgb = Image.alpha_composite(latar, rgba).convert("RGB")
            rgb = (ImageOps.pad if muat else ImageOps.fit)(rgb, SISI)
            if putar:
                rgb = rgb.rotate(-putar)
            hasil.append((ke_rgb565(rgb), jeda / 1000))
    return hasil


def putar_terus(layar, frame):
    batas = b"\x00\x00" + (UKURAN - 1).to_bytes(2, "big")
    layar.perintah(0x2A, batas)
    layar.perintah(0x2B, batas)
    berikut = time.monotonic()
    while True:
        for data, jeda in frame:
            layar.perintah(0x2C, data)
            berikut += jeda
            sisa = berikut - time.monotonic()
            if sisa > 0:
                time.sleep(sisa)
            else:
                berikut = time.monotonic()    # layar tertinggal, jangan mengejar
        if len(frame) == 1:
            signal.pause()


def main():
    p = argparse.ArgumentParser(description="Putar GIF di LCD ST7789 240x240")
    p.add_argument("file", help="file GIF, PNG atau JPG")
    p.add_argument("--muat", action="store_true", help="tampilkan utuh tanpa dipotong")
    p.add_argument("--putar", type=int, choices=(0, 90, 180, 270), default=0)
    p.add_argument("--mode", type=int, choices=(0, 3), default=3, help="mode SPI")
    p.add_argument("--mhz", type=float, default=32, help="kecepatan SPI")
    arg = p.parse_args()

    print("Menyiapkan gambar...")
    try:
        frame = muat_frame(arg.file, arg.muat, arg.putar)
    except FileNotFoundError:
        sys.exit(f"File tidak ditemukan: {arg.file}")
    except OSError as err:
        sys.exit(f"File tidak bisa dibuka sebagai gambar: {err}")

    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        layar = Layar(arg.mode, int(arg.mhz * 1_000_000))
    except FileNotFoundError:
        sys.exit("SPI belum aktif. Jalankan: sudo raspi-config nonint do_spi 0 && sudo reboot")

    print(f"Memutar {len(frame)} frame. Tekan Ctrl+C untuk berhenti.")
    try:
        putar_terus(layar, frame)
    except KeyboardInterrupt:
        print("\nSelesai.")
    finally:
        layar.tutup()


if __name__ == "__main__":
    main()

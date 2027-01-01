#!/usr/bin/env python3
"""Tes LCD IPS 240x240 ST7789 (7 pin, tanpa CS) di Raspberry Pi 3B.

Kabel (pin fisik): GND=20  VCC=17 (3,3V)  SCK=23  SDA=19
                   RES=22 (GPIO25)  DC=18 (GPIO24)  BLK=12 (GPIO18)

Pakai:
  python3 tes_lcd.py            merah, hijau, biru, bingkai, lalu putih penuh
  python3 tes_lcd.py --putih    langsung putih penuh, untuk mengukur
  python3 tes_lcd.py --mode 0   kalau layar tetap hitam di mode 3
"""
import argparse
import sys
import time

try:
    import spidev
    from gpiozero import OutputDevice
except ImportError as err:
    sys.exit(f"Modul belum ada: {err.name}\n"
             "Jalankan: sudo apt install -y python3-spidev python3-gpiozero python3-lgpio")

PIN_RES, PIN_DC, PIN_BLK = 25, 24, 18
UKURAN = 240
MERAH, HIJAU, BIRU, PUTIH, HITAM = 0xF800, 0x07E0, 0x001F, 0xFFFF, 0x0000


class Layar:
    def __init__(self, mode, hz):
        self.res = OutputDevice(PIN_RES, initial_value=True)
        self.dc = OutputDevice(PIN_DC)
        self.blk = OutputDevice(PIN_BLK)
        self.spi = spidev.SpiDev()
        self.spi.open(0, 0)
        self.spi.mode = mode
        self.spi.max_speed_hz = hz
        self._mulai()

    def perintah(self, kode, data=b""):
        self.dc.off()
        self.spi.writebytes2(bytes([kode]))
        if data:
            self.dc.on()
            self.spi.writebytes2(data)

    def _mulai(self):
        for nyala, jeda in ((True, 0.05), (False, 0.05), (True, 0.15)):
            self.res.value = nyala
            time.sleep(jeda)
        self.perintah(0x01)             # reset perangkat lunak
        time.sleep(0.15)
        self.perintah(0x11)             # keluar dari mode tidur
        time.sleep(0.12)
        self.perintah(0x3A, b"\x55")    # warna RGB565
        self.perintah(0x36, b"\x00")    # arah normal
        self.perintah(0x21)             # inversi, diperlukan panel IPS
        self.perintah(0x13)             # mode tampilan normal
        self.isi(HITAM)
        self.perintah(0x29)             # tampilan nyala
        time.sleep(0.05)
        self.blk.on()

    def kotak(self, x, y, w, h, warna):
        x2, y2 = x + w - 1, y + h - 1
        self.perintah(0x2A, x.to_bytes(2, "big") + x2.to_bytes(2, "big"))
        self.perintah(0x2B, y.to_bytes(2, "big") + y2.to_bytes(2, "big"))
        self.perintah(0x2C, warna.to_bytes(2, "big") * (w * h))

    def isi(self, warna):
        self.kotak(0, 0, UKURAN, UKURAN, warna)

    def bingkai(self):
        """Garis merah tepat di tepi area gambar, di atas latar putih."""
        self.isi(PUTIH)
        tebal = 3
        self.kotak(0, 0, UKURAN, tebal, MERAH)
        self.kotak(0, UKURAN - tebal, UKURAN, tebal, MERAH)
        self.kotak(0, 0, tebal, UKURAN, MERAH)
        self.kotak(UKURAN - tebal, 0, tebal, UKURAN, MERAH)

    def tutup(self):
        self.isi(HITAM)
        self.blk.off()
        self.spi.close()
        for pin in (self.res, self.dc, self.blk):
            pin.close()


def main():
    p = argparse.ArgumentParser(description="Tes LCD ST7789 240x240")
    p.add_argument("--putih", action="store_true", help="langsung putih penuh")
    p.add_argument("--mode", type=int, choices=(0, 3), default=3, help="mode SPI")
    p.add_argument("--mhz", type=float, default=16, help="kecepatan SPI")
    arg = p.parse_args()

    try:
        layar = Layar(arg.mode, int(arg.mhz * 1_000_000))
    except FileNotFoundError:
        sys.exit("SPI belum aktif. Jalankan: sudo raspi-config nonint do_spi 0 && sudo reboot")

    try:
        if not arg.putih:
            for nama, warna in (("MERAH", MERAH), ("HIJAU", HIJAU), ("BIRU", BIRU)):
                print(f"Layar seharusnya {nama}")
                layar.isi(warna)
                time.sleep(2)
            print("Layar seharusnya PUTIH dengan garis MERAH di keempat tepi")
            layar.bingkai()
            time.sleep(6)
        print("Putih penuh. Silakan diukur, tekan Ctrl+C kalau sudah selesai.")
        layar.isi(PUTIH)
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nSelesai.")
    finally:
        layar.tutup()


if __name__ == "__main__":
    main()

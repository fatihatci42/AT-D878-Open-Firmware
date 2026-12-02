#!/usr/bin/env python3
"""Build experimental package artifacts from a validated raw firmware image.

The generated CDD/CDI/SPI files are not validated against the manufacturer's
updater format and must not be treated as installable radio firmware.
"""

import sys
import os
import struct
import argparse
import zlib

APP_BASE_ADDR = 0x08004000
APP_FLASH_END_ADDR = 0x080F0000
RAM_BASE_ADDR = 0x20000000
RAM_SIZE = 96 * 1024
MAX_FW_SIZE = APP_FLASH_END_ADDR - APP_BASE_ADDR

def build_package(bin_path, output_dir, version_str="V4.00_OPEN"):
    if not os.path.exists(bin_path):
        raise FileNotFoundError(f"Binary bulunamadı: {bin_path}")

    with open(bin_path, "rb") as f:
        raw_bin = f.read()

    size = len(raw_bin)
    print(f"[*] Kaynak Binary Yüklendi: {bin_path} ({size} byte / {size/1024:.2f} KB)")

    if size < 8:
        raise ValueError("Firmware imajı vektör tablosunu içerecek kadar büyük değil.")
    if size > MAX_FW_SIZE:
        raise ValueError(f"HATA: Firmware boyutu izin verilen {MAX_FW_SIZE} byte sınırını aşıyor!")

    # Validate the linked application image before producing package artifacts.
    sp, reset = struct.unpack("<II", raw_bin[:8])
    print(f"[*] Initial SP: 0x{sp:08X}, Reset Handler: 0x{reset:08X}")
    reset_address = reset & ~1
    valid_sp = RAM_BASE_ADDR <= sp <= RAM_BASE_ADDR + RAM_SIZE and sp % 8 == 0
    valid_reset = (
        reset & 1
        and APP_BASE_ADDR <= reset_address < APP_BASE_ADDR + size
        and reset_address < APP_FLASH_END_ADDR
    )
    if not valid_sp:
        raise ValueError(f"Geçersiz başlangıç stack pointer'ı: 0x{sp:08X}.")
    if not valid_reset:
        raise ValueError(f"Geçersiz Thumb Reset Handler adresi: 0x{reset:08X}.")

    os.makedirs(output_dir, exist_ok=True)
    base_name = f"D878UVII_{version_str}"
    cdd_file = os.path.join(output_dir, f"{base_name}.CDD")
    cdi_file = os.path.join(output_dir, f"{base_name}.CDI")
    spi_file = os.path.join(output_dir, f"{base_name}.spi")

    # 2. CDD Dosyası (Doğrudan ham binary payload)
    with open(cdd_file, "wb") as f:
        f.write(raw_bin)
    print(f"[+] Üretildi: {cdd_file} ({size} byte)")

    # 3. CDI Dosyası (Metadata / İndeks)
    # CDI formatı: 278 byte uzunluğunda açıklayıcı başlık
    cdi_payload = bytearray(278)
    name_entry = b"D878UV_1G.bin"
    cdi_payload[:len(name_entry)] = name_entry
    # Offset 0xF0 civarına boyut ve imza parametreleri
    struct.pack_into("<I", cdi_payload, 0xF0, size)
    struct.pack_into("<I", cdi_payload, 0xF4, APP_BASE_ADDR)
    with open(cdi_file, "wb") as f:
        f.write(cdi_payload)
    print(f"[+] Üretildi: {cdi_file} (278 byte)")

    # 4. SPI Tanımlayıcı Dosyası (51 Byte model imzası)
    # Format: "      @6      D878UV2 V100D878UV2         V100     "
    spi_payload = b"      @6      D878UV2 V100D878UV2         V100     "
    with open(spi_file, "wb") as f:
        f.write(spi_payload[:51])
    print(f"[+] Üretildi: {spi_file} (51 byte)")

    print("\n[OK] Deneysel paket dosyaları oluşturuldu (üretici updater biçimi doğrulanmadı).")
    print(f"    Paket Dizini: {output_dir}")

def main():
    parser = argparse.ArgumentParser(description="AnyTone Open Firmware Package Builder")
    parser.add_argument("binary", help="Derlenen at_d878_fw.bin dosyasının yolu")
    parser.add_argument("-o", "--outdir", default="./output_package", help="Çıktı klasörü")
    parser.add_argument("-v", "--version", default="V4.00_OPEN", help="Paket sürüm etiketi")
    args = parser.parse_args()

    build_package(args.binary, args.outdir, args.version)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        main()
    else:
        print("Kullanım: python make_firmware_pkg.py <firmware.bin> [-o cikti_klasoru]")

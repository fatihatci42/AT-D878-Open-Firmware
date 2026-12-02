#!/usr/bin/env python3
"""
AT-D878 Open Firmware Automated Build System
ARM GCC Toolchain kullanarak tüm C ve Assembly dosyalarını derler,
bağlar (linking), .bin oluşturur ve .CDD/.CDI paketini hazır eder.
"""

import os
import re
import sys
import hashlib
import subprocess
import shutil

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BUILD_DIR = os.path.join(PROJECT_ROOT, "build")
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "output_firmware")

TOOLCHAIN_BIN = r"C:\Program Files\Arm\GNU Toolchain mingw-w64-x86_64-arm-none-eabi\bin"


def resolve_tool(name):
    bundled_path = os.path.join(TOOLCHAIN_BIN, f"{name}.exe")
    return bundled_path if os.path.isfile(bundled_path) else shutil.which(name)


CC = resolve_tool("arm-none-eabi-gcc")
OBJCOPY = resolve_tool("arm-none-eabi-objcopy")
SIZE = resolve_tool("arm-none-eabi-size")

# Include Dizinleri
INCLUDES = []
for dirpath, _, filenames in os.walk(os.path.join(PROJECT_ROOT, "firmware")):
    if any(name.endswith(".h") for name in filenames):
        INCLUDES.append(dirpath)

# Kaynak Dosyaları
SOURCES = []
for dirpath, _, filenames in os.walk(os.path.join(PROJECT_ROOT, "firmware")):
    if os.path.basename(dirpath) == "src":
        SOURCES.extend(
            os.path.join(dirpath, filename)
            for filename in sorted(filenames)
            if filename.endswith(".c")
        )
SOURCES.sort()

LINKER_SCRIPT = os.path.join(PROJECT_ROOT, "firmware", "core", "gd32f303vgt6.ld")
SCT3258_BOOT_SHA256 = "743515b9f7cd90737c1fff29b652b7558bc5a56487ec38df4fdea8877e7a619a"

CFLAGS = [
    "-mcpu=cortex-m4",
    "-mthumb",
    "-mfpu=fpv4-sp-d16",
    "-mfloat-abi=hard",
    "-Og",
    "-g3",
    "-Wall",
    "-fdata-sections",
    "-ffunction-sections",
    "-fno-common",
    "-fno-exceptions",
    "-DGD32F303",
    "-DGD32F303VGT6",
]

LDFLAGS = [
    "-mcpu=cortex-m4",
    "-mthumb",
    "-mfpu=fpv4-sp-d16",
    "-mfloat-abi=hard",
    f"-T{LINKER_SCRIPT}",
    "-Wl,--gc-sections",
    "--specs=nano.specs",
    "--specs=nosys.specs",
    "-lm",
    "-lc",
]

def verify_sct3258_boot_block():
    stock = os.path.join(
        PROJECT_ROOT, "tools", "firmware_analyzer",
        "D878UVII PLUS V4.00 official release 250815",
        "D878UVII_V4.00 FW", "D878UVII_V4.00_20250725.CDD",
    )
    fallback = os.path.join(PROJECT_ROOT, "tools", "firmware_analyzer", "D878UVII_V4.00 FW", "D878UVII_V4.00_20250725.CDD")
    stock = stock if os.path.isfile(stock) else fallback
    if not os.path.isfile(stock):
        print("[!] SCT3258 boot bloğu doğrulanamadı: stok CDD bulunamadı")
        return False

    header = os.path.join(
        PROJECT_ROOT, "firmware", "drivers", "include", "sct3258_boot_blob.h"
    )
    radiofoundry_path = os.path.join(PROJECT_ROOT, "tools", "radiofoundry")
    if radiofoundry_path not in sys.path:
        sys.path.insert(0, radiofoundry_path)
    try:
        from rfoundry.modemboot import find
        with open(stock, "rb") as stock_file:
            block = find(stock_file.read())
        embedded_block = read_embedded_sct3258_boot_block(header)
        if embedded_block != block:
            raise ValueError("Gömülü SCT3258 boot bloğu stok CDD ile eşleşmiyor")
        if hashlib.sha256(embedded_block).hexdigest() != SCT3258_BOOT_SHA256:
            raise ValueError("Gömülü SCT3258 boot bloğunun SHA-256 imzası geçersiz")
    except Exception as exc:
        print(f"[!] SCT3258 boot bloğu doğrulanamadı: {exc}")
        return False

    print(f"[+] SCT3258 boot bloğu gömülü veriyle doğrulandı: SHA-256; {len(block)} byte")
    return True


def read_embedded_sct3258_boot_block(header_path):
    try:
        with open(header_path, "r", encoding="ascii") as header_file:
            header_text = header_file.read()
    except UnicodeDecodeError as exc:
        raise ValueError("SCT3258 boot bloğu başlığı ASCII kaynak dosyası değil") from exc
    match = re.search(
        r"SCT3258_BOOT_BLOB\[2048\]\s*=\s*\{(.*?)\};",
        header_text,
        re.DOTALL,
    )
    if not match:
        raise ValueError("Gömülü SCT3258 boot bloğu kaynak başlığında bulunamadı")
    block = bytes(
        int(value, 16)
        for value in re.findall(r"0x([0-9A-Fa-f]{2})", match.group(1))
    )
    if len(block) != 2048:
        raise ValueError(f"Gömülü SCT3258 boot bloğu boyutu geçersiz: {len(block)} byte")
    return block


def build():
    print("=" * 60)
    print("AT-D878 OPEN FIRMWARE BUILD ENGINE")
    print("=" * 60)
    if not verify_sct3258_boot_block():
        return False

    required_tools = {"compiler": CC, "objcopy": OBJCOPY, "size": SIZE}
    missing_tools = [name for name, tool in required_tools.items() if not tool]
    if missing_tools:
        print(f"[!] Gerekli ARM araçları bulunamadı: {', '.join(missing_tools)}")
        return False

    os.makedirs(BUILD_DIR, exist_ok=True)

    # 1. Her C dosyasını derle (.o)
    objects = []
    inc_flags = [f"-I{inc}" for inc in INCLUDES]

    for src in SOURCES:
        if not os.path.exists(src):
            print(f"[!] Hata: Dosya eksik: {src}")
            return False

        obj_name = os.path.splitext(os.path.basename(src))[0] + ".o"
        obj_path = os.path.join(BUILD_DIR, obj_name)
        objects.append(obj_path)

        cmd = [CC] + CFLAGS + inc_flags + ["-c", src, "-o", obj_path]
        print(f"[*] Derleniyor: {os.path.basename(src)}...")
        res = subprocess.run(cmd)
        if res.returncode != 0:
            print(f"[!] Derleme Hatası: {src}")
            return False

    # 2. Bağla (Linking -> ELF)
    elf_path = os.path.join(BUILD_DIR, "at_d878_fw.elf")
    map_path = os.path.join(BUILD_DIR, "at_d878_fw.map")
    link_cmd = [CC] + LDFLAGS + [f"-Wl,-Map={map_path}"] + objects + ["-o", elf_path]

    print("\n[*] Bağlanıyor (Linking ELF)...")
    res = subprocess.run(link_cmd)
    if res.returncode != 0:
        print("[!] Link Hatası!")
        return False

    # 3. Boyut Raporu
    print("\n[*] Bellek Kullanım Raporu:")
    res = subprocess.run([SIZE, elf_path])
    if res.returncode != 0:
        print("[!] Firmware boyut raporu alınamadı.")
        return False

    # 4. Binary (.bin) Çıkart
    bin_path = os.path.join(BUILD_DIR, "at_d878_fw.bin")
    res = subprocess.run([OBJCOPY, "-O", "binary", elf_path, bin_path])
    if res.returncode != 0:
        print("[!] Firmware binary oluşturulamadı.")
        return False
    print(f"[+] Ham Binary Üretildi: {bin_path} ({os.path.getsize(bin_path)} byte)")

    # 5. AnyTone .CDD / .CDI / .spi Paketini Üret
    print("\n[*] USB Firmware Güncelleme Paketi Paketleniyor...")
    packager_script = os.path.join(PROJECT_ROOT, "tools", "firmware_analyzer", "make_firmware_pkg.py")
    pkg_cmd = [sys.executable, packager_script, bin_path, "-o", OUTPUT_DIR, "-v", "V4.00_OPEN_ALPHA"]
    pkg_result = subprocess.run(pkg_cmd)
    if pkg_result.returncode != 0:
        print("[!] Firmware paketleme başarısız!")
        return False

    return True

if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--verify-sct3258-boot-block":
        success = verify_sct3258_boot_block()
    else:
        success = build()
    if not success:
        sys.exit(1)

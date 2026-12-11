# TA2VIP — AT-D878UV II Plus ARM Cortex-M4F Hardware Simulator

**Bilingual Web Emulator (TR / EN) • Apache License 2.0**

A standalone, browser-based **ARM Cortex-M4F (Thumb-1 / Thumb-2)** hardware emulator for the AT-D878UV II Plus VHF/UHF DMR handheld transceiver architecture. Runs completely client-side in your browser with zero hardcoded UI — it executes real machine code from any `.CDD` or `.bin` firmware you load locally.

> **Disclaimer / Yasal Uyarı:** This repository contains **only** the open-source emulator and helper scripts licensed under **Apache-2.0**. No proprietary firmware, icon/font packs, codeplugs, or copyrighted vendor assets are included. Files loaded in the browser stay 100% on your local machine.

---

## Features / Özellikler

- **Language Switcher (TR / EN):** Switch between **Türkçe** and **English** live from the top bar (`localStorage` persisted).
- **CPU:** Real ARM Cortex-M4F (Thumb-1 + Thumb-2) interpreter with SysTick, PendSV, NVIC, TIM, EXTI, IT blocks, and online debugger (Step 1 / 100 / 10K, Breakpoints, Registers, Live Disassembly).
- **Display:** ST7735S 160×128 RGB565 8-bit parallel bus (`PE7..14`, `PB10..13`) + TIM8 CH2 backlight PWM.
- **Storage:** 256 MB (2 Gbit / 2048-block × 64-page × 2048+64 byte) SPI NAND (`PB8/PB14/PB15/PA15`) supporting `0x9F`, `0x0F`, `0x13`, `0x03/0x0B/0x3B`, `0x02/0x84`, `0x10`, `0xD8`.
- **RF & Baseband:** AT1846S 3-wire SPI (`PB3/PB4/PB5`), SCT3258 Intel HPI (`GPIOD`) + UART3 TX monitor, BK1080 FM I2C (`PB6/PB7`).
- **Controls & Sensors:** Keypad matrix, rotary channel encoder (`PC8/PC9 EXTI8`), side keys (`PTT`, `PF1..PF3`), ADC DMA (Battery / RSSI / Audio), RTC + Backup domain registers, Virtual GPS (`USART1` NMEA).

---

## Quick Start / Hızlı Başlangıç

### Option 1: GitHub Pages (Static Web)
1. Push this folder to a GitHub repository (`main` branch).
2. Enable **Settings → Pages → Source: GitHub Actions**; [pages.yml](.github/workflows/pages.yml) deploys `index.html` automatically.
3. Open the GitHub Pages URL, choose **TR** or **EN**, and load your own `.CDD` / `.bin` firmware and optional 256 MB `.spi` NAND dump via the top buttons.

### Option 2: Local Runner (Windows / Node.js)
1. Run `start-sim.cmd` (or `node serve.cjs`).
2. Optionally pass your local firmware and NAND paths via environment variables for automatic loading:
   ```powershell
   $env:D878_FW_PATH="C:\path\to\your_firmware.CDD"
   $env:D878_NAND_PATH="C:\path\to\your_nand_256mb.spi"
   node serve.cjs
   ```

### Optional: Build a 256 MB Pre-Initialized SPI NAND Image
If you have your own icon/font pack directory (`.CDI` + `.CDD`) and firmware `.CDD`:
```powershell
node init_nand_image.cjs --icon-dir "C:\path\to\ICON_DIR" --fw "C:\path\to\firmware.CDD" --out nand_256mb.spi
```

---

## License / Lisans

Licensed under the **Apache License, Version 2.0** — Copyright 2026 **TA2VIP**. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

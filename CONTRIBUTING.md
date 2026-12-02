# Contributing to AT-D878 Open Firmware Project

Thank you for your interest in contributing to the **AnyTone AT-D878 Open Firmware & AT-D878 Studio** project!

This project is an open-source initiative dedicated to providing modern, transparent, and modular firmware and programming software for the AnyTone AT-D878 series (starting with AT-D878UVII Plus / D878UV2A-BORD).

---

## Safety and Validation Limits

This firmware is experimental and has not been validated on a physical radio. The linker targets `0x08004000` based on a project memory-map assumption; contributors must not describe it as a verified device layout or recovery guarantee.
1. **No radio writes:** The desktop flasher rejects real writes until target-specific protocol, compatibility, and recovery behavior are validated.
2. **Test limitations:** The Unicorn sandbox is a partial CPU/MMIO model, not a radio or LCD hardware simulator. Its results are not hardware validation.
3. **No proprietary codec redistribution:** Do NOT commit proprietary AMBE+2 codec blobs.

---

## 🚀 How to Contribute

1. **Fork the Repository:** Create your own branch (`git checkout -b feature/amazing-feature`).
2. **Develop & Test:**
   - Firmware changes: Verify compilation with `arm-none-eabi-gcc`.
   - Studio/Desktop changes: Run the Python unit tests and test the relevant local UI/CPU-analysis behavior. Do not treat simulator results as hardware tests.
3. **Commit your changes:** Write clear, concise commit messages.
4. **Open a Pull Request:** Describe the problem solved and test evidence.

---

## 📬 Contact & Ham Radio Community

- **Project Initiator:** TA5THK (Fatih ATCI)
- **License:** GNU General Public License v3.0 (GPL-3.0)

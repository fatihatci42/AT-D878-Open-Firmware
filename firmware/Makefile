# ==============================================================================
# Makefile - AnyTone AT-D878UVII Plus Open Source Firmware
# Target MCU: GD32F303VGT6 (ARM Cortex-M4 @ 120 MHz, 1MB Flash, 96KB SRAM)
# Callsign:   TA5THK / Fatih ATCI
# ==============================================================================

PYTHON  := python
.PHONY: all package clean

all package:
	$(PYTHON) ../scripts/build.py

clean:
	$(PYTHON) -c "import shutil; shutil.rmtree('../build', ignore_errors=True)"

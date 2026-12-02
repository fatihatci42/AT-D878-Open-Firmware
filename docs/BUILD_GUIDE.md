# AT-D878 Open Firmware - Derleme Kılavuzu

**Platform:** Windows (öncelikli), Linux, macOS  
**Durum:** Deneysel build akışı; donanımda doğrulanmadı

---

## 1. Gerekli Araçlar

### 1.1. Toolchain
- **ARM GCC Toolchain:** `arm-none-eabi-gcc` (12.x veya üzeri)
  - İndir: https://developer.arm.com/downloads/-/gnu-rm
- **Python 3.10+:** Script'ler ve CPS geliştirme için
- **Stock firmware reference:** Kendi AT-D878 stok `.CDD` dosyanız; SCT3258 boot bloğu karşılaştırması için yerel olarak gerekir.

### 1.2. Debug Araçları
- **OpenOCD:** GD32F303 SWD debug desteği
- **ST-Link V2** veya uyumlu SWD probe
- **PuTTY / Tera Term:** Seri port debug

### 1.3. Analiz Araçları
- **Wireshark + USBPcap:** USB protokol analizi
- **Logic Analyzer:** SPI/I2C/UART sinyal analizi (Saleae veya uyumlu)
- **Sigrok / PulseView:** Açık kaynak logic analyzer yazılımı

### 1.4. RF Test Ekipmanları
- **Dummy Load:** 50Ω, min. 10W
- **RF Güç Metre:** Çıkış gücü doğrulama
- **Frekans Sayıcı:** Frekans doğruluğu ölçümü
- **SWR Metre:** Anten uyumu kontrolü

---

## 2. Ortam Kurulumu (Windows)

```powershell
# 1. ARM GCC Toolchain kurulumu
# https://developer.arm.com/downloads/-/gnu-rm adresinden indirin
# PATH'e ekleyin: C:\Program Files (x86)\GNU Arm Embedded Toolchain\bin

# 2. Python kurulumu
winget install Python.Python.3.12

# 3. Git kurulumu (zaten kurulu değilse)
winget install Git.Git

# 6. Doğrulama
arm-none-eabi-gcc --version
arm-none-eabi-objcopy --version
arm-none-eabi-size --version
python --version
```

---

## 3. Proje Derleme

```powershell
# Depo kökünden:
cd firmware
.\build.ps1

# GNU Make yüklüyse:
make
```

Her iki komut da ortak `scripts/build.py` akışını çağırır. ARM GCC, `arm-none-eabi-objcopy`, `arm-none-eabi-size`, Python ve yerel bir AT-D878 stok `.CDD` referansı gerekir. Build, gömülü SCT3258 boot bloğunu stok dosyadaki blokla karşılaştırır ve eşleşme yoksa durur.

Çıktılar depo kökündeki `build/` ve `output_firmware/` dizinlerine yazılır. `.CDD`, `.CDI` ve `.spi` çıktıları deneysel dosyalardır; üretici güncelleyicisiyle uyumlulukları doğrulanmamıştır ve telsize yüklenmemelidir. Başarılı build, donanım uyumluluğu veya güvenli çalışma kanıtı değildir.

---

## 4. Yazılım Testleri

Depo kökünden host-side unit testlerini çalıştırın:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

Bu testler paket vektör doğrulamasını, flash bölgesi sınırlarını ve gömülü SCT3258 boot bloğu parmak izini kapsar. Telsiz, RF, LCD zamanlaması veya donanım uyumluluğunu test etmez.

---

## 5. CPS Geliştirme Ortamı (AT-D878 Studio)

```powershell
# Sanal ortam oluşturma
cd desktop/at_d878_studio
python -m venv venv
venv\Scripts\activate

# Bağımlılıklar
pip install -r requirements.txt

# Çalıştırma
python main.py
```

---

## 6. Güvenlik Kontrol Listesi

Derleme ve test öncesi her zaman kontrol edin:

- [ ] Orijinal firmware yedeklendi mi?
- [ ] Orijinal codeplug yedeklendi mi?
- [ ] Dummy load bağlı mı? (RF testleri için)
- [ ] Pil şarj seviyesi yeterli mi?
- [ ] Debug seri port bağlı mı?
- [ ] Kurtarma yöntemi doğrulandı mı?

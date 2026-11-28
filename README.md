# 🧹 DistroClean

**DistroClean**, tüm Linux dağıtımlarında (Arch, Debian, Ubuntu, Fedora, openSUSE, Alpine, Void, CachyOS vb.) sıfır bağımlılıkla çalışan, akıllı ve güvenli bir sistem temizleme ve bakım aracıdır.

---

## 🌟 Öne Çıkan Özellikler

- **Çapraz Dağıtım Desteği (Cross-Distro):** `/etc/os-release` ve kurulu paket araçlarını otomatik algılar.
- **Sıfır Harici Bağımlılık (Zero-Dependency):** Saf Python 3 standart kütüphanesiyle yazılmıştır (`pip` veya harici paket gerekmez).
- **Güvenli Temizlik:** Asla çalışan kritik sistem dosyalarını bozmaz; sadece önbellekleri, eski günlükleri ve gereksiz kalıntıları hedefler.
- **Dry-Run (Önizleme) Desteği:** Hiçbir şeyi silmeden önce tam olarak ne kadar disk alanı kazanılabileceğini renkli tabloda gösterir.
- **Esnek Modlar:** Sadece paketleri, sadece kullanıcı önbelleğini veya tarayıcı önbelleklerini temizleyebilme seçenekleri.

---

## 📦 Desteklenen Bileşenler

| Kategori | Hedef | Desteklenen Dağıtımlar / Araçlar |
| :--- | :--- | :--- |
| **Paket Yöneticileri** | Paket indirme ve metadata önbellekleri | `pacman` / `paccache` (Arch/CachyOS), `apt` (Debian/Ubuntu), `dnf` (Fedora/RHEL), `zypper` (openSUSE) |
| **Sistem Günlükleri** | `journalctl` log vakumlaması (100MB sınır) | Tüm `systemd` tabanlı dağıtımlar |
| **Kullanıcı Önbelleği** | Küçük resimler (Thumbnails) & Çöp Kutusu (Trash) | XDG standardı destekleyen tüm masaüstleri (GNOME, KDE, XFCE vb.) |
| **Geliştirici Önbelleği** | Pip, Yarn/NPM önbellekleri, Crash raporları | Tüm ortamlar |
| **Universal Paketler** | Kullanılmayan runtime ve bağımlılıklar | `flatpak` |
| **Tarayıcı Önbelleği** | Chrome, Chromium, Firefox, Brave önbellekleri | İsteğe bağlı (`--include-browsers`) |

---

## 🚀 Hızlı Başlangıç

### 1. Doğrudan Çalıştırma
```bash
# Sadece tarama yapıp rapor görmek için:
python3 distroclean.py

# Temizliği başlatmak için (onay sorar):
python3 distroclean.py --clean

# Onay sormadan temizlemek için:
python3 distroclean.py --clean -y

# Sadece root gerektirmeyen kullanıcı önbelleklerini temizlemek için:
python3 distroclean.py --clean --only-user

# Tarayıcı önbelleklerini de dahil etmek için:
python3 distroclean.py --scan --include-browsers
```

### 2. Sisteme Kurulum (Opsiyonel)
Terminalin her yerinden `distroclean` yazarak çalıştırmak için:
```bash
chmod +x install.sh
./install.sh
```
*(Dosyayı `~/.local/bin/distroclean` konumuna bağlar.)*

---

## 🛡️ Güvenlik Felsefesi
- `DistroClean`, Arch tabanlı sistemlerde varsa `paccache -rk2` komutunu kullanarak acil bir durumda geri alma (rollback) yapabilmeniz için en son 2 paket sürümünü saklar.
- Sistem loglarını tamamen silmek yerine `journalctl --vacuum-size=100M` ile güvenli bir boyuta indirir.
- Tarayıcı temizliğinde şifreler, geçmiş veya çerezler silinmez; yalnızca `~/.cache` altındaki geçici render/görsel önbellekleri temizlenir.

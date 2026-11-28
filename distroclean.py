#!/usr/bin/env python3
"""
DistroClean - Universal & Safe Linux System Maintenance & Cleaner
Designed for all Linux distributions with ZERO external dependencies.
Pure Python 3 standard library.
"""

import os
import sys
import shutil
import subprocess
import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Any

VERSION = "1.1.0"

# ANSI Renk Kodları (Terminal renklendirme)
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    RED = "\033[31m"
    WHITE = "\033[37m"

    @classmethod
    def disable_if_no_color(cls):
        if not sys.stdout.isatty() or os.environ.get("NO_COLOR"):
            for attr in dir(cls):
                if not attr.startswith("__") and isinstance(getattr(cls, attr), str):
                    setattr(cls, attr, "")

Colors.disable_if_no_color()


def format_size(bytes_size: int) -> str:
    """Byte boyutunu okunabilir formata (B, KB, MB, GB) çevirir."""
    if bytes_size <= 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    size = float(bytes_size)
    while size >= 1024.0 and i < len(units) - 1:
        size /= 1024.0
        i += 1
    return f"{size:.2f} {units[i]}"


def get_dir_size(path: Path) -> int:
    """Verilen dizinin toplam boyutunu hesaplar (Sembolik linkleri ve erişilemeyen dosyaları atlar)."""
    if not path.exists():
        return 0
    if path.is_file():
        try:
            return path.stat().st_size
        except (PermissionError, FileNotFoundError):
            return 0
    total = 0
    try:
        for entry in os.scandir(path):
            try:
                if entry.is_file(follow_symlinks=False):
                    total += entry.stat().st_size
                elif entry.is_dir(follow_symlinks=False):
                    total += get_dir_size(Path(entry.path))
            except (PermissionError, FileNotFoundError):
                continue
    except (PermissionError, FileNotFoundError):
        pass
    return total


class DistroDetector:
    """Sistemdeki dağıtımı, paket yöneticisini ve kurulu araçları tespit eder."""

    def __init__(self):
        self.os_info = self._read_os_release()
        self.distro_name = self.os_info.get("PRETTY_NAME", self.os_info.get("NAME", "Linux"))
        self.distro_id = self.os_info.get("ID", "").lower()
        self.id_like = self.os_info.get("ID_LIKE", "").lower().split()
        self.package_manager = self._detect_pkg_manager()
        self.has_systemd = shutil.which("systemctl") is not None
        self.has_journalctl = shutil.which("journalctl") is not None
        self.has_flatpak = shutil.which("flatpak") is not None
        self.has_docker = shutil.which("docker") is not None
        self.has_podman = shutil.which("podman") is not None

    def _read_os_release(self) -> Dict[str, str]:
        info = {}
        paths = ["/etc/os-release", "/usr/lib/os-release"]
        for p in paths:
            if os.path.exists(p):
                try:
                    with open(p, "r", encoding="utf-8") as f:
                        for line in f:
                            line = line.strip()
                            if "=" in line and not line.startswith("#"):
                                k, v = line.split("=", 1)
                                info[k.strip()] = v.strip().strip('"\'')
                    break
                except Exception:
                    pass
        return info

    def _detect_pkg_manager(self) -> Optional[str]:
        managers = [
            ("pacman", ["arch", "cachyos", "manjaro", "endeavouros", "artix", "garuda"]),
            ("apt", ["debian", "ubuntu", "pop", "mint", "elementary", "kali", "zorin"]),
            ("dnf", ["fedora", "rhel", "centos", "rocky", "almalinux"]),
            ("zypper", ["opensuse", "suse", "tumbleweed", "leap"]),
            ("apk", ["alpine"]),
            ("xbps-install", ["void"]),
        ]
        for mgr, distros in managers:
            if self.distro_id in distros or any(d in self.id_like for d in distros):
                if shutil.which(mgr):
                    return mgr

        for mgr, _ in managers:
            if shutil.which(mgr):
                return mgr

        return None


class CleanTarget:
    """Temizlenecek hedef bileşenin temel sınıfı."""
    def __init__(self, key: str, name: str, category: str, description: str, requires_root: bool = False):
        self.key = key
        self.name = name
        self.category = category
        self.description = description
        self.requires_root = requires_root
        self.size_bytes = 0
        self.available = False
        self.is_command_only = False

    def scan(self) -> int:
        raise NotImplementedError

    def clean(self) -> Tuple[bool, str]:
        raise NotImplementedError

    def to_dict(self) -> Dict[str, Any]:
        return {
            "key": self.key,
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "requires_root": self.requires_root,
            "size_bytes": self.size_bytes,
            "size_human": format_size(self.size_bytes) if not self.is_command_only else "Command-based",
            "available": self.available,
        }


class DirectoryTarget(CleanTarget):
    """Bir dizin içeriğini temizleyen hedef."""
    def __init__(self, key: str, name: str, category: str, description: str, path: Path, requires_root: bool = False):
        super().__init__(key, name, category, description, requires_root)
        self.path = path
        self.is_command_only = False

    def scan(self) -> int:
        if self.path.exists():
            self.available = True
            self.size_bytes = get_dir_size(self.path)
        else:
            self.available = False
            self.size_bytes = 0
        return self.size_bytes

    def clean(self) -> Tuple[bool, str]:
        if not self.path.exists():
            return True, "Dizin mevcut değil (zaten temiz)."
        try:
            for item in self.path.iterdir():
                try:
                    if item.is_file() or item.is_symlink():
                        item.unlink()
                    elif item.is_dir():
                        shutil.rmtree(item)
                except Exception as e:
                    return False, f"Silinemedi ({item.name}): {e}"
            return True, "Başarıyla temizlendi."
        except Exception as e:
            return False, f"Hata: {e}"


class CommandTarget(CleanTarget):
    """Sistem komutu çalıştıran hedef."""
    def __init__(self, key: str, name: str, category: str, description: str, 
                 clean_cmd: List[str], size_calculator=None, requires_root: bool = False):
        super().__init__(key, name, category, description, requires_root)
        self.clean_cmd = clean_cmd
        self.size_calculator = size_calculator
        self.is_command_only = size_calculator is None

    def scan(self) -> int:
        if self.size_calculator:
            try:
                self.size_bytes = self.size_calculator()
                self.available = self.size_bytes > 0
            except Exception:
                self.size_bytes = 0
                self.available = False
        else:
            self.available = True
            self.size_bytes = 0
        return self.size_bytes

    def clean(self) -> Tuple[bool, str]:
        cmd = list(self.clean_cmd)
        if self.requires_root and os.geteuid() != 0:
            cmd = ["sudo"] + cmd
        try:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if res.returncode == 0:
                return True, "Komut başarıyla tamamlandı."
            err = res.stderr.strip() or res.stdout.strip()
            return False, f"Çıkış kodu {res.returncode}: {err}"
        except Exception as e:
            return False, f"Çalıştırılamadı: {e}"


class DistroCleanApp:
    def __init__(self, include_browsers: bool = False, include_devtools: bool = False, include_containers: bool = False):
        self.detector = DistroDetector()
        self.include_browsers = include_browsers
        self.include_devtools = include_devtools
        self.include_containers = include_containers
        self.targets: List[CleanTarget] = []
        self._register_targets()

    def _register_targets(self):
        home = Path.home()

        # 1. KULLANICI ÖNBELLEKLERİ
        self.targets.append(DirectoryTarget(
            key="thumbnails",
            name="Küçük Resim Önbelleği (Thumbnails)",
            category="Kullanıcı",
            description="Dosya yöneticilerinin oluşturduğu resim/video önizleme önbelleği",
            path=home / ".cache" / "thumbnails",
            requires_root=False
        ))

        self.targets.append(DirectoryTarget(
            key="trash",
            name="Kullanıcı Çöp Kutusu (Trash)",
            category="Kullanıcı",
            description="Çöp kutusunda bekleyen ve silinmiş dosyalar",
            path=home / ".local" / "share" / "Trash",
            requires_root=False
        ))

        self.targets.append(DirectoryTarget(
            key="crash_reports",
            name="Hata Raporları (Crash Dumps)",
            category="Kullanıcı",
            description="Kullanıcı düzeyindeki kilitlenme ve core dump dökümleri",
            path=home / ".cache" / "crash",
            requires_root=False
        ))

        # 2. GELİŞTİRİCİ ARAÇLARI ÖNBELLEKLERİ (Node/Pip/Cargo/Go)
        if self.include_devtools:
            dev_caches = [
                ("pip_cache", "Python Pip İndirme Önbelleği", home / ".cache" / "pip"),
                ("npm_cache", "Node.js (NPM/Yarn) Önbelleği", home / ".cache" / "yarn"),
                ("cargo_cache", "Rust Cargo Git & Paket İndirmeleri", home / ".cargo" / "registry" / "cache"),
                ("go_cache", "Go Dili Derleme & Modül Önbelleği", home / ".cache" / "go-build"),
            ]
            for key, name, path in dev_caches:
                if path.exists():
                    self.targets.append(DirectoryTarget(
                        key=key,
                        name=name,
                        category="Geliştirici",
                        description=f"{path} dizinindeki araç önbelleği",
                        path=path,
                        requires_root=False
                    ))

        # 3. TARAYICI ÖNBELLEKLERİ
        if self.include_browsers:
            browser_paths = [
                ("chrome_cache", "Google Chrome Web Önbelleği", home / ".cache" / "google-chrome"),
                ("chromium_cache", "Chromium Web Önbelleği", home / ".cache" / "chromium"),
                ("firefox_cache", "Mozilla Firefox Web Önbelleği", home / ".cache" / "mozilla" / "firefox"),
                ("brave_cache", "Brave Tarayıcı Web Önbelleği", home / ".cache" / "BraveSoftware"),
            ]
            for key, name, path in browser_paths:
                if path.exists():
                    self.targets.append(DirectoryTarget(
                        key=key,
                        name=name,
                        category="Tarayıcı",
                        description=f"{name} (Çerezler ve oturumlar korunur)",
                        path=path,
                        requires_root=False
                    ))

        # 4. PAKET YÖNETİCİSİ ÖNBELLEĞİ
        pkg_mgr = self.detector.package_manager
        if pkg_mgr == "pacman":
            pacman_cache = Path("/var/cache/pacman/pkg")
            if shutil.which("paccache"):
                self.targets.append(CommandTarget(
                    key="pacman_paccache",
                    name="Pacman Paket Önbelleği (paccache -rk2)",
                    category="Paket Yöneticisi",
                    description="Geri alma (rollback) için en son 2 sürümü saklayıp eski paketleri siler",
                    clean_cmd=["paccache", "-rk2"],
                    size_calculator=lambda: get_dir_size(pacman_cache),
                    requires_root=True
                ))
            else:
                self.targets.append(CommandTarget(
                    key="pacman_clean",
                    name="Pacman Paket Önbelleği (pacman -Sc)",
                    category="Paket Yöneticisi",
                    description="Kurulu olmayan paketlerin indirme arşivini siler",
                    clean_cmd=["pacman", "-Sc", "--noconfirm"],
                    size_calculator=lambda: get_dir_size(pacman_cache),
                    requires_root=True
                ))

        elif pkg_mgr == "apt":
            apt_cache = Path("/var/cache/apt/archives")
            self.targets.append(CommandTarget(
                key="apt_clean",
                name="APT Paket Arşivi (apt-get clean)",
                category="Paket Yöneticisi",
                description="İndirilmiş .deb paket arşiv dosyalarını temizler",
                clean_cmd=["apt-get", "clean"],
                size_calculator=lambda: get_dir_size(apt_cache),
                requires_root=True
            ))
            self.targets.append(CommandTarget(
                key="apt_autoremove",
                name="APT Yetim Bağımlılıklar (autoremove)",
                category="Paket Yöneticisi",
                description="Artık hiçbir paket tarafından gereksinim duyulmayan artık kütüphaneleri siler",
                clean_cmd=["apt-get", "autoremove", "-y"],
                size_calculator=None,
                requires_root=True
            ))

        elif pkg_mgr == "dnf":
            dnf_cache = Path("/var/cache/dnf")
            self.targets.append(CommandTarget(
                key="dnf_clean",
                name="DNF Paket Önbelleği (dnf clean all)",
                category="Paket Yöneticisi",
                description="DNF metadata ve indirme önbelleğini temizler",
                clean_cmd=["dnf", "clean", "all"],
                size_calculator=lambda: get_dir_size(dnf_cache),
                requires_root=True
            ))

        elif pkg_mgr == "zypper":
            zypp_cache = Path("/var/cache/zypp")
            self.targets.append(CommandTarget(
                key="zypper_clean",
                name="Zypper Paket Önbelleği (zypper clean)",
                category="Paket Yöneticisi",
                description="İndirilen paketleri ve repoların önbelleğini temizler",
                clean_cmd=["zypper", "clean", "--all"],
                size_calculator=lambda: get_dir_size(zypp_cache),
                requires_root=True
            ))

        # 5. SİSTEM GÜNLÜKLERİ (JOURNALCTL)
        if self.detector.has_journalctl:
            def get_journal_size() -> int:
                try:
                    res = subprocess.run(["journalctl", "--disk-usage"], 
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    out = res.stdout.strip()
                    parts = out.split("take up ")
                    if len(parts) > 1:
                        size_str = parts[1].split()[0]
                        mult = 1
                        if size_str.endswith("K"): mult = 1024; size_str = size_str[:-1]
                        elif size_str.endswith("M"): mult = 1024**2; size_str = size_str[:-1]
                        elif size_str.endswith("G"): mult = 1024**3; size_str = size_str[:-1]
                        return int(float(size_str) * mult)
                except Exception:
                    pass
                journal_path = Path("/var/log/journal")
                return get_dir_size(journal_path) if journal_path.exists() else 0

            self.targets.append(CommandTarget(
                key="journalctl_vacuum",
                name="Systemd Günlük Kayıtları (Journalctl)",
                category="Sistem Günlükleri",
                description="Sistem loglarını güvenle 100MB sınırına çeker",
                clean_cmd=["journalctl", "--vacuum-size=100M"],
                size_calculator=get_journal_size,
                requires_root=True
            ))

        # 6. FLATPAK
        if self.detector.has_flatpak:
            self.targets.append(CommandTarget(
                key="flatpak_unused",
                name="Kullanılmayan Flatpak Runtime/Paketleri",
                category="Paket Yöneticisi",
                description="Artık kullanılmayan Flatpak çalışma zamanlarını ve bağımlılıklarını kaldırır",
                clean_cmd=["flatpak", "uninstall", "--unused", "-y"],
                size_calculator=None,
                requires_root=False
            ))

        # 7. DOCKER / PODMAN (İsteğe bağlı)
        if self.include_containers:
            if self.detector.has_docker:
                self.targets.append(CommandTarget(
                    key="docker_prune",
                    name="Docker Kullanılmayan Veriler (Dangling Prune)",
                    category="Konteyner",
                    description="Kullanılmayan docker imajları, konteynerler ve ağ kalıntılarını temizler",
                    clean_cmd=["docker", "system", "prune", "-f"],
                    size_calculator=None,
                    requires_root=True
                ))
            if self.detector.has_podman:
                self.targets.append(CommandTarget(
                    key="podman_prune",
                    name="Podman Kullanılmayan Veriler (system prune)",
                    category="Konteyner",
                    description="Kullanılmayan podman kalıntılarını temizler",
                    clean_cmd=["podman", "system", "prune", "-f"],
                    size_calculator=None,
                    requires_root=False
                ))

    def print_banner(self):
        banner = f"""
{Colors.CYAN}{Colors.BOLD}╔═══════════════════════════════════════════════════════════════════╗
║                      DistroClean v{VERSION}                          ║
║       Evrensel & Güvenli Linux Sistem Temizleme Aracı             ║
╚═══════════════════════════════════════════════════════════════════╝{Colors.RESET}
  {Colors.BOLD}Dağıtım:{Colors.RESET} {Colors.GREEN}{self.detector.distro_name}{Colors.RESET} ({self.detector.distro_id})
  {Colors.BOLD}Paket Yöneticisi:{Colors.RESET} {Colors.YELLOW}{self.detector.package_manager or 'Bilinmiyor'}{Colors.RESET}
  {Colors.BOLD}Oturum Modu:{Colors.RESET} {'Root (Tam Yetki)' if os.geteuid() == 0 else 'Kullanıcı (Gerekirse sudo istenir)'}
"""
        print(banner)

    def scan(self) -> List[Tuple[CleanTarget, int]]:
        results = []
        for target in self.targets:
            size = target.scan()
            results.append((target, size))
        return results

    def print_report(self, results: List[Tuple[CleanTarget, int]]):
        print(f"\n{Colors.BOLD}{'ID':<4} {'HEDEF ALAN':<40} {'KATEGORİ':<16} {'BOYUT':<14} {'YETKİ'}{Colors.RESET}")
        print("─" * 86)
        total_reclaimable = 0
        idx = 1
        for target, size in results:
            if not target.available and size == 0:
                continue
            total_reclaimable += size
            if target.is_command_only:
                size_str = f"{Colors.DIM}Komutla Temizlenir{Colors.RESET}"
            elif size == 0:
                size_str = f"{Colors.DIM}0 B (Boş){Colors.RESET}"
            else:
                size_str = f"{Colors.BOLD}{format_size(size)}{Colors.RESET}"

            auth_str = f"{Colors.YELLOW}Root/Sudo{Colors.RESET}" if target.requires_root else f"{Colors.GREEN}Kullanıcı{Colors.RESET}"
            print(f"{Colors.DIM}{idx:<4}{Colors.RESET} {target.name:<40} {target.category:<16} {size_str:<23} {auth_str}")
            idx += 1

        print("─" * 86)
        print(f"{Colors.BOLD}Toplam Kazanılabilecek Tahmini Alan:{Colors.RESET} {Colors.GREEN}{Colors.BOLD}{format_size(total_reclaimable)}{Colors.RESET}\n")

    def clean(self, confirmed_targets: List[CleanTarget]):
        if not confirmed_targets:
            print(f"{Colors.YELLOW}Temizlenecek hiçbir öğe seçilmedi.{Colors.RESET}")
            return

        has_root_targets = any(t.requires_root for t in confirmed_targets)
        if has_root_targets and os.geteuid() != 0:
            print(f"{Colors.YELLOW}⚠️ Bazı hedefler Root yetkisi gerektirdiği için 'sudo' şifreniz istenebilir.{Colors.RESET}\n")

        print(f"{Colors.BOLD}🧹 Temizleme işlemi başlatılıyor...{Colors.RESET}\n")
        cleaned_count = 0
        for target in confirmed_targets:
            print(f"  • {Colors.CYAN}{target.name}{Colors.RESET} temizleniyor... ", end="", flush=True)
            success, message = target.clean()
            if success:
                print(f"[{Colors.GREEN}BAŞARILI{Colors.RESET}] - {message}")
                cleaned_count += 1
            else:
                print(f"[{Colors.RED}BAŞARISIZ{Colors.RESET}] - {message}")

        print(f"\n{Colors.GREEN}{Colors.BOLD}✔ Tamamlandı!{Colors.RESET} Toplam {cleaned_count}/{len(confirmed_targets)} işlem tamamlandı.")


def interactive_selection(targets: List[CleanTarget]) -> List[CleanTarget]:
    """Kullanıcının hangi maddeleri temizlemek istediğini interaktif olarak seçmesini sağlar."""
    print(f"{Colors.BOLD}Hangi öğeleri temizlemek istersiniz?{Colors.RESET}")
    print(f"  {Colors.CYAN}all{Colors.RESET} : Hepsini seç")
    print(f"  {Colors.CYAN}1,3,4{Colors.RESET} : Belirli numaraları seç")
    print(f"  {Colors.CYAN}q{Colors.RESET} : Çıkış / İptal\n")

    try:
        choice = input(f"{Colors.BOLD}Seçiminiz [all]: {Colors.RESET}").strip().lower()
    except (KeyboardInterrupt, EOFError):
        print(f"\n{Colors.YELLOW}İptal edildi.{Colors.RESET}")
        return []

    if not choice or choice in ["all", "a", "hepsi"]:
        return targets
    if choice in ["q", "quit", "exit", "h", "hayır"]:
        return []

    selected = []
    tokens = choice.replace(" ", ",").split(",")
    for tok in tokens:
        if not tok:
            continue
        try:
            val = int(tok)
            if 1 <= val <= len(targets):
                selected.append(targets[val - 1])
        except ValueError:
            pass
    return selected


def main():
    parser = argparse.ArgumentParser(
        description=f"DistroClean v{VERSION}: Tüm Linux dağıtımları için evrensel sistem temizleyici.",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--scan", action="store_true", help="Yalnızca sistemi tara ve kurtarılabilecek alanı raporla (varsayılan).")
    parser.add_argument("--clean", action="store_true", help="Temizlik işlemini gerçekleştir.")
    parser.add_argument("-i", "--interactive", action="store_true", help="Temizlenecek maddeleri tek tek interaktif olarak seç.")
    parser.add_argument("-y", "--yes", action="store_true", help="Onay sormadan seçilen temizlikleri doğrudan uygula.")
    parser.add_argument("--json", action="store_true", help="Sonuçları JSON formatında çıktı ver (Scriptler ve CI/CD için).")
    parser.add_argument("--only-user", action="store_true", help="Sadece kullanıcı düzeyindeki önbellekleri (root gerektirmeyen) filtrele.")
    parser.add_argument("--only-pkg", action="store_true", help="Sadece paket yöneticisi önbelleğini filtrele.")
    parser.add_argument("--include-browsers", action="store_true", help="Tarayıcı (Chrome, Firefox, Brave) önbelleklerini de dahil et.")
    parser.add_argument("--include-devtools", action="store_true", help="Geliştirici önbelleklerini (Pip, NPM, Cargo, Go) dahil et.")
    parser.add_argument("--include-containers", action="store_true", help="Docker / Podman sistem kalıntılarını dahil et.")
    parser.add_argument("--version", action="version", version=f"DistroClean {VERSION}")

    args = parser.parse_args()

    app = DistroCleanApp(
        include_browsers=args.include_browsers,
        include_devtools=args.include_devtools,
        include_containers=args.include_containers
    )

    results = app.scan()

    # JSON ÇIKTI MODU
    if args.json:
        output_data = {
            "version": VERSION,
            "distro": app.detector.distro_name,
            "distro_id": app.detector.distro_id,
            "package_manager": app.detector.package_manager,
            "targets": [target.to_dict() for target, _ in results if target.available or target.size_bytes > 0],
            "total_bytes": sum(size for _, size in results)
        }
        print(json.dumps(output_data, indent=2, ensure_ascii=False))
        return

    # STANDART TERMİNAL ÇIKTI MODU
    app.print_banner()
    app.print_report(results)

    if args.clean or args.interactive:
        # Aktif hedefleri filtrele
        available_targets = []
        for target, size in results:
            if not target.available and size == 0 and not isinstance(target, CommandTarget):
                continue
            if args.only_user and target.requires_root:
                continue
            if args.only_pkg and target.category != "Paket Yöneticisi":
                continue
            available_targets.append(target)

        if not available_targets:
            print(f"{Colors.YELLOW}Temizlenecek geçerli öğe bulunamadı.{Colors.RESET}")
            return

        if args.interactive:
            targets_to_clean = interactive_selection(available_targets)
        else:
            targets_to_clean = available_targets

        if not targets_to_clean:
            print(f"{Colors.YELLOW}İşlem iptal edildi veya hiçbir öğe seçilmedi.{Colors.RESET}")
            return

        if not args.yes and not args.interactive:
            try:
                answer = input(f"{Colors.BOLD}Listelenen {len(targets_to_clean)} temizlik işlemini başlatmak istiyor musunuz? [e/H]: {Colors.RESET}").strip().lower()
                if answer not in ["e", "evet", "y", "yes"]:
                    print(f"{Colors.YELLOW}İşlem kullanıcı tarafından iptal edildi.{Colors.RESET}")
                    return
            except (KeyboardInterrupt, EOFError):
                print(f"\n{Colors.YELLOW}İşlem iptal edildi.{Colors.RESET}")
                return

        app.clean(targets_to_clean)
    else:
        print(f"{Colors.DIM}💡 Temizliği başlatmak için: {Colors.RESET}{Colors.BOLD}distroclean --clean{Colors.RESET}")
        print(f"{Colors.DIM}💡 İstediğin öğeleri seçerek temizlemek için: {Colors.RESET}{Colors.BOLD}distroclean -i{Colors.RESET}")
        print(f"{Colors.DIM}💡 Tarayıcı ve geliştirici önbellekleriyle taramak için: {Colors.RESET}{Colors.BOLD}distroclean --scan --include-browsers --include-devtools{Colors.RESET}")
        print(f"{Colors.DIM}💡 JSON çıktısı almak için: {Colors.RESET}{Colors.BOLD}distroclean --json{Colors.RESET}\n")


if __name__ == "__main__":
    main()

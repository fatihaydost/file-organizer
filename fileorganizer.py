# Dosya uzantılarına göre klasör düzenleyen araç (GUI + CLI)
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

# Genel sabitler
UNKNOWN_FOLDER = "Diger"

# Kategori -> uzantı listesi haritası
import json
import hashlib
import datetime

# ... (imports remain)

# Varsayılan Kategori -> uzantı listesi
DEFAULT_CATEGORY_EXTENSION_GROUPS = {
    "gorseller": (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".svg", ".webp", ".heic", ".raw", ".cr2", ".nef"),
    "tasarim": (".psd", ".ai", ".xd", ".sketch", ".fig"),
    "3d_model": (".obj", ".fbx", ".stl", ".blend", ".dae", ".3ds", ".max", ".c4d"),
    "dokumanlar": (".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".md", ".tex"),
    "tablolar": (".xls", ".xlsx", ".csv", ".ods"),
    "sunumlar": (".ppt", ".pptx", ".key", ".odp"),
    "kitap": (".epub", ".mobi", ".azw", ".azw3", ".djvu", ".cbr", ".cbz"),
    "muzik": (".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".aiff"),
    "video": (".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".webm", ".m4v"),
    "arsiv": (".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".tgz"),
    "torrent": (".torrent",),
    "kurulum": (".exe", ".msi", ".apk", ".app", ".dmg", ".pkg"),
    "disk_goruntusu": (".iso", ".img"),
    "kod": (
        ".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".c", ".cpp", ".cs", ".rb", ".go", ".php", ".html", ".css", ".scss", ".sass", ".less", ".json", ".jsonl", ".xml", ".yml", ".yaml", ".ini", ".cfg", ".toml", ".sh", ".bat", ".ps1",
    ),
    "veri": (".sql", ".sqlite", ".db", ".mdb", ".accdb", ".parquet"),
    "font": (".ttf", ".otf", ".woff", ".woff2"),
    "yedek": (".bak", ".tmp", ".old"),
}

CONFIG_FILE = "organizer_config.json"

@dataclass
class OrganizeResult:
    moved: int = 0
    renamed: int = 0
    skipped_hidden: int = 0
    unknown: int = 0
    duplicates: int = 0
    by_category: dict[str, int] = field(default_factory=dict)
    operations: list[str] = field(default_factory=list)


class FileOrganizerEngine:
    def __init__(self):
        self.extension_lookup = {}
        self.custom_rules = {}
        self.undo_stack = []  # List of (src, dst) tuples
        self.load_config()
        self._build_lookup()

    def load_config(self):
        if Path(CONFIG_FILE).exists():
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    self.custom_rules = json.load(f)
            except Exception:
                self.custom_rules = {}

    def save_config(self):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.custom_rules, f, indent=4)
        self._build_lookup()

    def add_rule(self, extension: str, folder: str):
        self.custom_rules[extension.lower()] = folder
        self.save_config()

    def _build_lookup(self):
        # Varsayılanları yükle
        self.extension_lookup = {
            ext: folder
            for folder, extensions in DEFAULT_CATEGORY_EXTENSION_GROUPS.items()
            for ext in extensions
        }
        # Özel kuralları üzerine yaz
        self.extension_lookup.update(self.custom_rules)

    def _calculate_hash(self, file_path: Path) -> str:
        hash_md5 = hashlib.md5()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except OSError:
            return ""

    def _ensure_unique_path(self, target_path: Path) -> tuple[Path, bool]:
        if not target_path.exists():
            return target_path, False
        
        suffix = "".join(target_path.suffixes)
        base = target_path.name[: -len(suffix)] if suffix else target_path.name
        counter = 1
        while True:
            candidate = target_path.parent / f"{base.rstrip('.')}_{counter}{suffix}"
            if not candidate.exists():
                return candidate, True
            counter += 1

    def undo_last_operation(self) -> list[str]:
        logs = []
        # Ters sırayla geri al
        while self.undo_stack:
            src, dst = self.undo_stack.pop()
            src_path = Path(src)
            dst_path = Path(dst)
            
            if dst_path.exists() and not src_path.exists():
                try:
                    shutil.move(str(dst_path), str(src_path))
                    logs.append(f"Geri alındı: {dst_path.name} -> {src_path}")
                    # Boş kalan klasörü silmeyi dene (isteğe bağlı, güvenli olsun diye yapmıyoruz)
                except Exception as e:
                    logs.append(f"Hata (Geri Alma): {e}")
        return logs

    def organize(
        self,
        directory: str,
        *,
        move_unknown: bool = True,
        unknown_folder: str = UNKNOWN_FOLDER,
        skip_hidden: bool = True,
        recursive: bool = False,
        dry_run: bool = False,
        organize_by_date: bool = False,
        check_duplicates: bool = False,
    ) -> OrganizeResult:
        
        directory_path = Path(directory).expanduser()
        if not directory_path.is_dir():
            raise NotADirectoryError(f"Dizin bulunamadı: {directory}")

        # Undo stack'i her yeni işlemde sıfırla (veya append et, ama basitlik için sıfırlayalım)
        if not dry_run:
            self.undo_stack.clear()

        files_to_process = []
        if recursive:
            files_to_process = [p for p in directory_path.rglob("*") if p.is_file()]
        else:
            files_to_process = [p for p in directory_path.iterdir() if p.is_file()]

        result = OrganizeResult()
        moves_by_category = defaultdict(int)

        for file_path in files_to_process:
            if skip_hidden and file_path.name.startswith("."):
                result.skipped_hidden += 1
                continue

            # Hedef klasörü belirle
            target_folder = self.extension_lookup.get(file_path.suffix.lower())
            if not target_folder:
                if move_unknown:
                    target_folder = unknown_folder
                else:
                    result.unknown += 1
                    continue

            # Tarih bazlı alt klasör
            sub_path = Path(target_folder)
            if organize_by_date:
                try:
                    mtime = datetime.datetime.fromtimestamp(file_path.stat().st_mtime)
                    date_folder = f"{mtime.year}/{mtime.strftime('%B')}" # Yıl/AyIsmi
                    sub_path = sub_path / date_folder
                except Exception:
                    pass

            destination_dir = directory_path / sub_path
            destination_path = destination_dir / file_path.name

            # Duplicate Check
            if check_duplicates and destination_path.exists():
                if self._calculate_hash(file_path) == self._calculate_hash(destination_path):
                    result.duplicates += 1
                    result.operations.append(f"Kopya atlandı: {file_path.name}")
                    continue

            # Unique name
            final_dest_path, renamed = self._ensure_unique_path(destination_path)

            # İşlem
            op_str = f"{'[ÖNİZLEME] ' if dry_run else ''}Taşı: {file_path.name} -> {final_dest_path.relative_to(directory_path)}"
            result.operations.append(op_str)

            if not dry_run:
                try:
                    final_dest_path.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(file_path), str(final_dest_path))
                    self.undo_stack.append((str(file_path), str(final_dest_path)))
                    
                    result.moved += 1
                    moves_by_category[target_folder] += 1
                    if renamed:
                        result.renamed += 1
                except Exception as e:
                    result.operations.append(f"HATA: {e}")
            else:
                # Dry run istatistikleri
                result.moved += 1
                moves_by_category[target_folder] += 1

        result.by_category = dict(moves_by_category)
        return result

# Global engine instance
engine = FileOrganizerEngine()

def format_summary(result: OrganizeResult) -> str:
    lines = [f"İşlem: {'Önizleme' if result.moved > 0 and not result.operations[0].startswith('Taşı') and 'ÖNİZLEME' in result.operations[0] else 'Taşıma'}"]
    lines.append(f"Toplam Dosya: {result.moved}")
    
    if result.by_category:
        details = ", ".join(f"{folder}: {count}" for folder, count in sorted(result.by_category.items()))
        lines.append(f"Dağılım: {details}")
    if result.renamed:
        lines.append(f"Yeniden adlandırılan: {result.renamed}")
    if result.duplicates:
        lines.append(f"Kopya (Atlanan): {result.duplicates}")
    if result.unknown:
        lines.append(f"Bilinmeyen (Atlanan): {result.unknown}")
    
    return "\n".join(lines)



def parse_args(argv: list[str]) -> argparse.Namespace:
    # CLI parametrelerini ayrıştır
    parser = argparse.ArgumentParser(description="Dosyaları uzantılarına göre düzenle.")
    parser.add_argument("directory", nargs="?", help="Düzenlenecek klasör")
    parser.add_argument("--gui", action="store_true", help="Grafik arayüzünü başlat")
    parser.add_argument("--recursive", action="store_true", help="Alt klasörleri de tara")
    parser.add_argument("--skip-hidden", action=argparse.BooleanOptionalAction, default=True, help="Başında nokta olanları atla")
    parser.add_argument("--move-unknown", action=argparse.BooleanOptionalAction, default=True, help="Eşleşmeyenleri taşı")
    parser.add_argument("--unknown-folder", default=UNKNOWN_FOLDER, help="Eşleşmeyen dosya klasörü")
    parser.add_argument("--log", help="İşlem kayıtlarının yazılacağı dosya")
    return parser.parse_args(argv)


def run_cli(args: argparse.Namespace) -> None:
    # CLI akışını çalıştır
    if not args.directory:
        print("Lütfen klasör belirtin ya da --gui seçeneğini kullanın.")
        return

    # CLI için ekstra argümanlar eklenebilir ama şimdilik temel özellikleri koruyoruz
    # İstenirse argparse'a yeni flagler eklenebilir
    result = engine.organize(
        args.directory,
        move_unknown=args.move_unknown,
        unknown_folder=args.unknown_folder,
        skip_hidden=args.skip_hidden,
        recursive=args.recursive,
        # CLI'da varsayılan olarak yeni özellikleri kapalı tutuyoruz, 
        # istenirse argparse güncellenebilir.
    )

    print(format_summary(result))
    if args.log:
        Path(args.log).write_text("\n".join(result.operations), encoding="utf-8")
    
    for operation in result.operations:
        print(operation)


import customtkinter as ctk

# ... (imports and logic functions remain same, only GUI class changes)

class OrganizerGUI:
    # Creative Modern GUI
    def __init__(self, root: ctk.CTk) -> None:
        self.root = root
        self.root.title("Dosya Düzenleyici Pro")
        self.root.geometry("800x600")
        
        # Tema ve Renkler
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("green")

        # Değişkenler
        self.directory_var = tk.StringVar(value="Henüz bir klasör seçilmedi")
        self.status_var = tk.StringVar(value="Hazır")
        
        self.move_unknown_var = tk.BooleanVar(value=True)
        self.skip_hidden_var = tk.BooleanVar(value=True)
        self.recursive_var = tk.BooleanVar(value=False)
        self.dry_run_var = tk.BooleanVar(value=False)
        self.date_org_var = tk.BooleanVar(value=False)
        self.check_dup_var = tk.BooleanVar(value=False)

        self._build_layout()

    def _build_layout(self) -> None:
        # Grid Yapılandırması: 1 Sol Sidebar, 1 Sağ Ana Alan
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        # --- SOL SIDEBAR (Ayarlar) ---
        self.sidebar = ctk.CTkFrame(self.root, width=200, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(10, weight=1) # Spacer at bottom

        # Logo / Başlık
        ctk.CTkLabel(self.sidebar, text="🚀 Organizer", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(30, 20), padx=20)

        # Ayarlar Başlığı
        ctk.CTkLabel(self.sidebar, text="AYARLAR", font=ctk.CTkFont(size=12, weight="bold"), text_color="gray").pack(anchor="w", padx=20, pady=(10, 5))

        # Checkboxlar
        self._add_sidebar_check("📂 Alt Klasörleri Tara", self.recursive_var)
        self._add_sidebar_check("📅 Tarihe Göre (Yıl/Ay)", self.date_org_var)
        self._add_sidebar_check("👻 Gizli Dosyaları Atla", self.skip_hidden_var)
        self._add_sidebar_check("❓ Bilinmeyenleri Taşı", self.move_unknown_var)
        self._add_sidebar_check("👯 Kopya Kontrolü", self.check_dup_var)
        
        # Ayırıcı
        ctk.CTkFrame(self.sidebar, height=2, fg_color="gray30").pack(fill="x", padx=20, pady=20)

        # Modlar
        ctk.CTkLabel(self.sidebar, text="MODLAR", font=ctk.CTkFont(size=12, weight="bold"), text_color="gray").pack(anchor="w", padx=20, pady=(0, 5))
        
        self.dry_run_switch = ctk.CTkSwitch(self.sidebar, text="Önizleme (Dry Run)", variable=self.dry_run_var, command=self._on_mode_change)
        self.dry_run_switch.pack(anchor="w", padx=20, pady=10)

        # Alt Kısım (Undo)
        self.undo_btn = ctk.CTkButton(self.sidebar, text="↩️ Geri Al", command=self.undo_last, fg_color="transparent", border_width=2, text_color=("gray10", "#DCE4EE"), state="disabled")
        self.undo_btn.pack(side="bottom", fill="x", padx=20, pady=30)

        # --- SAĞ ANA ALAN ---
        self.main_area = ctk.CTkFrame(self.root, corner_radius=0, fg_color="transparent")
        self.main_area.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.main_area.grid_rowconfigure(1, weight=1) # Hero center
        self.main_area.grid_columnconfigure(0, weight=1)

        # Üst Bilgi
        self.top_bar = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.top_bar.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(self.top_bar, textvariable=self.status_var, font=ctk.CTkFont(size=12), text_color="gray").pack(side="right")

        # Hero Section (Orta)
        self.hero_frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.hero_frame.grid(row=1, column=0)

        self.icon_label = ctk.CTkLabel(self.hero_frame, text="📁", font=ctk.CTkFont(size=80))
        self.icon_label.pack(pady=(0, 10))

        self.folder_label = ctk.CTkLabel(self.hero_frame, textvariable=self.directory_var, font=ctk.CTkFont(size=16))
        self.folder_label.pack(pady=(0, 20))

        self.select_btn = ctk.CTkButton(self.hero_frame, text="Klasör Seç", command=self.choose_directory, width=200, height=50, font=ctk.CTkFont(size=15, weight="bold"), corner_radius=25)
        self.select_btn.pack(pady=10)

        self.run_btn = ctk.CTkButton(self.hero_frame, text="DÜZENLE", command=self.run_organizer, width=200, height=50, font=ctk.CTkFont(size=15, weight="bold"), corner_radius=25, fg_color="green", hover_color="darkgreen")
        # Başlangıçta gizli, klasör seçilince görünür olacak
        # self.run_btn.pack(pady=10) 

        # Log Alanı (Alt)
        self.log_frame = ctk.CTkFrame(self.main_area, height=150)
        self.log_frame.grid(row=2, column=0, sticky="ew", pady=(20, 0))
        self.log_frame.grid_columnconfigure(0, weight=1)
        self.log_frame.grid_rowconfigure(0, weight=1)

        self.log_box = ctk.CTkTextbox(self.log_frame, font=("Consolas", 11), activate_scrollbars=True)
        self.log_box.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.log_box.insert("1.0", "Sistem hazır. Lütfen bir klasör seçin.\n")
        self.log_box.configure(state="disabled")

    def _add_sidebar_check(self, text, var):
        cb = ctk.CTkCheckBox(self.sidebar, text=text, variable=var, font=ctk.CTkFont(size=12))
        cb.pack(anchor="w", padx=20, pady=8)

    def _on_mode_change(self):
        if self.dry_run_var.get():
            self.run_btn.configure(text="ÖNİZLEME YAP", fg_color="#E67E22", hover_color="#D35400")
            self.status_var.set("Mod: Önizleme")
        else:
            self.run_btn.configure(text="DÜZENLE", fg_color="green", hover_color="darkgreen")
            self.status_var.set("Mod: Düzenleme")

    def choose_directory(self) -> None:
        directory = filedialog.askdirectory(title="Düzenlenecek Klasörü Seçin")
        if directory:
            self.directory_var.set(directory)
            self.status_var.set("Klasör seçildi.")
            self.icon_label.configure(text="📂")
            # Run butonunu göster
            self.run_btn.pack(pady=10)
            self.select_btn.configure(fg_color="gray", text="Değiştir")

    def run_organizer(self) -> None:
        directory = self.directory_var.get()
        if not directory or directory == "Henüz bir klasör seçilmedi":
            messagebox.showwarning("Uyarı", "Lütfen önce klasör seçin.")
            return

        self.status_var.set("Çalışıyor...")
        self.root.update()

        try:
            result = engine.organize(
                directory,
                move_unknown=self.move_unknown_var.get(),
                skip_hidden=self.skip_hidden_var.get(),
                recursive=self.recursive_var.get(),
                dry_run=self.dry_run_var.get(),
                organize_by_date=self.date_org_var.get(),
                check_duplicates=self.check_dup_var.get(),
            )
        except Exception as exc:
            messagebox.showerror("Hata", f"İşlem başarısız:\n{exc}")
            self.status_var.set("Hata oluştu.")
            return

        summary = format_summary(result)
        self.status_var.set("Tamamlandı.")
        self._append_log(summary, result.operations)
        
        # Undo butonunu güncelle
        if not self.dry_run_var.get() and engine.undo_stack:
            self.undo_btn.configure(state="normal", fg_color="transparent", border_color="white")
        else:
            self.undo_btn.configure(state="disabled", border_color="gray")

    def undo_last(self):
        if not engine.undo_stack:
            return
        
        if not messagebox.askyesno("Geri Al", "Son işlemi geri almak istiyor musunuz?"):
            return

        logs = engine.undo_last_operation()
        self._append_log("GERİ ALMA İŞLEMİ", logs)
        self.undo_btn.configure(state="disabled", border_color="gray")
        messagebox.showinfo("Bilgi", f"{len(logs)} dosya geri alındı.")

    def _append_log(self, summary: str, operations: list[str]) -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"\n--- {summary.splitlines()[0]} ---\n")
        for op in operations:
            self.log_box.insert("end", f"• {op}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")


def launch_gui() -> None:
    # GUI uygulamasını başlat
    root = ctk.CTk()
    OrganizerGUI(root)
    root.mainloop()


def main() -> None:
    # Komut satırı veya GUI girişi
    if len(sys.argv) == 1:
        launch_gui()
        return

    args = parse_args(sys.argv[1:])
    if args.gui:
        launch_gui()
        return

    run_cli(args)


if __name__ == "__main__":
    main()

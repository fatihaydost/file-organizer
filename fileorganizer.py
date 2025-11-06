# Dosya uzantılarına göre klasör düzenleyen araç (GUI + CLI)
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
import shutil
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

# Genel sabitler
UNKNOWN_FOLDER = "Diger"

# Kategori -> uzantı listesi haritası
CATEGORY_EXTENSION_GROUPS = {
    "gorseller": (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".svg", ".webp", ".heic", ".raw", ".cr2", ".nef"),
    "tasarim": (".psd", ".ai", ".xd", ".sketch", ".fig"),
    "dokumanlar": (".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt"),
    "tablolar": (".xls", ".xlsx", ".csv", ".ods"),
    "sunumlar": (".ppt", ".pptx", ".key", ".odp"),
    "kitap": (".epub", ".mobi", ".azw", ".azw3", ".djvu"),
    "muzik": (".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".aiff"),
    "video": (".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".webm", ".m4v"),
    "arsiv": (".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".tgz"),
    "kurulum": (".exe", ".msi", ".apk", ".app", ".dmg", ".pkg"),
    "disk_goruntusu": (".iso", ".img"),
    "kod": (
        ".py",
        ".js",
        ".ts",
        ".tsx",
        ".jsx",
        ".java",
        ".c",
        ".cpp",
        ".cs",
        ".rb",
        ".go",
        ".php",
        ".html",
        ".css",
        ".scss",
        ".sass",
        ".less",
        ".json",
        ".jsonl",
        ".xml",
        ".yml",
        ".yaml",
        ".ini",
        ".cfg",
        ".toml",
        ".sh",
        ".bat",
        ".ps1",
    ),
    "veri": (".sql", ".sqlite", ".db", ".mdb", ".accdb", ".parquet"),
    "font": (".ttf", ".otf", ".woff", ".woff2"),
    "yedek": (".bak", ".tmp", ".old"),
}

# Uzantı -> klasör sözlüğünü tek seferde hazırla
EXTENSION_LOOKUP = {
    extension.lower(): folder
    for folder, extensions in CATEGORY_EXTENSION_GROUPS.items()
    for extension in extensions
}


@dataclass
class OrganizeResult:
    # Dosya taşıma işleminin istatistiklerini tutar
    moved: int = 0
    renamed: int = 0
    skipped_hidden: int = 0
    unknown: int = 0
    by_category: dict[str, int] = field(default_factory=dict)
    operations: list[str] = field(default_factory=list)


def _resolve_directory(directory: str) -> Path:
    # Kullanıcının verdiği yolu kontrol et
    directory_path = Path(directory).expanduser()
    if not directory_path.is_dir():
        raise NotADirectoryError(f"Dizin bulunamadı: {directory}")
    return directory_path


def _iter_source_files(directory_path: Path, recursive: bool) -> list[Path]:
    # Seçilen dizindeki dosyaları isteğe göre (tek seviye / tüm seviye) listeler
    candidates = directory_path.rglob("*") if recursive else directory_path.iterdir()
    return [path for path in candidates if path.is_file()]


def _ensure_unique_path(target_path: Path) -> tuple[Path, bool]:
    # Aynı ada sahip dosya varsa sonuna sayaç ekleyerek yeni yol döndür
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


def organize_files(
    directory: str,
    *,
    move_unknown: bool = True,
    unknown_folder: str = UNKNOWN_FOLDER,
    skip_hidden: bool = True,
    recursive: bool = False,
    log_path: str | Path | None = None,
) -> OrganizeResult:
    # Ana taşıma fonksiyonu
    directory_path = _resolve_directory(directory)
    files_to_process = _iter_source_files(directory_path, recursive)

    result = OrganizeResult()
    moves_by_category: dict[str, int] = defaultdict(int)

    for file_path in files_to_process:
        if skip_hidden and file_path.name.startswith("."):
            result.skipped_hidden += 1
            continue

        target_folder = EXTENSION_LOOKUP.get(file_path.suffix.lower())
        if not target_folder:
            if move_unknown:
                target_folder = unknown_folder
            else:
                result.unknown += 1
                continue

        destination_dir = directory_path / target_folder
        destination_dir.mkdir(exist_ok=True)

        destination_path = destination_dir / file_path.name
        destination_path, renamed = _ensure_unique_path(destination_path)

        shutil.move(str(file_path), str(destination_path))
        log_entry = f"Taşındı: {file_path.name} -> {destination_path.relative_to(directory_path)}"
        result.operations.append(log_entry)

        result.moved += 1
        moves_by_category[target_folder] += 1
        if renamed:
            result.renamed += 1

    result.by_category = dict(moves_by_category)

    if log_path:
        log_file = Path(log_path).expanduser()
        log_file.write_text("\n".join(result.operations), encoding="utf-8")

    return result


def format_summary(result: OrganizeResult) -> str:
    # Sonuçları kullanıcıya kısa cümlelerle anlat
    lines: list[str] = [f"Taşındı: {result.moved} dosya"]

    if result.by_category:
        details = ", ".join(f"{folder}: {count}" for folder, count in sorted(result.by_category.items()))
        lines.append(f"Dağılım: {details}")
    if result.renamed:
        lines.append(f"Yeniden adlandırılan: {result.renamed}")
    if result.unknown:
        lines.append(f"Atlanan bilinmeyen: {result.unknown}")
    if result.skipped_hidden:
        lines.append(f"Gizli dosyalar: {result.skipped_hidden}")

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

    result = organize_files(
        args.directory,
        move_unknown=args.move_unknown,
        unknown_folder=args.unknown_folder,
        skip_hidden=args.skip_hidden,
        recursive=args.recursive,
        log_path=args.log,
    )

    print(format_summary(result))
    for operation in result.operations:
        print(operation)


class OrganizerGUI:
    # Tk tabanlı arayüz
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Dosya Düzenleyici")
        self.root.geometry("480x420")
        self.root.resizable(False, False)

        self.directory_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Klasör seçilmedi.")
        self.move_unknown_var = tk.BooleanVar(value=True)
        self.skip_hidden_var = tk.BooleanVar(value=True)
        self.recursive_var = tk.BooleanVar(value=False)

        self._build_layout()

    def _build_layout(self) -> None:
        # Arayüz bileşenlerini oluştur
        tk.Label(self.root, text="Dosyaları uzantılarına göre düzenleyin", font=("Arial", 12, "bold")).pack(pady=10)
        tk.Button(self.root, text="Klasör Seç", command=self.choose_directory).pack(pady=5)
        tk.Label(self.root, textvariable=self.directory_var, fg="blue", wraplength=460).pack(pady=5)

        options = tk.LabelFrame(self.root, text="Ayarlar")
        options.pack(fill="x", padx=10, pady=5)
        tk.Checkbutton(options, text=f"Eşleşmeyenleri '{UNKNOWN_FOLDER}' klasörüne taşı", variable=self.move_unknown_var).pack(anchor="w", padx=10)
        tk.Checkbutton(options, text="Gizli dosyaları atla", variable=self.skip_hidden_var).pack(anchor="w", padx=10)
        tk.Checkbutton(options, text="Alt klasörleri tara", variable=self.recursive_var).pack(anchor="w", padx=10)

        tk.Button(self.root, text="Çalıştır", command=self.run_organizer).pack(pady=10)
        tk.Label(self.root, textvariable=self.status_var, fg="green", wraplength=460).pack(pady=5)

        self.log_box = scrolledtext.ScrolledText(self.root, height=8, wrap="word", state="disabled")
        self.log_box.pack(fill="both", padx=10, pady=(0, 10))

    def choose_directory(self) -> None:
        # Kullanıcıdan klasör seçmesini iste
        directory = filedialog.askdirectory(title="Klasör seçin")
        if directory:
            self.directory_var.set(directory)
            self.status_var.set("Klasör hazır.")

    def run_organizer(self) -> None:
        # GUI üzerinden organize_files fonksiyonunu çağır
        directory = self.directory_var.get().strip()
        if not directory:
            messagebox.showwarning("Uyarı", "Lütfen önce klasör seçin.")
            return

        try:
            result = organize_files(
                directory,
                move_unknown=self.move_unknown_var.get(),
                skip_hidden=self.skip_hidden_var.get(),
                recursive=self.recursive_var.get(),
            )
        except Exception as exc:  # pragma: no cover - kullanıcı geri bildirimi
            messagebox.showerror("Hata", f"İşlem başarısız:\n{exc}")
            return

        summary = format_summary(result)
        self.status_var.set(summary.split("\n")[0])
        self._append_log(summary, result.operations)
        messagebox.showinfo("Tamam", summary)

    def _append_log(self, summary: str, operations: list[str]) -> None:
        # Log kutusuna yeni sonuçları ekle
        self.log_box.config(state="normal")
        self.log_box.insert("end", summary + "\n")
        for op in operations:
            self.log_box.insert("end", f"{op}\n")
        self.log_box.insert("end", "---\n")
        self.log_box.see("end")
        self.log_box.config(state="disabled")


def launch_gui() -> None:
    # GUI uygulamasını başlat
    root = tk.Tk()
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

# Dosya Düzenleyici (Python)

Basit ve kullanışlı bir araçla klasörünüzdeki dosyaları uzantılarına göre otomatik olarak alt klasörlere taşıyabilirsiniz. Uygulama hem komut satırı (CLI) hem de Tk tabanlı grafik arayüz (GUI) içerir.

## Özellikler

- Görsel, belge, müzik, video, arşiv, kurulum, kod vb. birçok kategori için hazır eşleştirme
- İsteğe bağlı olarak gizli dosyaları atlama ve bilinmeyen uzantıları `Diger/` klasörüne taşıma
- Alt klasörleri de tarayabilme (recursive) desteği
- Taşınan dosyalar için kayıt listesi (log) oluşturma
- Türkçe GUI ile klasör seçimi ve sonuçların log alanında görüntülenmesi


### GUI

```bash
python3 fileorganizer.py
```
### Kullanımı

“Klasör Seç” butonuyla hedef klasörü seçin, ayarları (gizli dosyaları atla, alt klasörleri tara, bilinmeyenleri taşı) işaretleyin ve “Çalıştır” butonuna basın. İşlem özeti ve tek tek taşınan dosyalar log kutusunda listelenir.

### CLI

```bash
python3 fileorganizer.py <klasör-yolu> [seçenekler]
```

Desteklenen secenekler:

- `--gui` → CLI yerine GUI aç
- `--recursive` → Alt klasörleri de tara
- `--skip-hidden / --no-skip-hidden` → Gizli dosyaları atla / dahil et
- `--move-unknown / --no-move-unknown` → Eşleşmeyen uzantıları `Diger` klasörüne taşı / olduğu yerde bırak
- `--unknown-folder <klasör>` → Bilinmeyen dosyalar için klasör adı
- `--log <dosya>` → Taşınan tüm dosyaları belirttiğiniz dosyaya yaz

Örnek:

```bash
python3 fileorganizer.py ~/Downloads --recursive --log organize.log
```

## Nasıl Çalışır?

1. `CATEGORY_EXTENSION_GROUPS` sözlüğü kategori → uzantı listesini tutar.
2. Çalışma sırasında uzantı → klasör eşlemesi (`EXTENSION_LOOKUP`) hazırlanır.
3. `organize_files`, seçilen klasördeki dosyaları tarar; uzantısına göre ilgili alt klasöre taşır.
4. Aynı isimde dosya varsa `_ensure_unique_path` ek numarayla yeni bir ad üretir.
5. Sonuçlar `OrganizeResult` yapısında tutulur ve hem CLI hem GUI bu bilgiyi kullanır.

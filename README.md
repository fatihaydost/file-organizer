# Dosya Düzenleyici Pro (Python)

Modern, şık ve güçlü bir dosya düzenleme aracı. Klasörünüzdeki dosyaları saniyeler içinde türlerine veya tarihlerine göre organize edin.

## Arayüz

<img width="790" height="621" alt="Ekran görüntüsü 2025-11-22 155740" src="https://github.com/user-attachments/assets/90f25ebb-4eb7-4f02-aa50-4564099655ea" />


## 🚀 Özellikler

*   **Modern Arayüz:** CustomTkinter ile geliştirilmiş, karanlık mod destekli şık tasarım.
*   **Geniş Kategori Desteği:** Resim, Video, Müzik, Belge, 3D Model, Torrent, Kod ve daha fazlası.
*   **Geri Alma (Undo):** Hata mı yaptınız? Tek tuşla işlemi geri alın.
*   **Tarihe Göre Düzenleme:** Dosyaları `Yıl/Ay` klasörlerine otomatik ayırın.
*   **Önizleme (Dry Run):** İşlem yapmadan önce ne olacağını görün.
*   **Özel Kurallar:** Kendi dosya uzantılarınızı ve hedef klasörlerinizi belirleyin.
*   **Kopya Kontrolü:** Aynı dosyaları tekrar kopyalamayı önleyin.
*   **Güvenli:** Aynı isimde dosya varsa üzerine yazmaz, yeniden adlandırır.

## 📦 Kurulum

Gerekli kütüphaneyi yükleyin:

```bash
pip install customtkinter
```

## 💻 Kullanım

### Grafik Arayüz (GUI)

Uygulamayı başlatmak için:

```bash
python fileorganizer.py
```

1.  **Klasör Seç:** Düzenlemek istediğiniz klasörü seçin.
2.  **Ayarlar:** Sol menüden istediğiniz ayarları (Tarih, Gizli Dosyalar vb.) işaretleyin.
3.  **Düzenle:** "DÜZENLE" butonuna basın.
4.  **Geri Al:** Sonuçtan memnun kalmazsanız "Geri Al" butonunu kullanın.

### Komut Satırı (CLI)

Hızlı işlemler için terminali kullanabilirsiniz:

```bash
python fileorganizer.py <klasör-yolu> [seçenekler]
```

**Örnek:**
```bash
python fileorganizer.py ~/Downloads --recursive --log organize.log
```

## 🛠️ Geliştirici Notları

Proje `FileOrganizerEngine` sınıfı üzerine kuruludur. Bu yapı sayesinde işlem durumu (state) korunur ve Geri Alma (Undo) gibi özellikler mümkün olur.

*   **Konfigürasyon:** Özel kurallar `organizer_config.json` dosyasında saklanır.
*   **Log:** İşlem detayları arayüzdeki log penceresinde ve isteğe bağlı olarak dosyada tutulur.


## 📄 Lisans

Bu proje açık kaynaklıdır ve herhangi bir lisans kısıtlaması yoktur. İstediğiniz gibi kullanabilir ve değiştirebilirsiniz.

# İnancın Gölgesinde v0.3
İki orijinal PDF'yi proje köküne koyun. PowerShell:

```powershell
py -m pip install -r requirements.txt
py scripts/import_ig.py
```

Çıktılar: database/ig.sqlite, reports/import-report.json, public/covers/1.png ve 2.png.
İçindekiler esas alınır; hiyerarşi numaralandırma ve yer imi sayfalarından tahmin edilir. Bölüm gövdeleri şimdilik sayfa aralıklarıdır; aynı sayfadaki başlıklar örtüşebilir. Ham metin ve dipnotlar korunur. İndeks ve kaynakça ayrı bölüm olarak saklanır; ayrıntılı ayrıştırma sonraki sürümdedir. PDF'ler değiştirilmez. Yeniden import veritabanını değiştirir. Yayın yapılmaz.

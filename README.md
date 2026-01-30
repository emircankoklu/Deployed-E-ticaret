# Temiz Ticaret - Django Projesi

Bu proje Django web framework'ü ile oluşturulmuştur.

## Kurulum

### 1. Sanal Ortamı Aktifleştirin

```bash
# Windows
.venv\Scripts\activate

# Linux/macOS
source .venv/bin/activate
```

### 2. Bağımlılıkları Yükleyin

```bash
pip install -r requirements.txt
```

### 3. Veritabanı Migrasyonlarını Uygulayın

```bash
python manage.py migrate
```

### 4. Süper Kullanıcı Oluşturun (Admin Paneli için)

```bash
python manage.py createsuperuser
```

### 5. Geliştirme Sunucusunu Başlatın

```bash
python manage.py runserver
```

Tarayıcınızda [http://127.0.0.1:8000](http://127.0.0.1:8000) adresine gidin.

## Proje Yapısı

```
Temiz Ticaret/
├── config/             # Ana proje ayarları
│   ├── settings.py     # Django ayarları
│   ├── urls.py         # Ana URL yapılandırması
│   └── wsgi.py         # WSGI yapılandırması
├── core/               # Core uygulama
│   ├── views.py        # View fonksiyonları
│   ├── urls.py         # Uygulama URL'leri
│   └── models.py       # Veritabanı modelleri
├── manage.py           # Django yönetim scripti
└── requirements.txt    # Python bağımlılıkları
```

## Faydalı Komutlar

```bash
# Yeni uygulama oluştur
python manage.py startapp uygulama_adi

# Migrasyon oluştur
python manage.py makemigrations

# Migrasyonları uygula
python manage.py migrate

# Django shell
python manage.py shell

# Test çalıştır
python manage.py test
```

import os
import shutil
from django.core.management.base import BaseCommand
from django.core.files import File
from django.contrib.auth import get_user_model
from decimal import Decimal

from products.models import Category, Product, ProductImage
from stores.models import Store

User = get_user_model()


class Command(BaseCommand):
    help = 'Örnek ürün verilerini yükler'

    def handle(self, *args, **options):
        self.stdout.write('Veriler yükleniyor...')
        
        # Admin ve Satıcı kullanıcı oluştur
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@temizticaret.com',
                'first_name': 'Admin',
                'last_name': 'User',
                'role': 'admin',
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(self.style.SUCCESS('Admin kullanıcı oluşturuldu: admin / admin123'))
        
        seller_user, created = User.objects.get_or_create(
            username='satici',
            defaults={
                'email': 'satici@temizticaret.com',
                'first_name': 'Ahmet',
                'last_name': 'Satıcı',
                'role': 'seller',
            }
        )
        if created:
            seller_user.set_password('satici123')
            seller_user.save()
            self.stdout.write(self.style.SUCCESS('Satıcı kullanıcı oluşturuldu: satici / satici123'))
        
        buyer_user, created = User.objects.get_or_create(
            username='alici',
            defaults={
                'email': 'alici@temizticaret.com',
                'first_name': 'Mehmet',
                'last_name': 'Alıcı',
                'role': 'buyer',
            }
        )
        if created:
            buyer_user.set_password('alici123')
            buyer_user.save()
            self.stdout.write(self.style.SUCCESS('Alıcı kullanıcı oluşturuldu: alici / alici123'))
        
        # Mağaza oluştur
        store, created = Store.objects.get_or_create(
            owner=seller_user,
            defaults={
                'name': 'TechStore',
                'slug': 'techstore',
                'description': 'Kaliteli bilgisayar bileşenleri ve gaming ekipmanları',
                'status': 'active',
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Mağaza oluşturuldu: TechStore'))
        
        # Kategoriler oluştur
        categories = {
            'monitor': Category.objects.get_or_create(
                name='Monitörler', 
                slug='monitorler',
                defaults={'description': 'Gaming ve profesyonel monitörler'}
            )[0],
            'portable': Category.objects.get_or_create(
                name='Taşınabilir Monitörler', 
                slug='tasinabilir-monitorler',
                defaults={'description': 'Taşınabilir monitörler'}
            )[0],
            'case': Category.objects.get_or_create(
                name='Kasalar', 
                slug='kasalar',
                defaults={'description': 'PC kasaları'}
            )[0],
            'gpu': Category.objects.get_or_create(
                name='Ekran Kartları', 
                slug='ekran-kartlari',
                defaults={'description': 'Gaming ekran kartları'}
            )[0],
            'motherboard': Category.objects.get_or_create(
                name='Anakartlar', 
                slug='anakartlar',
                defaults={'description': 'AMD ve Intel anakartlar'}
            )[0],
            'psu': Category.objects.get_or_create(
                name='Güç Kaynakları', 
                slug='guc-kaynaklari',
                defaults={'description': 'PSU güç kaynakları'}
            )[0],
        }
        self.stdout.write(self.style.SUCCESS('Kategoriler oluşturuldu'))
        
        # Ürün verileri
        products_data = [
            # Monitörler
            {
                'name': 'Acer Nitro XV240Y M3bmiiprx 23.8" 180Hz IPS Gaming Monitör',
                'category': 'monitor',
                'price': Decimal('18724.00'),
                'discount_price': Decimal('15999.00'),
                'stock': 15,
                'image': '1.png',
                'description': '''23.8 inç Full HD IPS panel
180Hz yenileme hızı
0.5ms yanıt süresi
AMD FreeSync Premium
HDR10 desteği
Dahili hoparlörler
HDMI ve DisplayPort bağlantı'''
            },
            {
                'name': 'AOC Q27G4X 27" 180Hz QHD Gaming Monitör',
                'category': 'monitor',
                'price': Decimal('14031.00'),
                'discount_price': Decimal('12499.00'),
                'stock': 20,
                'image': '2.png',
                'description': '''27 inç QHD (2560x1440) çözünürlük
180Hz yenileme hızı
Fast IPS panel teknolojisi
1ms GtG yanıt süresi
AMD FreeSync Premium
HDR400 desteği'''
            },
            {
                'name': 'ASUS ROG Swift OLED PG27AQDP 27" 240Hz QHD OLED Gaming Monitör',
                'category': 'monitor',
                'price': Decimal('35150.00'),
                'discount_price': None,
                'stock': 5,
                'image': '3.png',
                'description': '''27 inç WOLED panel
QHD 2560x1440 çözünürlük
240Hz yenileme hızı
0.03ms GtG yanıt süresi
DisplayHDR True Black 400
G-SYNC Compatible
Anti-glare ve anti-reflektör kaplama'''
            },
            {
                'name': 'Dell Alienware AW2725DF 27" 360Hz QD-OLED Gaming Monitör',
                'category': 'monitor',
                'price': Decimal('35150.00'),
                'discount_price': Decimal('32999.00'),
                'stock': 3,
                'image': '4.png',
                'description': '''27 inç QD-OLED panel
2560x1440 QHD çözünürlük
360Hz yenileme hızı
0.03ms GtG yanıt süresi
DisplayHDR 400 True Black
NVIDIA G-SYNC ve AMD FreeSync Premium Pro
ComfortView Plus teknolojisi'''
            },
            {
                'name': 'Lenovo Legion Y27qf-30 27" 240Hz QHD Gaming Monitör',
                'category': 'monitor',
                'price': Decimal('14031.00'),
                'discount_price': None,
                'stock': 12,
                'image': '5.png',
                'description': '''27 inç NanoIPS panel
QHD 2560x1440 çözünürlük
240Hz yenileme hızı
0.5ms MPRT yanıt süresi
VESA DisplayHDR 400
NVIDIA G-SYNC Compatible
Legion Ergonomik Stand'''
            },
            # Taşınabilir Monitörler
            {
                'name': 'Acer PD163Q 15.6" Taşınabilir Monitör',
                'category': 'portable',
                'price': Decimal('18724.00'),
                'discount_price': Decimal('16999.00'),
                'stock': 8,
                'image': '6.png',
                'description': '''15.6 inç Full HD IPS panel
USB-C ile güç ve görüntü aktarımı
Dahili hoparlörler
Katlanabilir manyetik stand
530g ağırlık
Taşıma kılıfı dahil'''
            },
            {
                'name': 'ASUS ZenScreen OLED MQ16AH 15.6" Taşınabilir OLED Monitör',
                'category': 'portable',
                'price': Decimal('22479.00'),
                'discount_price': None,
                'stock': 6,
                'image': '7.png',
                'description': '''15.6 inç OLED panel
Full HD 1920x1080 çözünürlük
1ms yanıt süresi
100% DCI-P3 renk gamı
USB-C ve Micro HDMI bağlantı
Dahili tripod soketi
Akıllı kılıf ve stand'''
            },
            # Kasalar
            {
                'name': 'Phanteks XT Pro Ultra ATX Kasa (Beyaz)',
                'category': 'case',
                'price': Decimal('4646.00'),
                'discount_price': Decimal('3999.00'),
                'stock': 25,
                'image': '8.png',
                'description': '''Ultra ATX form faktörü
Temperli cam yan panel
420mm radyatör desteği
8 fan yuvası
GPU dikey montaj desteği
Modüler HDD kafesleri
USB-C ön panel'''
            },
            {
                'name': 'ASUS A23 Hatsune Miku Edition ATX Kasa',
                'category': 'case',
                'price': Decimal('7461.00'),
                'discount_price': None,
                'stock': 10,
                'image': '9.png',
                'description': '''Limited Edition Hatsune Miku tasarım
ATX/Micro-ATX/ITX uyumlu
Temperli cam yan panel
RGB LED aydınlatma
360mm radyatör desteği
Premium fan kontrolcüsü dahil'''
            },
            {
                'name': 'Silverstone RM44 4U Rackmount Server Kasa',
                'category': 'case',
                'price': Decimal('17833.00'),
                'discount_price': None,
                'stock': 4,
                'image': '10.png',
                'description': '''4U rackmount server kasası
E-ATX anakart desteği
15 adet 3.5" HDD yuvası
Yedekli PSU desteği
Hot-swap disk yuvalar
İleri seviye hava akışı tasarımı'''
            },
            # Ekran Kartları
            {
                'name': 'ASUS TUF Gaming Radeon RX 9070 XT OC 16GB GDDR6',
                'category': 'gpu',
                'price': Decimal('37074.00'),
                'discount_price': Decimal('34999.00'),
                'stock': 7,
                'image': '11.png',
                'description': '''AMD Radeon RX 9070 XT GPU
16GB GDDR6 bellek
256-bit bellek arayüzü
Axial-tech fan tasarımı
0dB sessiz mod teknolojisi
Dual ball bearing fanlar
GPU Tweak III yazılımı'''
            },
            {
                'name': 'MSI GeForce RTX 5070 Ti Gaming Trio 16G OC',
                'category': 'gpu',
                'price': Decimal('46460.00'),
                'discount_price': None,
                'stock': 5,
                'image': '12.png',
                'description': '''NVIDIA GeForce RTX 5070 Ti GPU
16GB GDDR7 bellek
DLSS 4 ve Frame Generation desteği
TRI FROZR 3 soğutma sistemi
TORX FAN 5.0 teknolojisi
RGB Mystic Light
Metal backplate'''
            },
            # Anakartlar
            {
                'name': 'ASUS TUF Gaming B850-Plus WiFi AM5 Anakart',
                'category': 'motherboard',
                'price': Decimal('9385.00'),
                'discount_price': Decimal('8499.00'),
                'stock': 18,
                'image': '13.png',
                'description': '''AMD B850 chipset
AM5 soket (Ryzen 9000/8000/7000 serisi)
DDR5 bellek desteği (8000MHz+)
PCIe 5.0 x16 slot
WiFi 7 ve Bluetooth 5.4
2.5Gb Ethernet
USB4 Type-C desteği'''
            },
            {
                'name': 'ASRock B760M Pro RS/D4 LGA1700 Anakart',
                'category': 'motherboard',
                'price': Decimal('6100.00'),
                'discount_price': None,
                'stock': 22,
                'image': '14.png',
                'description': '''Intel B760 chipset
LGA1700 soket (12./13./14. nesil Intel)
DDR4 bellek desteği (5333MHz+)
PCIe 4.0 x16 slot
M.2 SSD yuvaları
2.5Gb Ethernet
HDMI ve DisplayPort çıkışı'''
            },
            # Güç Kaynakları
            {
                'name': 'ASUS ROG Strix 1200W 80+ Gold Modüler PSU',
                'category': 'psu',
                'price': Decimal('6100.00'),
                'discount_price': Decimal('5499.00'),
                'stock': 14,
                'image': '15.png',
                'description': '''1200W güç kapasitesi
80+ Gold sertifikası
Tam modüler tasarım
Axial-tech fan teknolojisi
0dB sessiz mod
10 yıl garanti
ATX 3.0 uyumlu'''
            },
            {
                'name': 'MSI MEG Ai1000P PCIE5 1000W 80+ Platinum PSU',
                'category': 'psu',
                'price': Decimal('11732.00'),
                'discount_price': None,
                'stock': 9,
                'image': '16.png',
                'description': '''1000W güç kapasitesi
80+ Platinum sertifikası
PCIe 5.0 12VHPWR konnektör
ATX 3.0 standart
AI akıllı fan kontrolü
Tam modüler kablo yönetimi
MSI Center yazılım desteği'''
            },
        ]
        
        # Ürün resimleri için kaynak klasör
        source_dir = r'c:\Users\Can\Desktop\eTicaret Veri - Kopya'
        
        for product_data in products_data:
            product, created = Product.objects.get_or_create(
                name=product_data['name'],
                store=store,
                defaults={
                    'slug': product_data['name'].lower().replace(' ', '-').replace('"', '').replace('/', '-')[:50],
                    'category': categories[product_data['category']],
                    'description': product_data['description'],
                    'price': product_data['price'],
                    'discount_price': product_data['discount_price'],
                    'stock': product_data['stock'],
                    'status': 'active',
                }
            )
            
            if created:
                # Ürün resmini ekle
                image_path = os.path.join(source_dir, product_data['image'])
                if os.path.exists(image_path):
                    with open(image_path, 'rb') as img_file:
                        ProductImage.objects.create(
                            product=product,
                            image=File(img_file, name=product_data['image']),
                            is_primary=True
                        )
                    self.stdout.write(f'  ✓ {product.name} (resim eklendi)')
                else:
                    self.stdout.write(f'  ✓ {product.name} (resim bulunamadı: {image_path})')
            else:
                self.stdout.write(f'  - {product.name} (zaten mevcut)')
        
        self.stdout.write(self.style.SUCCESS('\n✓ Tüm veriler başarıyla yüklendi!'))
        self.stdout.write('\nKullanıcı Bilgileri:')
        self.stdout.write('  Admin: admin / admin123')
        self.stdout.write('  Satıcı: satici / satici123')
        self.stdout.write('  Alıcı: alici / alici123')

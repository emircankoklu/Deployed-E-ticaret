import os
import re
import sys
# Ensure project base dir is on sys.path so `config` can be imported
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from django.conf import settings

# Ensure Django is set up when running this script directly
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from products.models import Product, ProductImage

media_dir = settings.MEDIA_ROOT
files = [f for f in os.listdir(media_dir) if os.path.isfile(os.path.join(media_dir, f))]
created = 0
created_examples = []

for fname in files:
    m = re.match(r'^(\d+)', fname)
    if not m:
        continue
    pid = int(m.group(1))
    try:
        p = Product.objects.get(pk=pid)
    except Product.DoesNotExist:
        continue
    if ProductImage.objects.filter(product=p, image=fname).exists():
        continue
    pi = ProductImage(product=p)
    pi.image.name = fname
    pi.is_main = (p.images.count() == 0)
    pi.save()
    created += 1
    if len(created_examples) < 5:
        created_examples.append((p.pk, fname))

print(f'Created {created} ProductImage records')
if created_examples:
    print('Examples:')
    for ex in created_examples:
        print(ex)

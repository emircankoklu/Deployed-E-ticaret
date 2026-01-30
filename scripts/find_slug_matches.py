import os
import sys
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.db.models import Count
from products.models import Product

ROOT = BASE_DIR
EXTS = {'.png', '.jpg', '.jpeg', '.webp'}

missing = Product.objects.annotate(c=Count('images')).filter(c=0)
any_found = False
for p in missing:
    if not p.slug:
        continue
    s = p.slug.lower()
    found = []
    for root, dirs, files in os.walk(ROOT):
        for f in files:
            if os.path.splitext(f)[1].lower() in EXTS and s in f.lower():
                found.append(os.path.join(root, f))
    if found:
        any_found = True
        print('Product', p.pk, p.slug)
        for fn in found:
            print('  ', fn)

if not any_found:
    print('No slug-based matches found')

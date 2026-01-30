import os
import sys
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.db.models import Count
from products.models import Product, ProductImage
from django.conf import settings

def normalize(s):
    s = s.lower()
    s = re.sub(r'[^a-z0-9]+', '', s)
    return s

media_files = [f for f in os.listdir(settings.MEDIA_ROOT) if os.path.isfile(os.path.join(settings.MEDIA_ROOT, f))]
media_norm = {f: normalize(os.path.splitext(f)[0]) for f in media_files}

created = 0
examples = []

missing = Product.objects.annotate(c=Count('images')).filter(c=0)
for p in missing:
    name_norm = normalize(p.name)
    slug_norm = normalize(getattr(p, 'slug', '') or '')
    candidates = []
    for f, fnorm in media_norm.items():
        if slug_norm and slug_norm in fnorm:
            candidates.append(f)
        elif name_norm and name_norm in fnorm:
            candidates.append(f)
    if not candidates:
        # try partial token match: any token from slug or name
        tokens = re.split(r'[^a-z0-9]+', (p.slug or p.name).lower())
        tokens = [t for t in tokens if len(t) >= 3]
        for f, fnorm in media_norm.items():
            for t in tokens:
                tnorm = re.sub(r'[^a-z0-9]+', '', t)
                if tnorm and tnorm in fnorm:
                    candidates.append(f)
                    break
    if candidates:
        for f in candidates:
            if ProductImage.objects.filter(product=p, image=f).exists():
                continue
            pi = ProductImage(product=p)
            pi.image.name = f
            pi.is_main = (p.images.count() == 0)
            pi.save()
            created += 1
            if len(examples) < 5:
                examples.append((p.pk, f))

print(f'Fuzzy-created {created} ProductImage records')
if examples:
    print('Examples:')
    for ex in examples:
        print(ex)

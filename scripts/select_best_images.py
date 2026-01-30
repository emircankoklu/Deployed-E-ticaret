#!/usr/bin/env python3
import os
import sys
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

import django
django.setup()

from django.conf import settings
from products.models import Product, ProductImage

IMAGE_EXTS = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg'}

def find_candidates(product):
    media_root = Path(settings.MEDIA_ROOT)
    name_tokens = [t for t in re.split(r"\W+", (product.name or '').lower()) if t]
    candidates = []
    for p in media_root.rglob('*'):
        if not p.is_file():
            continue
        if p.suffix.lower() not in IMAGE_EXTS:
            continue
        nm = p.name.lower()
        # strong matches
        if str(product.pk) in nm:
            candidates.append(p)
            continue
        if getattr(product, 'slug', None) and product.slug.lower() in nm:
            candidates.append(p)
            continue
        # token matches (at least one token longer than 3 chars)
        for tok in name_tokens:
            if len(tok) > 3 and tok in nm:
                candidates.append(p)
                break
    # unique preserve order
    seen = set(); uniq = []
    for c in candidates:
        if c in seen: continue
        seen.add(c)
        uniq.append(c)
    return uniq

def ensure_productimage_for_path(product, path: Path):
    media_root = Path(settings.MEDIA_ROOT)
    rel = path.relative_to(media_root).as_posix()
    # check existing
    existing = ProductImage.objects.filter(product=product, image=rel).first()
    if existing:
        return existing, False
    pi = ProductImage(product=product)
    # set image field to relative path
    pi.image.name = rel
    pi.is_main = False
    pi.save()
    return pi, True

def pick_best_for_product(product):
    media_root = Path(settings.MEDIA_ROOT)
    candidates = find_candidates(product)
    created = 0
    for p in candidates:
        _, was_created = ensure_productimage_for_path(product, p)
        if was_created:
            created += 1

    imgs = list(ProductImage.objects.filter(product=product))
    if not imgs:
        return False, created, None

    # choose by filesize where file exists
    best = None; best_size = -1
    for img in imgs:
        try:
            fpath = Path(settings.MEDIA_ROOT) / img.image.name
            if fpath.exists():
                sz = fpath.stat().st_size
            else:
                sz = -1
        except Exception:
            sz = -1
        if sz > best_size:
            best = img
            best_size = sz

    changed = False
    if best:
        for img in imgs:
            if img.pk == best.pk:
                if not img.is_main:
                    img.is_main = True
                    img.save()
                    changed = True
            else:
                if img.is_main:
                    img.is_main = False
                    img.save()
                    changed = True
    return changed, created, best

def main():
    total_created = 0
    total_changed = 0
    changed_products = []
    for product in Product.objects.all():
        changed, created, best = pick_best_for_product(product)
        total_created += created
        if changed:
            total_changed += 1
            changed_products.append((product.pk, getattr(best, 'image', None).name if best else None))

    print(f"Products processed: {Product.objects.count()}")
    print(f"New ProductImage records created: {total_created}")
    print(f"Products whose main image changed/set: {total_changed}")
    if changed_products:
        print("Changed products and selected image:")
        for pk, img in changed_products:
            print(f" - Product {pk}: {img}")

if __name__ == '__main__':
    main()

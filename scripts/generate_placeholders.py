import os
import sys
from textwrap import wrap

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.db.models import Count
from products.models import Product, ProductImage
from django.conf import settings

try:
    from PIL import Image, ImageDraw, ImageFont
except Exception:
    raise RuntimeError('Pillow is required. Install with pip install Pillow')


def make_placeholder(text, path, size=(800, 800), bg=(245, 245, 245), fg=(70, 70, 70)):
    img = Image.new('RGB', size, color=bg)
    draw = ImageDraw.Draw(img)
    # try a truetype font if available, else default
    try:
        font = ImageFont.truetype('arial.ttf', 36)
    except Exception:
        font = ImageFont.load_default()

    max_width = size[0] - 40
    lines = []
    for paragraph in text.split('\n'):
        lines += wrap(paragraph, width=30)

    # compute sizes using font.getsize (compat)
    def text_size(s, f):
        try:
            return f.getsize(s)
        except Exception:
            try:
                return draw.textbbox((0,0), s, font=f)[2:4]
            except Exception:
                return (len(s)*6, 10)

    # reduce font size if too many lines
    while True:
        text_height = sum([text_size(line, font)[1] + 6 for line in lines])
        if text_height < size[1] - 200:
            break
        try:
            fs = getattr(font, 'size', None)
            if fs is None:
                break
            fs = fs - 4
            if fs < 10:
                break
            font = ImageFont.truetype('arial.ttf', fs)
        except Exception:
            break

    # center vertically
    total_h = sum([text_size(line, font)[1] + 6 for line in lines])
    y = (size[1] - total_h) // 2
    for line in lines:
        w, h = text_size(line, font)
        x = (size[0] - w) // 2
        draw.text((x, y), line, font=font, fill=fg)
        y += h + 6

    img.save(path, format='PNG')


def main():
    media_root = settings.MEDIA_ROOT
    if not os.path.isdir(media_root):
        os.makedirs(media_root, exist_ok=True)

    missing = Product.objects.annotate(c=Count('images')).filter(c=0)
    print('Products missing images:', missing.count())
    created = 0
    examples = []
    for p in missing:
        fname = f'{p.pk}_placeholder.png'
        fpath = os.path.join(media_root, fname)
        # produce short text
        text = p.name if p.name else f'Product {p.pk}'
        make_placeholder(text, fpath)
        # create ProductImage
        if not ProductImage.objects.filter(product=p, image=fname).exists():
            pi = ProductImage(product=p)
            pi.image.name = fname
            pi.is_main = True
            pi.save()
            created += 1
            examples.append((p.pk, fname))
    # Ensure only one is_main per product
    for p in Product.objects.all():
        imgs = p.images.order_by('order').all()
        if imgs.count() > 1:
            # set first as main, others false
            first = imgs.first()
            for img in imgs:
                img.is_main = (img.pk == first.pk)
                img.save()

    print(f'Created {created} placeholder ProductImage records')
    if examples:
        print('Examples:', examples[:10])


if __name__ == '__main__':
    main()

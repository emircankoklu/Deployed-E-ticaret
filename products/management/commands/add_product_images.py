"""
Management command to add placeholder images to products without images.
Usage: python manage.py add_product_images
"""
import os
import requests
from io import BytesIO
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from products.models import Product, ProductImage


class Command(BaseCommand):
    help = 'Add placeholder images to products without images'

    def add_arguments(self, parser):
        parser.add_argument(
            '--from-url',
            type=str,
            help='Download placeholder images from this URL pattern. Use {id} for product ID.',
        )
        parser.add_argument(
            '--from-folder',
            type=str,
            help='Add images from this folder. Files should be named as product_id.jpg or product_slug.jpg',
        )

    def handle(self, *args, **options):
        products_without_images = Product.objects.filter(images__isnull=True)
        count = products_without_images.count()
        
        if count == 0:
            self.stdout.write(self.style.SUCCESS('All products have images!'))
            return
        
        self.stdout.write(f'Found {count} products without images.')
        
        if options['from_folder']:
            self.add_from_folder(products_without_images, options['from_folder'])
        elif options['from_url']:
            self.add_from_url(products_without_images, options['from_url'])
        else:
            self.stdout.write(self.style.WARNING(
                'No source specified. Use --from-folder or --from-url.\n'
                'Example: python manage.py add_product_images --from-folder media/product_images/'
            ))
            self.stdout.write('\nProducts without images:')
            for product in products_without_images[:20]:
                self.stdout.write(f'  - ID: {product.id}, Slug: {product.slug}, Name: {product.name[:50]}')
            if count > 20:
                self.stdout.write(f'  ... and {count - 20} more')

    def add_from_folder(self, products, folder_path):
        """Add images from a local folder"""
        if not os.path.exists(folder_path):
            self.stdout.write(self.style.ERROR(f'Folder not found: {folder_path}'))
            return
        
        added = 0
        for product in products:
            # Try to find image by ID or slug
            possible_names = [
                f'{product.id}.jpg', f'{product.id}.png', f'{product.id}.webp',
                f'{product.slug}.jpg', f'{product.slug}.png', f'{product.slug}.webp',
            ]
            
            for filename in possible_names:
                filepath = os.path.join(folder_path, filename)
                if os.path.exists(filepath):
                    with open(filepath, 'rb') as f:
                        image_content = ContentFile(f.read(), name=filename)
                        ProductImage.objects.create(
                            product=product,
                            image=image_content,
                            is_main=True
                        )
                        self.stdout.write(f'Added image for: {product.name[:40]}')
                        added += 1
                        break
        
        self.stdout.write(self.style.SUCCESS(f'Added {added} images.'))

    def add_from_url(self, products, url_pattern):
        """Download images from URL"""
        added = 0
        for product in products:
            url = url_pattern.replace('{id}', str(product.id)).replace('{slug}', product.slug)
            try:
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    filename = f'{product.id}.jpg'
                    image_content = ContentFile(response.content, name=filename)
                    ProductImage.objects.create(
                        product=product,
                        image=image_content,
                        is_main=True
                    )
                    self.stdout.write(f'Downloaded image for: {product.name[:40]}')
                    added += 1
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'Failed for {product.id}: {e}'))
        
        self.stdout.write(self.style.SUCCESS(f'Downloaded {added} images.'))

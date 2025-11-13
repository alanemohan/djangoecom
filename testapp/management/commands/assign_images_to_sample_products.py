from django.core.management.base import BaseCommand
from django.utils.text import slugify
from django.conf import settings
from django.core.files import File
import os

from testapp.models import Product, Category, Tag


class Command(BaseCommand):
    help = "Assign real images from media/products to existing 'Sample Product N' rows and set categories"

    def handle(self, *args, **options):
        media_dir = os.path.join(settings.BASE_DIR, 'media', 'products', 'main', 'products')
        if not os.path.isdir(media_dir):
            self.stdout.write(self.style.ERROR(f'Media directory not found: {media_dir}'))
            return

        files = sorted([f for f in os.listdir(media_dir) if os.path.isfile(os.path.join(media_dir, f))])
        if not files:
            self.stdout.write(self.style.ERROR('No image files found under media/products/main/products'))
            return

        # get sample products ordered by pk
        samples = list(Product.objects.filter(slug__startswith='sample-product').order_by('pk'))
        if not samples:
            self.stdout.write(self.style.WARNING('No sample products found (slug starts with sample-product)'))
            return

        tags = []
        for t in ['new', 'popular', 'sale']:
            tag, _ = Tag.objects.get_or_create(name=t)
            tags.append(tag)

        created = 0
        for i, prod in enumerate(samples):
            img = files[i % len(files)]
            base = os.path.splitext(img)[0]
            parts = base.split('-')
            cat_key = parts[0] if parts else 'default'
            cat_name = cat_key.replace('_', ' ').title()
            cat_obj, _ = Category.objects.get_or_create(name=cat_name, defaults={'description': f'{cat_name} (auto)'})

            human = ' '.join([p.capitalize() for p in base.split('-')])

            # update product
            prod.name = human
            # keep existing slug to avoid collisions with other product slugs
            prod.category = cat_obj
            prod.is_active = True
            # keep existing price/stock if present
            if not prod.price:
                prod.price = 19.99
            if not prod.stock:
                prod.stock = 10
            prod.save()
            prod.tags.set(tags[: (len(human) % len(tags)) + 1])

            # attach main image
            img_path = os.path.join(media_dir, img)
            if os.path.exists(img_path):
                with open(img_path, 'rb') as f:
                    prod.main_image.save(img, File(f), save=True)
            created += 1

        self.stdout.write(self.style.SUCCESS(f'Updated {created} sample products with real images and categories.'))

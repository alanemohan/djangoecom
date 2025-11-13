from django.core.management.base import BaseCommand
from django.utils.text import slugify
from decimal import Decimal
import os

from django.conf import settings
from django.core.files import File

from testapp.models import Category, Product, Tag, ProductImage


class Command(BaseCommand):
    help = 'Seed the database with sample products using local real images in media/products'

    def handle(self, *args, **options):
        # create some common tags
        tags = []
        for t in ['new', 'popular', 'sale']:
            tag, _ = Tag.objects.get_or_create(name=t)
            tags.append(tag)

        media_dir = os.path.join(settings.BASE_DIR, 'media', 'products', 'main', 'products')
        if not os.path.isdir(media_dir):
            self.stdout.write(self.style.ERROR(f'Media directory not found: {media_dir}'))
            return

        # group files by category prefix (e.g. 'jackets-model-19.jpg' -> category 'jackets')
        files = [f for f in os.listdir(media_dir) if os.path.isfile(os.path.join(media_dir, f))]
        by_cat = {}
        for fn in files:
            name_lower = fn.lower()
            parts = name_lower.split('-')
            if not parts:
                continue
            cat_key = parts[0]
            by_cat.setdefault(cat_key, []).append(fn)

        created = 0
        for cat_key, images in by_cat.items():
            # create category (capitalized)
            cat_name = cat_key.replace('_', ' ').title()
            cat_obj, _ = Category.objects.get_or_create(name=cat_name, defaults={'description': f'{cat_name} category (auto-created)'} )

            # create a product for each image in the group
            for img in images:
                # derive product name from filename: e.g. 'jackets-model-19.jpg' -> 'Jackets Model 19'
                base = os.path.splitext(img)[0]
                human = ' '.join([p.capitalize() for p in base.split('-')])
                slug = slugify(human)

                defaults = {
                    'name': human,
                    'category': cat_obj,
                    'description': f'Real image product: {human}',
                    'price': Decimal('19.99'),
                    'stock': 20,
                    'is_active': True,
                }

                product, created_flag = Product.objects.get_or_create(slug=slug, defaults=defaults)
                if created_flag:
                    created += 1
                    # attach tags
                    product.tags.set(tags[: (len(human) % len(tags)) + 1])

                # ensure main_image is set (if not, attach from media)
                img_path = os.path.join(media_dir, img)
                if os.path.exists(img_path) and (not product.main_image):
                    with open(img_path, 'rb') as f:
                        django_file = File(f)
                        # use save to populate storage and field
                        product.main_image.save(img, django_file, save=True)

                # create a couple of extra images (other images from same category)
                extra_files = [x for x in images if x != img][:2]
                for order, ex in enumerate(extra_files):
                    ex_path = os.path.join(media_dir, ex)
                    if os.path.exists(ex_path):
                        # check if we already have an identical extra image
                        existing = product.images.filter(image__icontains=os.path.splitext(ex)[0]).exists()
                        if not existing:
                            with open(ex_path, 'rb') as ef:
                                django_ex = File(ef)
                                pi = ProductImage(product=product, sort_order=order)
                                pi.image.save(ex, django_ex, save=True)

        self.stdout.write(self.style.SUCCESS(f'Seeded products from media: created {created} new Product records.'))
import os
import requests
from io import BytesIO
from django.core.management.base import BaseCommand
from django.core.files import File
from django.conf import settings
from testapp.models import Product, ProductImage

class Command(BaseCommand):
    help = 'Download category-specific images from Pexels for products'

    def add_arguments(self, parser):
        parser.add_argument('--force', action='store_true', help='Replace existing images')
        parser.add_argument('--add-secondary', action='store_true', help='Add secondary images')

    def handle(self, *args, **options):
        # Map categories to direct image URLs
        category_images = {
            'pyjama': [
                'https://images.pexels.com/photos/3775530/pexels-photo-3775530.jpeg',
                'https://images.pexels.com/photos/4725133/pexels-photo-4725133.jpeg'
            ],
            'jackets': [
                'https://images.pexels.com/photos/1124468/pexels-photo-1124468.jpeg',
                'https://images.pexels.com/photos/1183266/pexels-photo-1183266.jpeg'
            ],
            'pants': [
                'https://images.pexels.com/photos/1598507/pexels-photo-1598507.jpeg',
                'https://images.pexels.com/photos/1082529/pexels-photo-1082529.jpeg'
            ],
            'shirts': [
                'https://images.pexels.com/photos/297933/pexels-photo-297933.jpeg',
                'https://images.pexels.com/photos/428340/pexels-photo-428340.jpeg'
            ],
            'summer': [
                'https://images.pexels.com/photos/1021693/pexels-photo-1021693.jpeg',
                'https://images.pexels.com/photos/1382734/pexels-photo-1382734.jpeg'
            ],
            'winter': [
                'https://images.pexels.com/photos/8993561/pexels-photo-8993561.jpeg',
                'https://images.pexels.com/photos/3850589/pexels-photo-3850589.jpeg'
            ],
            'trousers': [
                'https://images.pexels.com/photos/3755706/pexels-photo-3755706.jpeg',
                'https://images.pexels.com/photos/1082528/pexels-photo-1082528.jpeg'
            ],
            'tshirts': [
                'https://images.pexels.com/photos/996329/pexels-photo-996329.jpeg',
                'https://images.pexels.com/photos/1656684/pexels-photo-1656684.jpeg'
            ],
        }

        products = Product.objects.select_related('category').all()
        updated = 0

        # Per-category rotation counters to avoid repeating the same image
        counters = {k: 0 for k in category_images.keys()}

        def normalize_cat(name: str) -> str:
            if not name:
                return ''
            n = ''.join([c for c in name.lower() if c.isalnum()])
            # common synonyms mapping
            if 'tshirt' in n or 'tshirts' in n or 'tee' in n:
                return 'tshirts'
            if 'trouser' in n or 'trousers' in n:
                return 'trousers'
            if 'pant' in n or 'pants' in n or 'jean' in n:
                return 'pants'
            if 'pyjama' in n or 'pajama' in n:
                return 'pyjama'
            if 'jacket' in n or 'jackets' in n:
                return 'jackets'
            if 'shirt' in n and 'tshirt' not in n:
                return 'shirts'
            if 'summer' in n:
                return 'summer'
            if 'winter' in n:
                return 'winter'
            # fallback: return the cleaned name if it directly matches a key
            if n in category_images:
                return n
            return ''

        for product in products:
            # Determine category from the Product.category (trusted source)
            category_raw = product.category.name if product.category else ''
            category = normalize_cat(category_raw)

            if not category:
                # as a fallback, try to infer from product.name
                category = normalize_cat(product.name)

            if not category:
                # No mapping available for this product
                self.stdout.write(self.style.WARNING(f"Skipping {product.name}: unknown category '{category_raw}'"))
                continue

            if product.main_image and not options['force']:
                continue  # Skip if image exists unless --force

            # Get image URL for this category (rotate per-category)
            images = category_images[category]
            idx = counters.get(category, 0) % len(images)
            img_url = images[idx]
            counters[category] = counters.get(category, 0) + 1

            try:
                
                # Download main image
                img_r = requests.get(img_url)
                img_r.raise_for_status()
                
                # Create filename based on category and product
                name_base = product.name.lower().replace(' ', '-')
                filename = f"{name_base}-main.jpg"
                
                # Save image directly from memory
                img_content = BytesIO(img_r.content)
                product.main_image.save(
                    filename,
                    File(img_content),
                    save=True
                )
                
                # Add secondary image if requested
                if options['add_secondary'] and len(images) > 1:
                    secondary_url = images[(updated + 1) % len(images)]
                    img_r2 = requests.get(secondary_url)
                    img_r2.raise_for_status()
                    
                    # Create secondary image
                    secondary_filename = f"{name_base}-secondary.jpg"
                    img_content2 = BytesIO(img_r2.content)
                    additional_img = ProductImage(product=product)
                    additional_img.image.save(
                        secondary_filename,
                        File(img_content2),
                        save=True
                    )
                
                updated += 1
                self.stdout.write(
                    self.style.SUCCESS(f"Updated images for {product.name}")
                )
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f"Error updating {product.name}: {str(e)}")
                )

        self.stdout.write(
            self.style.SUCCESS(f"Updated {updated} products with category-specific images")
        )
from django.core.management.base import BaseCommand
from django.core.files import File
from django.conf import settings
import os
from testapp.models import Product, ProductImage

class Command(BaseCommand):
    help = 'Fix product image mappings to ensure consistent category-specific images'

    def handle(self, *args, **options):
        media_dir = os.path.join(settings.BASE_DIR, 'media', 'products', 'main', 'products')
        if not os.path.exists(media_dir):
            self.stdout.write(self.style.ERROR(f'Media directory not found: {media_dir}'))
            return

        # Get all image files grouped by category
        files = [f for f in os.listdir(media_dir) if os.path.isfile(os.path.join(media_dir, f))]
        category_images = {}
        
        for filename in files:
            category_name = filename.split('-')[0].lower()
            if category_name:
                if category_name not in category_images:
                    category_images[category_name] = []
                category_images[category_name].append(filename)

        # Process each product and ensure correct image mapping
        products = Product.objects.all()
        updated = 0
        
        for product in products:
            category_key = product.category.name.lower().replace(' ', '_')
            
            # Skip if category has no images
            if category_key not in category_images or not category_images[category_key]:
                continue

            # Get available images for this category
            available_images = category_images[category_key]
            
            # Determine main image based on product slug
            product_number = ''.join(filter(str.isdigit, product.slug))
            if product_number:
                # Use modulo to cycle through available images consistently
                image_index = (int(product_number) - 1) % len(available_images)
                main_image = available_images[image_index]
                
                # Set main image if needed
                if not product.main_image or product.main_image.name.split('/')[-1] != main_image:
                    image_path = os.path.join(media_dir, main_image)
                    if os.path.exists(image_path):
                        with open(image_path, 'rb') as f:
                            django_file = File(f)
                            product.main_image.save(main_image, django_file, save=True)
                            updated += 1

                # Handle extra images (use next 2 images in sequence)
                product.images.all().delete()  # Clear existing extras
                for i in range(2):
                    next_index = (image_index + i + 1) % len(available_images)
                    extra_image = available_images[next_index]
                    image_path = os.path.join(media_dir, extra_image)
                    
                    if os.path.exists(image_path):
                        with open(image_path, 'rb') as ef:
                            django_ex = File(ef)
                            pi = ProductImage(product=product, sort_order=i)
                            pi.image.save(extra_image, django_ex, save=True)
                            updated += 1

        self.stdout.write(self.style.SUCCESS(
            f'Updated {updated} product images with consistent category-specific mappings'))
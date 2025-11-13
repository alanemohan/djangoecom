from django.core.management.base import BaseCommand
from django.core.files import File
from django.conf import settings
import os
from testapp.models import Product, ProductImage, Category

class Command(BaseCommand):
    help = 'Fix product images to match their correct categories'

    def handle(self, *args, **options):
        # Define category-specific image mappings
        category_image_map = {
            'Pants': ['pants-1.jpg', 'pants-2.jpg', 'pants-3.jpg'],
            'Shirts': ['shirt-1.jpg', 'shirt-2.jpg', 'shirt-3.jpg'],
            'Jackets': ['jacket-1.jpg', 'jacket-2.jpg', 'jacket-3.jpg'],
            'Tshirts': ['tshirt-1.jpg', 'tshirt-2.jpg', 'tshirt-3.jpg'],
            'Trousers': ['trouser-1.jpg', 'trouser-2.jpg', 'trouser-3.jpg'],
            'Winter': ['winter-1.jpg', 'winter-2.jpg', 'winter-3.jpg'],
            'Summer': ['summer-1.jpg', 'summer-2.jpg', 'summer-3.jpg'],
            'Pyjama': ['pyjama-1.jpg', 'pyjama-2.jpg', 'pyjama-3.jpg']
        }

        media_dir = os.path.join(settings.BASE_DIR, 'media', 'products', 'main', 'products')
        if not os.path.exists(media_dir):
            self.stdout.write(self.style.ERROR(f'Media directory not found: {media_dir}'))
            return

        # Get all image files in the directory
        available_files = os.listdir(media_dir)
        
        # Process each category
        for category_name, image_patterns in category_image_map.items():
            try:
                category = Category.objects.get(name=category_name)
                products = Product.objects.filter(category=category)
                
                # Get actual files for this category from available files
                category_files = [f for f in available_files if f.lower().startswith(category_name.lower().replace(' ', '-'))]
                
                if not category_files:
                    self.stdout.write(self.style.WARNING(f'No images found for category: {category_name}'))
                    continue

                # Process each product in the category
                for index, product in enumerate(products):
                    # Clear existing images
                    product.images.all().delete()
                    
                    # Get main image - cycle through available files
                    main_image = category_files[index % len(category_files)]
                    image_path = os.path.join(media_dir, main_image)
                    
                    if os.path.exists(image_path):
                        with open(image_path, 'rb') as f:
                            django_file = File(f)
                            # Set main image
                            product.main_image.save(
                                f"{category_name.lower()}-{index + 1}_main.jpg",
                                django_file,
                                save=True
                            )

                        # Add extra images - use next files in sequence
                        for extra_idx in range(2):
                            extra_file = category_files[(index + extra_idx + 1) % len(category_files)]
                            extra_path = os.path.join(media_dir, extra_file)
                            
                            if os.path.exists(extra_path):
                                with open(extra_path, 'rb') as ef:
                                    django_ex = File(ef)
                                    pi = ProductImage(product=product, sort_order=extra_idx)
                                    pi.image.save(
                                        f"{category_name.lower()}-{index + 1}_extra_{extra_idx + 1}.jpg",
                                        django_ex,
                                        save=True
                                    )

            except Category.DoesNotExist:
                self.stdout.write(self.style.WARNING(f'Category not found: {category_name}'))
                continue

        self.stdout.write(self.style.SUCCESS('Successfully fixed product images'))
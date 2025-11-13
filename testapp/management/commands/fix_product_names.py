from django.core.management.base import BaseCommand
import re
from testapp.models import Product


class Command(BaseCommand):
    help = 'Fix product names so they reflect the product.category where name contains a different category keyword'

    def handle(self, *args, **options):
        cats = ['pyjama', 'jackets', 'pants', 'shirts', 'summer', 'winter', 'trousers', 'tshirts']

        def normalize(name):
            if not name:
                return ''
            n = ''.join([c for c in name.lower() if c.isalnum()])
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
            if n in cats:
                return n
            return ''

        updated = []
        for p in Product.objects.select_related('category').all():
            name = p.name or ''
            name_cat = None
            for c in cats:
                if re.search(r"\b" + re.escape(c) + r"\b", name.lower()):
                    name_cat = c
                    break

            cat_norm = normalize(p.category.name if p.category else '')
            if name_cat and cat_norm and name_cat != cat_norm:
                new_name = re.sub(r'(?i)\b' + re.escape(name_cat) + r'\b', p.category.name.title(), name)
                self.stdout.write(self.style.SUCCESS(f"{p.pk}: '{name}' -> '{new_name}'"))
                p.name = new_name
                p.save()
                updated.append(p.pk)

        self.stdout.write(self.style.SUCCESS(f"Updated {len(updated)} products"))

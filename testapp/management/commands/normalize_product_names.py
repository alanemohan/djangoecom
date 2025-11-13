from django.core.management.base import BaseCommand
import re
from testapp.models import Product


class Command(BaseCommand):
    help = 'Normalize product names to "<Category> Model <N>" when a model number is present'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Show changes without saving')

    def handle(self, *args, **options):
        dry = options.get('dry_run')
        changed = []
        for p in Product.objects.select_related('category').all():
            name = (p.name or '').strip()
            if not name:
                continue
            # look for pattern like 'model 12' or 'model12' or trailing number
            m = re.search(r'(?i)model\s*(\d+)', name)
            if not m:
                # try trailing number e.g., 'Pants 10'
                m2 = re.search(r'(\d+)\s*$', name)
                if m2:
                    num = m2.group(1)
                else:
                    continue
            else:
                num = m.group(1)

            cat = p.category.name if p.category else None
            if not cat:
                continue

            new_name = f"{cat} Model {num}"
            if new_name != name:
                changed.append((p.pk, name, new_name))
                self.stdout.write(self.style.SUCCESS(f"{p.pk}: '{name}' -> '{new_name}'"))
                if not dry:
                    p.name = new_name
                    p.save()

        self.stdout.write(self.style.SUCCESS(f"Updated {len(changed)} products (dry={dry})"))

from django.core.management.base import BaseCommand

from cafe.models import CafeTable, Category, MenuItem


class Command(BaseCommand):
    help = 'Create starter categories, menu items, and cafe tables'

    def handle(self, *args, **options):
        categories = {
            'Coffee': ('Coffee', [('Espresso', 'Rich and intense double shot', '120', '☕'), ('Cappuccino', 'Espresso with steamed milk foam', '180', '☕'), ('Cold Brew', 'Slow-steeped smooth coffee', '220', '🧊')]),
            'Tea': ('Tea', [('Masala Chai', 'Classic spiced milk tea', '100', '🫖'), ('Green Tea', 'Fresh and calming green tea', '140', '🍵'), ('Iced Lemon Tea', 'Refreshing citrus iced tea', '160', '🍋')]),
            'Food': ('Food', [('Veg Sandwich', 'Grilled vegetables and cheese', '180', '🥪'), ('Cheese Burger', 'Brioche bun, patty and cheese', '260', '🍔'), ('French Fries', 'Crispy seasoned fries', '140', '🍟')]),
            'Desserts': ('Desserts', [('Chocolate Cake', 'Rich dark chocolate slice', '190', '🍰'), ('Tiramisu', 'Classic coffee layered dessert', '220', '🍰'), ('Brownie', 'Warm chocolate brownie', '150', '🍫')]),
        }

        for sort_order, (name, items) in enumerate(categories.values()):
            category, _ = Category.objects.get_or_create(name=name, defaults={'sort_order': sort_order})
            for item_name, description, price, emoji in items:
                MenuItem.objects.get_or_create(
                    category=category,
                    name=item_name,
                    defaults={
                        'description': description,
                        'price': price,
                        'emoji': emoji,
                        'stock': 50,
                    },
                )

        for number in range(1, 11):
            CafeTable.objects.get_or_create(number=number, defaults={'seats': 4})

        self.stdout.write(self.style.SUCCESS('Cafe data seeded successfully'))

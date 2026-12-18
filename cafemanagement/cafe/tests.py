from django.test import TestCase
from django.urls import reverse

from .models import Category, MenuItem, Order


class CafeTests(TestCase):
    def setUp(self):
        category = Category.objects.create(name='Coffee')
        self.item = MenuItem.objects.create(
            category=category,
            name='Cappuccino',
            price='180.00',
            stock=10,
        )

    def test_dashboard_and_menu_load(self):
        self.assertEqual(self.client.get(reverse('cafe:dashboard')).status_code, 200)
        self.assertContains(self.client.get(reverse('cafe:menu')), 'Cappuccino')

    def test_add_and_checkout_order(self):
        add = self.client.post(reverse('cafe:add_to_cart', args=[self.item.id]))
        self.assertEqual(add.status_code, 302)
        checkout = self.client.post(reverse('cafe:checkout'), {
            'customer_name': 'Yash',
            'payment_method': 'upi',
        })
        self.assertEqual(checkout.status_code, 302)
        order = Order.objects.get(customer_name='Yash')
        self.assertEqual(order.total, 180)
        self.item.refresh_from_db()
        self.assertEqual(self.item.stock, 9)

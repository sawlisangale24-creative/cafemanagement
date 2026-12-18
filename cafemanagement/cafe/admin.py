from django.contrib import admin
from .models import CafeTable, Category, MenuItem, Order, OrderItem


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'sort_order')


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock', 'is_available')
    list_filter = ('category', 'is_available')
    search_fields = ('name',)


@admin.register(CafeTable)
class CafeTableAdmin(admin.ModelAdmin):
    list_display = ('number', 'seats', 'is_active')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'customer_name', 'table', 'status', 'payment_method', 'total', 'created_at')
    list_filter = ('status', 'payment_method')
    inlines = [OrderItemInline]

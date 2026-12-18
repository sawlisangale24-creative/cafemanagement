from decimal import Decimal

from django.db import transaction
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import CafeTable, Category, MenuItem, Order, OrderItem


def dashboard(request):
    today = timezone.localdate()
    today_orders = Order.objects.filter(created_at__date=today)
    revenue = today_orders.filter(status__in=['served', 'ready', 'preparing']).aggregate(
        total=Sum('total')
    )['total'] or Decimal('0')
    active_orders = today_orders.exclude(status__in=['served', 'cancelled']).count()

    recent_orders = Order.objects.select_related('table').prefetch_related('items')[:8]
    sales = (
        Order.objects.filter(status__in=['served', 'ready', 'preparing'])
        .annotate(day=TruncDate('created_at'))
        .values('day')
        .annotate(total=Sum('total'))
        .order_by('-day')[:7]
    )
    context = {
        'revenue': revenue,
        'active_orders': active_orders,
        'today_order_count': today_orders.count(),
        'menu_count': MenuItem.objects.filter(is_available=True).count(),
        'recent_orders': recent_orders,
        'sales': list(reversed(sales)),
    }
    return render(request, 'cafe/dashboard.html', context)


def menu(request):
    categories = Category.objects.prefetch_related('items')
    search = request.GET.get('q', '').strip()
    category_id = request.GET.get('category')

    items = MenuItem.objects.filter(is_available=True).select_related('category')
    if search:
        items = items.filter(Q(name__icontains=search) | Q(description__icontains=search))
    if category_id:
        items = items.filter(category_id=category_id)

    return render(request, 'cafe/menu.html', {
        'categories': categories,
        'items': items,
        'search': search,
        'selected_category': category_id,
    })


def _cart(request):
    return request.session.setdefault('cart', {})


def _cart_items(request):
    cart = _cart(request)
    item_ids = [int(item_id) for item_id in cart]
    items = MenuItem.objects.filter(id__in=item_ids, is_available=True)
    rows = []
    total = Decimal('0')
    for item in items:
        quantity = int(cart.get(str(item.id), 0))
        subtotal = item.price * quantity
        total += subtotal
        rows.append({'item': item, 'quantity': quantity, 'subtotal': subtotal})
    return rows, total


@require_POST
def add_to_cart(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id, is_available=True)
    cart = _cart(request)
    key = str(item.id)
    quantity = int(cart.get(key, 0)) + 1
    if quantity <= item.stock:
        cart[key] = quantity
        request.session.modified = True
    return redirect(request.META.get('HTTP_REFERER') or 'cafe:menu')


@require_POST
def update_cart(request, item_id):
    item = get_object_or_404(MenuItem, id=item_id)
    quantity = max(0, int(request.POST.get('quantity', 0)))
    cart = _cart(request)
    key = str(item.id)
    if quantity == 0:
        cart.pop(key, None)
    else:
        cart[key] = min(quantity, item.stock)
    request.session.modified = True
    return redirect('cafe:cart')


@require_POST
def remove_from_cart(request, item_id):
    cart = _cart(request)
    cart.pop(str(item_id), None)
    request.session.modified = True
    return redirect('cafe:cart')


def cart(request):
    rows, total = _cart_items(request)
    return render(request, 'cafe/cart.html', {
        'rows': rows,
        'total': total,
        'tables': CafeTable.objects.filter(is_active=True),
    })


@require_POST
def checkout(request):
    rows, total = _cart_items(request)
    if not rows:
        return redirect('cafe:menu')

    customer_name = request.POST.get('customer_name', '').strip()
    if not customer_name:
        return redirect('cafe:cart')

    table_id = request.POST.get('table')
    table = CafeTable.objects.filter(id=table_id, is_active=True).first() if table_id else None

    with transaction.atomic():
        order = Order.objects.create(
            customer_name=customer_name,
            table=table,
            payment_method=request.POST.get('payment_method', 'cash'),
            notes=request.POST.get('notes', '').strip(),
            total=total,
            status='pending',
        )
        for row in rows:
            item = MenuItem.objects.select_for_update().get(id=row['item'].id)
            if item.stock < row['quantity']:
                transaction.set_rollback(True)
                return redirect('cafe:cart')
            item.stock -= row['quantity']
            item.save(update_fields=['stock'])
            OrderItem.objects.create(
                order=order,
                menu_item=item,
                quantity=row['quantity'],
                unit_price=item.price,
            )

    request.session['cart'] = {}
    request.session.modified = True
    return redirect('cafe:order_detail', order_id=order.id)


def orders(request):
    status = request.GET.get('status')
    orders_qs = Order.objects.select_related('table').prefetch_related('items')
    if status:
        orders_qs = orders_qs.filter(status=status)
    return render(request, 'cafe/orders.html', {
        'orders': orders_qs,
        'status': status,
        'status_choices': Order.STATUS_CHOICES,
    })


def order_detail(request, order_id):
    order = get_object_or_404(
        Order.objects.select_related('table').prefetch_related('items__menu_item'),
        id=order_id,
    )
    return render(request, 'cafe/order_detail.html', {
        'order': order,
        'status_choices': Order.STATUS_CHOICES,
    })


@require_POST
def update_order_status(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    status = request.POST.get('status')
    if status in dict(Order.STATUS_CHOICES):
        order.status = status
        order.save(update_fields=['status'])
    return redirect(request.META.get('HTTP_REFERER') or 'cafe:order_detail')

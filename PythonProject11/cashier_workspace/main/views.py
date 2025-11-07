from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db import transaction
from django.db.models import Sum, Count, F, Q, Avg
from datetime import datetime, timedelta
from django.utils import timezone
import json
import csv
import logging
import random
from decimal import Decimal

from .models import Product, Category, Price, Stock, Cashier, Receipt, ReceiptItem, Discount, Return
from .forms import ProductForm, CategoryForm

logger = logging.getLogger(__name__)


# Декораторы для проверки прав
def staff_required(view_func):
    return user_passes_test(lambda u: u.is_staff)(view_func)


@login_required
def index(request):
    """Главная страница кассира"""
    products_with_data = Product.objects.filter(
        stock__quantity__gt=0,
        prices__is_active=True
    ).select_related('category', 'stock').prefetch_related('prices').distinct()

    categories = Category.objects.all()

    # Товары с низким остатком для уведомления
    low_stock_products = Product.objects.filter(stock__quantity__lt=10).select_related('stock')

    context = {
        'products': products_with_data,
        'categories': categories,
        'low_stock_products': low_stock_products,
    }
    return render(request, 'main/index.html', context)


@login_required
def product_list(request):
    """Страница управления товарами с поиском и фильтрацией"""
    category_filter = request.GET.get('category', '')
    search_query = request.GET.get('search', '')

    products = Product.objects.all().select_related('category', 'stock').prefetch_related('prices')

    if category_filter:
        products = products.filter(category_id=category_filter)
    if search_query:
        products = products.filter(name__icontains=search_query)

    form = ProductForm()
    category_form = CategoryForm()
    categories = Category.objects.all()

    if request.method == 'POST':
        if 'add_product' in request.POST:
            form = ProductForm(request.POST)
            if form.is_valid():
                with transaction.atomic():
                    product = form.save()
                    selling_price = form.cleaned_data['selling_price']
                    Price.objects.create(
                        product=product,
                        selling_price=selling_price,
                        is_active=True
                    )
                    Stock.objects.create(product=product, quantity=0)
                messages.success(request, 'Товар успешно добавлен!')
                return redirect('main:product_list')

        elif 'add_category' in request.POST:
            category_form = CategoryForm(request.POST)
            if category_form.is_valid():
                category_form.save()
                messages.success(request, 'Категория успешно добавлена!')
                return redirect('main:product_list')

    context = {
        'products': products,
        'form': form,
        'category_form': category_form,
        'categories': categories,
        'selected_category': category_filter,
        'search_query': search_query,
    }
    return render(request, 'main/products.html', context)


@login_required
def search_products(request):
    """Поиск товаров (AJAX)"""
    query = request.GET.get('q', '')
    if query:
        products = Product.objects.filter(
            Q(name__icontains=query) | Q(barcode__icontains=query)
        ).filter(
            stock__quantity__gt=0,
            prices__is_active=True
        ).select_related('stock').prefetch_related('prices').distinct()[:10]

        results = []
        for product in products:
            current_price = product.prices.filter(is_active=True).first()
            if current_price:
                results.append({
                    'id': product.id,
                    'name': product.name,
                    'price': str(current_price.selling_price),
                    'quantity': product.stock.quantity,
                    'barcode': product.barcode,
                })
        return JsonResponse(results, safe=False)
    return JsonResponse([], safe=False)


@login_required
@transaction.atomic
def process_sale(request):
    """Обработка продажи"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            items = data.get('items', [])
            payment_method = data.get('payment_method', 'CASH')

            if not items:
                return JsonResponse({'success': False, 'error': 'Нет товаров в чеке'})

            cashier, created = Cashier.objects.get_or_create(
                user=request.user,
                defaults={'full_name': request.user.get_full_name() or request.user.username}
            )

            receipt = Receipt.objects.create(
                cashier=cashier,
                payment_method=payment_method
            )
            total_amount = 0

            for item in items:
                product = get_object_or_404(Product, id=item['product_id'])
                quantity = int(item['quantity'])

                if product.stock.quantity < quantity:
                    receipt.delete()
                    return JsonResponse({
                        'success': False,
                        'error': f'Недостаточно товара: {product.name} (остаток: {product.stock.quantity} шт.)'
                    })

                current_price = product.prices.filter(is_active=True).first()
                if not current_price:
                    receipt.delete()
                    return JsonResponse({
                        'success': False,
                        'error': f'Не установлена цена для товара: {product.name}'
                    })

                ReceiptItem.objects.create(
                    receipt=receipt,
                    product=product,
                    quantity=quantity,
                    selling_price=current_price.selling_price
                )

                product.stock.quantity -= quantity
                product.stock.save()

                total_amount += quantity * current_price.selling_price

            receipt.total_amount = total_amount
            receipt.save()

            # Логирование
            logger.info(f"Sale processed: Receipt #{receipt.id}, Amount: {total_amount}, Cashier: {cashier.full_name}")

            return JsonResponse({
                'success': True,
                'receipt_id': receipt.id,
                'total_amount': str(total_amount)
            })

        except Exception as e:
            logger.error(f"Sale error: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)})

    return JsonResponse({'success': False, 'error': 'Неверный метод запроса'})


@login_required
def receipt_detail(request, receipt_id):
    """Детальный просмотр чека"""
    receipt = get_object_or_404(Receipt, id=receipt_id)
    return render(request, 'main/receipt_detail.html', {'receipt': receipt})


@login_required
def reports(request):
    """Страница отчетов"""
    today = timezone.now().date()
    today_sales = Receipt.objects.filter(created_at__date=today)
    today_total = today_sales.aggregate(total=Sum('total_amount'))['total'] or 0
    today_count = today_sales.count()

    popular_products = ReceiptItem.objects.values(
        'product__name'
    ).annotate(
        total_sold=Sum('quantity'),
        total_revenue=Sum(F('quantity') * F('selling_price'))
    ).order_by('-total_sold')[:10]

    last_week = timezone.now() - timedelta(days=7)
    daily_sales = Receipt.objects.filter(
        created_at__gte=last_week
    ).extra(
        {'sale_date': "date(created_at)"}
    ).values('sale_date').annotate(
        daily_total=Sum('total_amount'),
        daily_count=Count('id')
    ).order_by('sale_date')

    low_stock = Stock.objects.filter(quantity__lt=10).select_related('product')[:10]

    context = {
        'today_total': today_total,
        'today_count': today_count,
        'popular_products': popular_products,
        'daily_sales': daily_sales,
        'low_stock': low_stock,
    }
    return render(request, 'main/reports.html', context)


@login_required
def dashboard(request):
    """Дашборд с аналитикой"""
    # Статистика за сегодня
    today = timezone.now().date()
    today_sales = Receipt.objects.filter(created_at__date=today)
    today_total = today_sales.aggregate(total=Sum('total_amount'))['total'] or 0
    today_count = today_sales.count()

    # Статистика за последние 7 дней
    sales_data = Receipt.objects.filter(
        created_at__gte=timezone.now() - timedelta(days=7)
    ).extra({
        'date': "date(created_at)"
    }).values('date').annotate(
        total=Sum('total_amount'),
        count=Count('id')
    ).order_by('date')

    # Топ товаров
    top_products = ReceiptItem.objects.values(
        'product__name'
    ).annotate(
        total_sold=Sum('quantity'),
        total_revenue=Sum(F('quantity') * F('selling_price'))
    ).order_by('-total_sold')[:5]

    # Статистика по кассирам
    cashier_stats = Receipt.objects.values(
        'cashier__full_name'
    ).annotate(
        total_sales=Sum('total_amount'),
        receipt_count=Count('id'),
        avg_receipt=Avg('total_amount')
    ).order_by('-total_sales')[:5]

    # Дополнительная статистика для дашборда
    total_products = Product.objects.count()
    low_stock_count = Stock.objects.filter(quantity__lt=10).count()
    cashiers_count = Cashier.objects.filter(is_active=True).count()

    context = {
        'today_total': today_total,
        'today_count': today_count,
        'sales_data': list(sales_data),
        'top_products': top_products,
        'cashier_stats': cashier_stats,
        'total_products': total_products,
        'low_stock_count': low_stock_count,
        'cashiers_count': cashiers_count,
    }
    return render(request, 'main/dashboard.html', context)


@login_required
def sales_report(request):
    """Детальный отчет по продажам (AJAX)"""
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    receipts = Receipt.objects.all().select_related('cashier').prefetch_related('items')

    if start_date:
        receipts = receipts.filter(created_at__date__gte=start_date)
    if end_date:
        receipts = receipts.filter(created_at__date__lte=end_date)

    report_data = []
    for receipt in receipts:
        report_data.append({
            'id': receipt.id,
            'date': receipt.created_at.strftime('%d.%m.%Y %H:%M'),
            'cashier': receipt.cashier.full_name,
            'total_amount': receipt.total_amount,
            'items_count': receipt.items.count(),
            'payment_method': receipt.get_payment_method_display()
        })

    return JsonResponse(report_data, safe=False)


@login_required
@staff_required
def export_sales_csv(request):
    """Экспорт продаж в CSV"""
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')

    receipts = Receipt.objects.all().select_related('cashier')

    if start_date:
        receipts = receipts.filter(created_at__date__gte=start_date)
    if end_date:
        receipts = receipts.filter(created_at__date__lte=end_date)

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="sales_report.csv"'

    writer = csv.writer(response)
    writer.writerow(['ID чека', 'Дата и время', 'Кассир', 'Сумма', 'Способ оплаты', 'Кол-во позиций'])

    for receipt in receipts:
        writer.writerow([
            receipt.id,
            receipt.created_at.strftime('%d.%m.%Y %H:%M'),
            receipt.cashier.full_name,
            receipt.total_amount,
            receipt.get_payment_method_display(),
            receipt.items.count()
        ])

    return response


@login_required
@staff_required
def get_receipt_products(request, receipt_id):
    """Получить товары из чека (AJAX)"""
    try:
        receipt = get_object_or_404(Receipt, id=receipt_id)
        products = []

        for item in receipt.items.all():
            products.append({
                'id': item.product.id,
                'name': item.product.name,
                'max_quantity': item.quantity,
                'price': str(item.selling_price)
            })

        return JsonResponse({'success': True, 'products': products})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@staff_required
def process_return(request):
    """Обработка возврата товара"""
    if request.method == 'POST':
        try:
            receipt_id = request.POST.get('receipt_id')
            product_id = request.POST.get('product_id')
            quantity = int(request.POST.get('quantity', 0))
            reason = request.POST.get('reason', 'OTHER')
            description = request.POST.get('description', '')

            receipt = get_object_or_404(Receipt, id=receipt_id)
            product = get_object_or_404(Product, id=product_id)
            cashier = get_object_or_404(Cashier, user=request.user)

            # Проверяем, что товар был в этом чеке
            receipt_item = receipt.items.filter(product=product).first()
            if not receipt_item:
                messages.error(request, 'Этот товар не найден в указанном чеке')
                return redirect('main:returns')

            if quantity <= 0:
                messages.error(request, 'Количество должно быть больше 0')
                return redirect('main:returns')

            if quantity > receipt_item.quantity:
                messages.error(request,
                               f'Количество возврата ({quantity}) превышает купленное количество ({receipt_item.quantity})')
                return redirect('main:returns')

            # Создаем возврат
            Return.objects.create(
                receipt=receipt,
                product=product,
                quantity=quantity,
                reason=reason,
                description=description,
                cashier=cashier
            )

            # Возвращаем товар на склад
            product.stock.quantity += quantity
            product.stock.save()

            messages.success(request, f'Возврат товара "{product.name}" оформлен успешно')

        except Exception as e:
            messages.error(request, f'Ошибка при оформлении возврата: {str(e)}')

    return redirect('main:returns')


@login_required
@staff_required
def returns_list(request):
    """Список возвратов"""
    returns = Return.objects.all().select_related('receipt', 'product', 'cashier').order_by('-created_at')
    products = Product.objects.all()

    # Получаем все чеки для выпадающего списка
    receipts = Receipt.objects.all().order_by('-created_at')[:50]  # Последние 50 чеков

    context = {
        'returns': returns,
        'products': products,
        'receipts': receipts,
    }
    return render(request, 'main/returns.html', context)


@login_required
def update_stock(request, product_id):
    """Обновление остатков товара"""
    if request.method == 'POST' and request.user.is_staff:
        try:
            product = get_object_or_404(Product, id=product_id)
            new_quantity = int(request.POST.get('quantity', 0))

            product.stock.quantity = new_quantity
            product.stock.save()

            messages.success(request, f'Остаток товара "{product.name}" обновлен до {new_quantity} шт.')
        except Exception as e:
            messages.error(request, f'Ошибка при обновлении остатка: {str(e)}')

    return redirect('main:product_list')


@login_required
@staff_required
def fill_test_data(request):
    """Заполнение базы тестовыми данными"""
    try:
        with transaction.atomic():
            # Создаем категории
            categories_data = [
                {'name': 'Молочные продукты', 'description': 'Молоко, сыр, йогурты'},
                {'name': 'Бакалея', 'description': 'Крупы, макароны, специи'},
                {'name': 'Напитки', 'description': 'Соки, воды, газировки'},
                {'name': 'Хлебобулочные изделия', 'description': 'Хлеб, булки, выпечка'},
            ]

            categories = []
            for cat_data in categories_data:
                category, created = Category.objects.get_or_create(
                    name=cat_data['name'],
                    defaults={'description': cat_data['description']}
                )
                categories.append(category)

            # Создаем товары с ценами и остатками
            products_data = [
                {'name': 'Молоко 2.5%', 'purchase_price': 65.00, 'selling_price': 85.50, 'quantity': 50,
                 'category': categories[0], 'barcode': '1234567890123'},
                {'name': 'Сыр Российский', 'purchase_price': 350.00, 'selling_price': 450.00, 'quantity': 25,
                 'category': categories[0], 'barcode': '1234567890124'},
                {'name': 'Йогурт фруктовый', 'purchase_price': 45.00, 'selling_price': 65.00, 'quantity': 30,
                 'category': categories[0], 'barcode': '1234567890125'},
                {'name': 'Гречка', 'purchase_price': 80.00, 'selling_price': 120.00, 'quantity': 40,
                 'category': categories[1], 'barcode': '1234567890126'},
                {'name': 'Рис', 'purchase_price': 65.00, 'selling_price': 95.00, 'quantity': 35,
                 'category': categories[1], 'barcode': '1234567890127'},
                {'name': 'Сок апельсиновый', 'purchase_price': 85.00, 'selling_price': 110.00, 'quantity': 20,
                 'category': categories[2], 'barcode': '1234567890128'},
                {'name': 'Вода минеральная', 'purchase_price': 25.00, 'selling_price': 45.00, 'quantity': 60,
                 'category': categories[2], 'barcode': '1234567890129'},
                {'name': 'Хлеб Бородинский', 'purchase_price': 35.00, 'selling_price': 55.00, 'quantity': 15,
                 'category': categories[3], 'barcode': '1234567890130'},
            ]

            for prod_data in products_data:
                product, created = Product.objects.get_or_create(
                    barcode=prod_data['barcode'],
                    defaults={
                        'name': prod_data['name'],
                        'purchase_price': prod_data['purchase_price'],
                        'category': prod_data['category']
                    }
                )
                if created:
                    Price.objects.create(
                        product=product,
                        selling_price=prod_data['selling_price'],
                        is_active=True
                    )
                    Stock.objects.create(
                        product=product,
                        quantity=prod_data['quantity']
                    )

            # Создаем тестового кассира
            from django.contrib.auth.models import User
            if not User.objects.filter(username='cashier1').exists():
                user = User.objects.create_user(
                    username='cashier1',
                    password='12345',
                    first_name='Иван',
                    last_name='Петров'
                )
                Cashier.objects.create(user=user, full_name='Иван Петров')

        messages.success(request, 'Тестовые данные успешно созданы! Логин: cashier1, Пароль: 12345')

    except Exception as e:
        messages.error(request, f'Ошибка при создании тестовых данных: {str(e)}')

    return redirect('main:product_list')


@login_required
@staff_required
def generate_demo_sales(request):
    """Генерация демо-продаж для тестирования"""
    try:
        # Получаем кассира
        cashier, created = Cashier.objects.get_or_create(
            user=request.user,
            defaults={'full_name': request.user.get_full_name() or request.user.username}
        )

        products = list(Product.objects.filter(stock__quantity__gt=0))

        if not products:
            messages.error(request, 'Нет товаров для создания демо-продаж')
            return redirect('main:dashboard')

        created_receipts = 0

        # Создаем 10 случайных чеков за последнюю неделю
        for i in range(10):
            try:
                with transaction.atomic():
                    # Случайная дата за последние 7 дней
                    random_days = random.randint(0, 6)
                    random_hours = random.randint(0, 23)
                    random_minutes = random.randint(0, 59)

                    receipt_date = timezone.now() - timedelta(
                        days=random_days,
                        hours=random_hours,
                        minutes=random_minutes
                    )

                    receipt = Receipt.objects.create(
                        cashier=cashier,
                        payment_method=random.choice(['CASH', 'CARD', 'MIXED']),
                        created_at=receipt_date
                    )

                    total_amount = Decimal('0.00')
                    items_count = random.randint(1, min(5, len(products)))

                    # Выбираем случайные товары
                    selected_products = random.sample(products, items_count)

                    for product in selected_products:
                        quantity = random.randint(1, min(3, product.stock.quantity))
                        current_price = product.prices.filter(is_active=True).first()

                        if current_price and quantity > 0:
                            # Создаем позицию в чеке
                            ReceiptItem.objects.create(
                                receipt=receipt,
                                product=product,
                                quantity=quantity,
                                selling_price=current_price.selling_price
                            )

                            # Обновляем остаток
                            product.stock.quantity -= quantity
                            product.stock.save()

                            # Считаем сумму
                            total_amount += Decimal(quantity) * current_price.selling_price

                    # Обновляем итоговую сумму чека
                    if total_amount > 0:
                        receipt.total_amount = total_amount
                        receipt.save()
                        created_receipts += 1
                    else:
                        # Если сумма 0, удаляем чек
                        receipt.delete()

            except Exception as e:
                # Продолжаем генерировать остальные чеки при ошибке
                logger.error(f"Error generating receipt {i}: {str(e)}")
                continue

        if created_receipts > 0:
            messages.success(request, f'Успешно создано {created_receipts} демо-чеков!')
        else:
            messages.warning(request, 'Не удалось создать демо-чеки. Проверьте наличие товаров с ценами.')

    except Exception as e:
        logger.error(f"Demo sales generation error: {str(e)}")
        messages.error(request, f'Ошибка при генерации демо-продаж: {str(e)}')

    return redirect('main:dashboard')
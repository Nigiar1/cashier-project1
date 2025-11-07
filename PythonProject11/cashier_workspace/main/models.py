from django.db import models
from django.contrib.auth.models import User
from decimal import Decimal
from django.utils import timezone


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Название категории')
    description = models.TextField(blank=True, verbose_name='Описание')

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=200, verbose_name='Наименование товара')
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Закупочная цена')
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name='Категория')
    barcode = models.CharField(max_length=50, unique=True, blank=True, null=True, verbose_name='Штрих-код')

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'

    def __str__(self):
        return f"{self.name}"


class Price(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='prices')
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Продажная цена')
    start_date = models.DateTimeField(auto_now_add=True, verbose_name='Дата начала действия')
    end_date = models.DateTimeField(blank=True, null=True, verbose_name='Дата окончания действия')
    is_active = models.BooleanField(default=True, verbose_name='Актуальная цена')

    class Meta:
        verbose_name = 'Цена'
        verbose_name_plural = 'Цены'
        ordering = ['-start_date']

    def __str__(self):
        return f"{self.product.name} - {self.selling_price} руб."


class Stock(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='stock')
    quantity = models.IntegerField(default=0, verbose_name='Количество на складе')
    last_updated = models.DateTimeField(auto_now=True, verbose_name='Последнее обновление')

    class Meta:
        verbose_name = 'Остаток'
        verbose_name_plural = 'Остатки'

    def __str__(self):
        return f"{self.product.name} - {self.quantity} шт."


class Cashier(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=100, verbose_name='ФИО кассира')
    employment_date = models.DateField(default=timezone.now, verbose_name='Дата приема на работу')
    is_active = models.BooleanField(default=True, verbose_name='Активен')

    class Meta:
        verbose_name = 'Кассир'
        verbose_name_plural = 'Кассиры'

    def __str__(self):
        return self.full_name


class Receipt(models.Model):
    PAYMENT_METHODS = [
        ('CASH', 'Наличные'),
        ('CARD', 'Карта'),
        ('MIXED', 'Смешанная оплата'),
    ]

    cashier = models.ForeignKey(Cashier, on_delete=models.PROTECT, verbose_name='Кассир')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата и время продажи')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name='Итоговая сумма')
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='CASH',
                                      verbose_name='Способ оплаты')

    class Meta:
        verbose_name = 'Чек'
        verbose_name_plural = 'Чеки'
        ordering = ['-created_at']

    def __str__(self):
        return f"Чек #{self.id} от {self.created_at.strftime('%d.%m.%Y %H:%M')}"


class ReceiptItem(models.Model):
    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name='Товар')
    quantity = models.IntegerField(verbose_name='Количество')
    selling_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Цена продажи')

    class Meta:
        verbose_name = 'Позиция в чеке'
        verbose_name_plural = 'Позиции в чеке'
        unique_together = ['receipt', 'product']

    def get_total(self):
        return self.quantity * self.selling_price

    def __str__(self):
        return f"{self.product.name} - {self.quantity} шт."


class Discount(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='Товар')
    percentage = models.IntegerField(default=0, verbose_name='Процент скидки')
    start_date = models.DateTimeField(default=timezone.now, verbose_name='Дата начала')
    end_date = models.DateTimeField(verbose_name='Дата окончания')
    is_active = models.BooleanField(default=True, verbose_name='Активна')

    class Meta:
        verbose_name = 'Скидка'
        verbose_name_plural = 'Скидки'

    def __str__(self):
        return f"{self.product.name} - {self.percentage}%"


class Return(models.Model):
    RETURN_REASONS = [
        ('DEFECTIVE', 'Бракованный товар'),
        ('WRONG_SIZE', 'Не подошел размер'),
        ('WRONG_COLOR', 'Не подошел цвет'),
        ('OTHER', 'Другая причина'),
    ]

    receipt = models.ForeignKey(Receipt, on_delete=models.CASCADE, verbose_name='Чек')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='Товар')
    quantity = models.IntegerField(verbose_name='Количество')
    reason = models.CharField(max_length=20, choices=RETURN_REASONS, default='OTHER', verbose_name='Причина возврата')
    description = models.TextField(blank=True, verbose_name='Описание')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата возврата')
    cashier = models.ForeignKey(Cashier, on_delete=models.PROTECT, verbose_name='Кассир')

    class Meta:
        verbose_name = 'Возврат'
        verbose_name_plural = 'Возвраты'

    def __str__(self):
        return f"Возврат {self.product.name} - {self.quantity} шт."
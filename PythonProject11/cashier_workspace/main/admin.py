from django.contrib import admin
from .models import Category, Product, Price, Stock, Cashier, Receipt, ReceiptItem, Discount, Return

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name']

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'purchase_price', 'category', 'barcode']
    list_filter = ['category']
    search_fields = ['name', 'barcode']

@admin.register(Price)
class PriceAdmin(admin.ModelAdmin):
    list_display = ['product', 'selling_price', 'start_date', 'is_active']
    list_filter = ['is_active', 'start_date']
    search_fields = ['product__name']

@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ['product', 'quantity', 'last_updated']
    list_filter = ['last_updated']
    search_fields = ['product__name']

@admin.register(Cashier)
class CashierAdmin(admin.ModelAdmin):
    list_display = ['full_name', 'user', 'employment_date', 'is_active']
    list_filter = ['is_active', 'employment_date']

@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    list_display = ['id', 'cashier', 'created_at', 'total_amount', 'payment_method']
    list_filter = ['created_at', 'payment_method']
    date_hierarchy = 'created_at'

@admin.register(ReceiptItem)
class ReceiptItemAdmin(admin.ModelAdmin):
    list_display = ['receipt', 'product', 'quantity', 'selling_price', 'get_total']
    list_filter = ['receipt__created_at']

@admin.register(Discount)
class DiscountAdmin(admin.ModelAdmin):
    list_display = ['product', 'percentage', 'start_date', 'end_date', 'is_active']
    list_filter = ['is_active', 'start_date']
    search_fields = ['product__name']

@admin.register(Return)
class ReturnAdmin(admin.ModelAdmin):
    list_display = ['receipt', 'product', 'quantity', 'reason', 'created_at']
    list_filter = ['reason', 'created_at']
    search_fields = ['product__name', 'receipt__id']
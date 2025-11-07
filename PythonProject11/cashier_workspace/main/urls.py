from django.urls import path
from . import views

app_name = 'main'

urlpatterns = [
    # Основные страницы
    path('', views.index, name='index'),
    path('products/', views.product_list, name='product_list'),
    path('reports/', views.reports, name='reports'),
    path('dashboard/', views.dashboard, name='dashboard'),

    # Продажи и чеки
    path('search-products/', views.search_products, name='search_products'),
    path('process-sale/', views.process_sale, name='process_sale'),
    path('receipt/<int:receipt_id>/', views.receipt_detail, name='receipt_detail'),

    # Отчеты и экспорт
    path('sales-report/', views.sales_report, name='sales_report'),
    path('export-sales-csv/', views.export_sales_csv, name='export_sales_csv'),

    # Возвраты
    path('returns/', views.returns_list, name='returns'),
    path('process-return/', views.process_return, name='process_return'),
    path('get-receipt-products/<int:receipt_id>/', views.get_receipt_products, name='get_receipt_products'),

    # Управление данными
    path('update-stock/<int:product_id>/', views.update_stock, name='update_stock'),
    path('fill-test-data/', views.fill_test_data, name='fill_test_data'),
    path('generate-demo-sales/', views.generate_demo_sales, name='generate_demo_sales'),
]
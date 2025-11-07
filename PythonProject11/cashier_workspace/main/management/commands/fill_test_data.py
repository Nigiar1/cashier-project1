from django.core.management.base import BaseCommand
from main.models import Category, Product, Cashier
from django.contrib.auth.models import User
from decimal import Decimal


class Command(BaseCommand):
    help = 'Заполняет базу данных тестовыми данными'

    def handle(self, *args, **options):
        # Создаем категории
        categories_data = [
            {'name': 'Молочные продукты', 'description': 'Молоко, сыр, йогурты'},
            {'name': 'Бакалея', 'description': 'Крупы, макароны, специи'},
            {'name': 'Напитки', 'description': 'Соки, воды, газировки'},
            {'name': 'Хлебобулочные изделия', 'description': 'Хлеб, булки, выпечка'},
            {'name': 'Овощи и фрукты', 'description': 'Свежие овощи и фрукты'},
        ]

        categories = []
        for cat_data in categories_data:
            category, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults={'description': cat_data['description']}
            )
            categories.append(category)
            self.stdout.write(f'Создана категория: {category.name}')

        # Создаем товары
        products_data = [
            {'name': 'Молоко 2.5%', 'price': Decimal('85.50'), 'quantity': 50, 'category': categories[0],
             'barcode': '1234567890123'},
            {'name': 'Сыр Российский', 'price': Decimal('450.00'), 'quantity': 25, 'category': categories[0],
             'barcode': '1234567890124'},
            {'name': 'Йогурт фруктовый', 'price': Decimal('65.00'), 'quantity': 30, 'category': categories[0],
             'barcode': '1234567890125'},
            {'name': 'Сметана 20%', 'price': Decimal('75.00'), 'quantity': 40, 'category': categories[0],
             'barcode': '1234567890126'},
            {'name': 'Гречка', 'price': Decimal('120.00'), 'quantity': 40, 'category': categories[1],
             'barcode': '1234567890127'},
            {'name': 'Рис', 'price': Decimal('95.00'), 'quantity': 35, 'category': categories[1],
             'barcode': '1234567890128'},
            {'name': 'Макароны', 'price': Decimal('65.00'), 'quantity': 60, 'category': categories[1],
             'barcode': '1234567890129'},
            {'name': 'Мука пшеничная', 'price': Decimal('55.00'), 'quantity': 25, 'category': categories[1],
             'barcode': '1234567890130'},
            {'name': 'Сок апельсиновый', 'price': Decimal('110.00'), 'quantity': 20, 'category': categories[2],
             'barcode': '1234567890131'},
            {'name': 'Вода минеральная', 'price': Decimal('45.00'), 'quantity': 60, 'category': categories[2],
             'barcode': '1234567890132'},
            {'name': 'Чай черный', 'price': Decimal('180.00'), 'quantity': 30, 'category': categories[2],
             'barcode': '1234567890133'},
            {'name': 'Кофе молотый', 'price': Decimal('350.00'), 'quantity': 15, 'category': categories[2],
             'barcode': '1234567890134'},
            {'name': 'Хлеб Бородинский', 'price': Decimal('55.00'), 'quantity': 15, 'category': categories[3],
             'barcode': '1234567890135'},
            {'name': 'Батон нарезной', 'price': Decimal('40.00'), 'quantity': 18, 'category': categories[3],
             'barcode': '1234567890136'},
            {'name': 'Булочка сдобная', 'price': Decimal('25.00'), 'quantity': 35, 'category': categories[3],
             'barcode': '1234567890137'},
            {'name': 'Яблоки', 'price': Decimal('89.00'), 'quantity': 100, 'category': categories[4],
             'barcode': '1234567890138'},
            {'name': 'Бананы', 'price': Decimal('75.00'), 'quantity': 80, 'category': categories[4],
             'barcode': '1234567890139'},
            {'name': 'Помидоры', 'price': Decimal('120.00'), 'quantity': 45, 'category': categories[4],
             'barcode': '1234567890140'},
            {'name': 'Огурцы', 'price': Decimal('85.00'), 'quantity': 50, 'category': categories[4],
             'barcode': '1234567890141'},
        ]

        for prod_data in products_data:
            product, created = Product.objects.get_or_create(
                barcode=prod_data['barcode'],
                defaults={
                    'name': prod_data['name'],
                    'price': prod_data['price'],
                    'quantity': prod_data['quantity'],
                    'category': prod_data['category']
                }
            )
            if created:
                self.stdout.write(f'Создан товар: {product.name} - {product.price} руб.')
            else:
                self.stdout.write(f'Товар уже существует: {product.name}')

        # Создаем тестового пользователя и кассира
        user, created = User.objects.get_or_create(
            username='cashier1',
            defaults={
                'first_name': 'Иван',
                'last_name': 'Петров',
                'email': 'cashier1@store.com'
            }
        )
        if created:
            user.set_password('12345')
            user.save()
            self.stdout.write(f'Создан пользователь: {user.username}')

        cashier, created = Cashier.objects.get_or_create(
            user=user,
            defaults={'full_name': 'Иван Петров'}
        )
        if created:
            self.stdout.write(f'Создан кассир: {cashier.full_name}')

        # Создаем админа
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'first_name': 'Администратор',
                'last_name': 'Системы',
                'email': 'admin@store.com',
                'is_staff': True,
                'is_superuser': True
            }
        )
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(f'Создан администратор: {admin_user.username}')

        self.stdout.write(
            self.style.SUCCESS('✅ Тестовые данные успешно созданы!')
        )
        self.stdout.write('=' * 50)
        self.stdout.write('Данные для входа:')
        self.stdout.write('Кассир - Логин: cashier1, Пароль: 12345')
        self.stdout.write('Админ - Логин: admin, Пароль: admin123')
        self.stdout.write('=' * 50)
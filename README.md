# ЗАПУСК САЙТА:

- Настрой виртуальное окружение

python -m venv venv

venv\Scripts\activate

pip install django

python manage.py migrate

- Создай администратора

python manage.py createsuperuser

- Запусти сервер

python manage.py runserver

from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .forms import LoginForm, CashierRegistrationForm


def login_view(request):
    """Страница входа в систему"""
    if request.user.is_authenticated:
        return redirect('main:index')

    if request.method == 'POST':
        # Быстрый вход для админа
        if 'admin_login' in request.POST:
            username = 'Nika'
            password = '112233'
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Добро пожаловать, администратор {user.username}!')
                return redirect('main:index')
            else:
                messages.error(request, 'Ошибка быстрого входа администратора')

        # Обычный вход
        else:
            form = LoginForm(request, data=request.POST)
            if form.is_valid():
                username = form.cleaned_data.get('username')
                password = form.cleaned_data.get('password')
                user = authenticate(username=username, password=password)
                if user is not None:
                    login(request, user)
                    messages.success(request, f'Добро пожаловать, {user.username}!')
                    next_url = request.GET.get('next', 'main:index')
                    return redirect(next_url)
                else:
                    messages.error(request, 'Неверное имя пользователя или пароль')
            else:
                messages.error(request, 'Пожалуйста, исправьте ошибки в форме')
    else:
        form = LoginForm()

    return render(request, 'accounts/login.html', {'form': form})


def register_view(request):
    """Регистрация нового кассира"""
    if request.user.is_authenticated:
        return redirect('main:index')

    if request.method == 'POST':
        form = CashierRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Кассир {user.username} успешно зарегистрирован!')
            return redirect('accounts:login')
    else:
        form = CashierRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def logout_view(request):
    """Выход из системы"""
    if request.user.is_authenticated:
        username = request.user.username
        logout(request)
        messages.success(request, f'Вы успешно вышли из системы. До свидания, {username}!')
    return redirect('accounts:login')
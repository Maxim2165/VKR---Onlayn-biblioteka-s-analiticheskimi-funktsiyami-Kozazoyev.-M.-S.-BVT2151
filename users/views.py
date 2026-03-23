from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseNotAllowed
from django.conf import settings
from django.db.models import Count, Q
from django.views.decorators.http import require_POST
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from books.models import Book, Favorite, DownloadLog
from .forms import CustomUserCreationForm, UserUpdateForm

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Регистрация прошла успешно. Пожалуйста, войдите в систему.')
            return redirect('users:login')
        else:
            messages.error(request, 'Пожалуйста исправьте ошибки в форме регистрации.')
    else:
        form = CustomUserCreationForm()
    return render(request, 'users/register.html', {'form': form})


@require_POST
def logout_view(request):
    next_url = request.POST.get('next') or settings.LOGOUT_REDIRECT_URL
    auth_logout(request)
    return redirect(next_url)

# Профиль пользователя
@login_required
def profile(request):

    user = request.user

    favorites_qs = (
        Favorite.objects
            .filter(user=user)
            .select_related('book')
            .annotate(
            unique_downloads=Count(
                'book__download_logs__user',
                filter=Q(book__download_logs__status='success'),
                distinct=True
            )
        )
            .order_by('-created_at')
    )
    favorite_books = favorites_qs

    downloads_qs = (
        DownloadLog.objects
        .filter(user=user, status='success')
        .select_related('book')
        .order_by('-created_at')[:10]
    )

    context = {
        'user': user,
        'favorite_books': favorites_qs,
        'downloads': downloads_qs,
    }
    return render(request, 'users/profile.html', context)


@login_required
def profile_edit(request):
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, instance=request.user)
        password_form = PasswordChangeForm(request.user, request.POST)

        if 'update_profile' in request.POST:
            if user_form.is_valid():
                user_form.save()
                messages.success(request, 'Данные профиля успешно обновлены.')
                return redirect('users:profile')

        elif 'change_password' in request.POST:
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Пароль успешно изменён.')
                return redirect('users:profile')

    else:
        user_form = UserUpdateForm(instance=request.user)
        password_form = PasswordChangeForm(request.user)

    return render(request, 'users/profile_edit.html', {
        'form': user_form,
        'password_form': password_form,
    })



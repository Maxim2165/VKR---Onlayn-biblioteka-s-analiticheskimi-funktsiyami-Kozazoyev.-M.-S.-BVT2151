from django.urls import path
from django.contrib.auth import views as auth_views
from .views import (logout_view, register, profile, profile_edit,)

app_name = 'users'

urlpatterns = [
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='users/login.html',
            redirect_authenticated_user=True
        ),
        name='login'
    ),

    path('logout/', logout_view, name='logout'),
    path('register/', register, name='register'),

    path('profile/', profile, name='profile'),
    path('profile/edit/', profile_edit, name='profile_edit'),
]
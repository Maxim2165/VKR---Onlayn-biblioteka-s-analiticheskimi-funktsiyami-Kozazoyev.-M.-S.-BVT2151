from django.urls import path
from .views.site_analytics import dashboard
from .views.user_analytics import profile_analytics

app_name = 'analytics'

urlpatterns = [
    path('', dashboard, name='dashboard'),
    path('profile/analytics/', profile_analytics, name='profile_analytics'),
]
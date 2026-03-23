from django.urls import path
from .views import home, about, terms

app_name = 'pages'

urlpatterns = [
    path('', home, name='home'),
    path('about/', about, name='about'),
    path('terms/', terms, name='terms'),
]
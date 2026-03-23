from django.urls import path
from .views.catalog_views import (catalog, genre_list, book_detail, genre_detail, author_detail, author_list, search,)
from .views.interaction_views import (favorite_toggle, download_book,)


app_name = 'books'

urlpatterns = [
    # /catalog/
    path('', catalog, name='catalog'),

# Поиск
    path('search/', search, name='search'),

# Списки жанров и авторов
    path('genres/', genre_list, name='genre_list'),
    path('authors/', author_list, name='author_list'),

# Детали жанра и автора
    path('genres/<slug:slug>/', genre_detail, name='genre_detail'),
    path('authors/<slug:slug>/', author_detail, name='author_detail'),

    # детальная страница книги
    path('<slug:slug>/', book_detail, name='detail'),

    # Скачивание и избранное
    path('<int:pk>/download/<str:fmt>/', download_book, name='download'),
    path('<int:pk>/favorite/', favorite_toggle, name='favorite_toggle'),
]

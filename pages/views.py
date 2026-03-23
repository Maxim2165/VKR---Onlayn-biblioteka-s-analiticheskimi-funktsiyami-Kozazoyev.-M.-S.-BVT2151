from django.shortcuts import render
from books.models import Book

def home(request):
    background_books = (
        Book.objects
        .filter(is_active=True, cover__isnull=False)
        .order_by('?').distinct()[:15]
    )

    context = {
        'background_books': background_books,
    }

    return render(request, 'pages/home.html', context)


def about(request):
    return render(request, 'pages/about.html')

def terms(request):
    return render(request, 'pages/terms.html')
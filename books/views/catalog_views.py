from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q, F, Count
from ..models import Book, Author, Genre, Favorite, BookView
from django.utils import timezone
from datetime import timedelta


def catalog(request):
    selected_genres = request.GET.getlist('genres')
    selected_authors = request.GET.getlist('authors')

    books = Book.objects.filter(is_active=True).prefetch_related(
        'authors', 'genres'
    ).annotate(
        unique_downloads=Count(
            'download_logs__user',
            filter=Q(download_logs__status='success'),
            distinct=True
        )
    )
    

    # ФИЛЬТРАЦИЯ КНИГ
    if selected_genres:
        books = books.filter(genres__slug__in=selected_genres)

    if selected_authors:
        books = books.filter(authors__slug__in=selected_authors)

    books = books.distinct()

    # ДОСТУПНЫЕ АВТОРЫ
    if selected_genres:
        available_authors = Author.objects.filter(
            books__genres__slug__in=selected_genres,
            books__is_active=True
        ).distinct()
    else:
        available_authors = Author.objects.all()

    # ДОСТУПНЫЕ ЖАНРЫ
    if selected_authors:
        available_genres = Genre.objects.filter(
            books__authors__slug__in=selected_authors,
            books__is_active=True
        ).distinct()
    else:
        available_genres = Genre.objects.all()

    # СОРТИРОВКА
    sort = request.GET.get('sort', 'title')
    if sort == 'new':
        books = books.order_by('-created_at')
    else:
        books = books.order_by('title')

    paginator = Paginator(books, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    selected_genre_objects = Genre.objects.filter(slug__in=selected_genres)
    selected_author_objects = Author.objects.filter(slug__in=selected_authors)

    context = {
        'page_obj': page_obj,
        'genres': Genre.objects.order_by('name'),
        'authors': Author.objects.order_by('name'),
        'selected_genres': selected_genres,
        'selected_authors': selected_authors,
        'selected_genre_objects': selected_genre_objects,
        'selected_author_objects': selected_author_objects,
        'available_genres': available_genres,
        'available_authors': available_authors,
        'sort': sort,
    }

    return render(request, 'books/catalog.html', context)


def genre_list(request):
    genres = Genre.objects.all().order_by('name')

    return render(
        request,
        'books/genre_list.html',
        {'genres': genres}
    )


def book_detail(request, slug):

    book = get_object_or_404(
        Book.objects.prefetch_related('authors', 'genres'),
        slug=slug,
        is_active=True
    )

    # ЛОГИКА ПРОСМОТРА
    VIEW_TIMEOUT = timedelta(minutes=6)
    now = timezone.now()
    threshold = now - VIEW_TIMEOUT

    if request.user.is_authenticated:
        recent_view = BookView.objects.filter(
            user=request.user,
            book=book,
            created_at__gte=threshold
        ).exists()

        if not recent_view:
            BookView.objects.create(
                user=request.user,
                book=book
            )

    else:
        if not request.session.session_key:
            request.session.create()

        session_key = request.session.session_key

        recent_view = BookView.objects.filter(
            session_key=session_key,
            book=book,
            created_at__gte=threshold
        ).exists()

        if not recent_view:
            BookView.objects.create(
                session_key=session_key,
                book=book
            )

    # ФЛАГ ИЗБРАННОГО
    is_favorited = False
    if request.user.is_authenticated:
        is_favorited = Favorite.objects.filter(
            user=request.user,
            book=book
        ).exists()

    #ПОДСЧЁТ СТАТИСТИКИ
    view_count = book.view_logs.count()
    download_count = book.download_logs.filter(status='success').values('user').distinct().count()

    return render(request, 'books/detail.html', {
        'book': book,
        'is_favorited': is_favorited,
        'view_count': view_count,
        'download_count': download_count,
    })


def genre_detail(request, slug):

    genre = get_object_or_404(Genre, slug=slug)

    books = Book.objects.filter(
        genres=genre,
        is_active=True
    ).prefetch_related('authors', 'genres').distinct().annotate(
    unique_downloads=Count(
        'download_logs__user',
        filter=Q(download_logs__status='success'),
        distinct=True
    )
)

    context = {
        "genre": genre,
        "books": books,
    }

    return render(request, "books/genre_detail.html", context)


def author_detail(request, slug):

    author = get_object_or_404(Author, slug=slug)
    books = author.books.filter(is_active=True).prefetch_related('authors', 'genres').annotate(
    unique_downloads=Count(
        'download_logs__user',
        filter=Q(download_logs__status='success'),
        distinct=True
    )
)

    context = {
        'author': author,
        'books': books,
    }

    return render(request, 'books/author_detail.html', context)

def author_list(request):

    authors = Author.objects.all().prefetch_related('books')

    return render(
        request,
        'books/author_list.html',
        {'authors': authors}
    )

def search(request):

    query = request.GET.get('q', '').strip()

    books = []
    authors = []
    genres = []

    if query:

        books = (
            Book.objects
            .filter(is_active=True)
            .filter(title__icontains=query)
            .prefetch_related('authors', 'genres')
            .distinct()
            .annotate(
                unique_downloads=Count(
                    'download_logs__user',
                    filter=Q(download_logs__status='success'),
                    distinct=True
                )
            )
        )

        authors = (
            Author.objects
            .filter(name__icontains=query)
            .distinct()
        )

        genres = (
            Genre.objects
            .filter(name__icontains=query)
            .distinct()
        )

    context = {
        'query': query,
        'books': books,
        'authors': authors,
        'genres': genres,
    }

    return render(request, 'books/search_results.html', context)
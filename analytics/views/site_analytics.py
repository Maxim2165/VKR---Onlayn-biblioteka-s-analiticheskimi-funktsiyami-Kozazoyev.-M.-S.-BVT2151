from django.shortcuts import render
from django.db.models import Count, Q, F, Max, FloatField, ExpressionWrapper, Prefetch
from django.utils import timezone
from datetime import timedelta
import math
from books.models import Book, Author, Genre, DownloadLog, BookView
from django.db.models.functions import Ln, Sqrt

def dashboard(request):
    now = timezone.now()
    week_ago = now - timedelta(days=7)

    # БЛОК 1. KPI

    total_books = Book.objects.filter(is_active=True).count()
    total_authors = Author.objects.count()

    total_views = BookView.objects.count()
    total_downloads = DownloadLog.objects.filter(status='success').values('user', 'book').distinct().count()

    # БЛОК 2. КНИГА НЕДЕЛИ

    weekly_books = (
        Book.objects
            .filter(is_active=True)
            .annotate(
            weekly_downloads=Count(
                'download_logs__user',
                filter=Q(download_logs__created_at__gte=week_ago),
                distinct=True
            ),
            weekly_views=Count(
                'view_logs',
                filter=Q(view_logs__created_at__gte=week_ago),
                distinct=True
            ),
            weekly_favorites=Count(
                'favorited_by',
                filter=Q(favorited_by__created_at__gte=week_ago),
                distinct=True
            ),
        )
            .annotate(
            total_downloads=Count('download_logs__user', distinct=True)
        )
            .annotate(
            score=F('weekly_views') * 1 +
                  F('weekly_favorites') * 3 +
                  F('weekly_downloads') * 6
        )
            .order_by('-score', '-weekly_downloads')
    )

    best_book = weekly_books.first()

    # БЛОК 3: КНИГА, ВЫБРАННАЯ ЧИТАТЕЛЯМИ

    readers_choice_qs = (
        Book.objects
            .filter(is_active=True)
            .annotate(
            total_favorites=Count('favorited_by', distinct=True),
            total_views=Count('view_logs', distinct=True),
            total_downloads=Count('download_logs__user', distinct=True),
        )
        .filter(total_favorites__gte=2)
            .order_by('-total_favorites', '-created_at')
    )

    first = readers_choice_qs.first()
    readers_choice = first if first and first.total_favorites > 0 else None

    # БЛОК 4. ОБЩИЙ ТОП-5 КНИГ (С НОРМАЛИЗАЦИЕЙ)

    books_all = (
        Book.objects
            .filter(is_active=True)
            .annotate(
            total_downloads=Count('download_logs__user', distinct=True),
            total_views=Count('view_logs', distinct=True),
            total_favorites=Count('favorited_by', distinct=True),
        )
    )

    max_views = books_all.aggregate(Max('total_views'))['total_views__max'] or 1
    max_downloads = books_all.aggregate(Max('total_downloads'))['total_downloads__max'] or 1
    max_favorites = books_all.aggregate(Max('total_favorites'))['total_favorites__max'] or 1

    books_filtered = books_all.filter(total_downloads__gte=3)

    top_books = (
        books_filtered
            .annotate(
            views_norm=ExpressionWrapper(
                Ln(F('total_views') + 1) / Ln(max_views + 1),
                output_field=FloatField()
            ),
            downloads_norm=ExpressionWrapper(
                Ln(F('total_downloads') + 1) / Ln(max_downloads + 1),
                output_field=FloatField()
            ),
            favorites_norm=ExpressionWrapper(
                Ln(F('total_favorites') + 1) / Ln(max_favorites + 1),
                output_field=FloatField()
            ),
        )
            .annotate(
            score=ExpressionWrapper(
                F('views_norm') * 1 +
                F('favorites_norm') * 3 +
                F('downloads_norm') * 6,
                output_field=FloatField()
            )
        )
            .order_by('-score')[:5]
    )

    best_book_overall = top_books[0] if top_books else None

    # БЛОК 5. ТОП-5 ЖАНРОВ

    genres_queryset = Genre.objects.annotate(
        books_count=Count('books', distinct=True),
        total_views=Count('books__view_logs', distinct=True),
        total_favorites=Count('books__favorited_by', distinct=True),
    ).prefetch_related(
        Prefetch(
            'books__download_logs',
            queryset=DownloadLog.objects.filter(status='success'),
            to_attr='download_logs_prefetched'
        )
    )

    top_genres = []
    for genre in genres_queryset:
        unique_pairs = set()
        for book in genre.books.all():
            for log in book.download_logs_prefetched:
                unique_pairs.add((log.user_id, book.id))
        real_downloads = len(unique_pairs)

        genre.total_downloads = real_downloads
        top_genres.append(genre)

    max_g_views = genres_queryset.aggregate(Max('total_views'))['total_views__max'] or 1
    max_g_favorites = genres_queryset.aggregate(Max('total_favorites'))['total_favorites__max'] or 1
    max_g_downloads = max((g.total_downloads for g in top_genres), default=1)

    for genre in top_genres:
        views_norm = math.log(genre.total_views + 1) / math.log(max_g_views + 1)
        downloads_norm = math.log(genre.total_downloads + 1) / math.log(max_g_downloads + 1)
        favorites_norm = math.log(genre.total_favorites + 1) / math.log(max_g_favorites + 1)

        raw_score = (views_norm * 1 +
                     favorites_norm * 3 +
                     downloads_norm * 6)

        genre.genre_score = raw_score / math.sqrt(genre.books_count or 1)

    top_genres = sorted(top_genres, key=lambda g: g.genre_score, reverse=True)[:5]

    context = {
        'total_books': total_books,
        'total_authors': total_authors,
        'total_views': total_views,
        'total_downloads': total_downloads,
        'book_of_week': best_book,
        'top_books': top_books,
        'best_book_overall': best_book_overall,
        'top_genres': top_genres,
        'readers_choice': readers_choice,
    }

    return render(request, 'analytics/dashboard.html', context)
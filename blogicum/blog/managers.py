from django.db import models
from django.db.models import Count
from django.utils import timezone


class PostQuerySet(models.QuerySet):
    def get_published(self):
        now = timezone.now()
        return self.filter(
            is_published=True,
            pub_date__lte=now,
            category__is_published=True,
        ).select_related('author', 'location', 'category')

    def count_comments(self):
        return self.annotate(comment_count=Count('comments'))

    def sort_data(self):
        return self.order_by('-pub_date')


class PostManager(models.Manager.from_queryset(PostQuerySet)):
    pass

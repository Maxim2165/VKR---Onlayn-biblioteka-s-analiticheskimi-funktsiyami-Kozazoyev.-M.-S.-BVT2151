
import os
from django.db.models.signals import pre_save, post_delete
from django.dispatch import receiver
from django.conf import settings
from .models import Book

def delete_file_if_exists(path):

    if not path:
        return
    full_path = os.path.join(settings.MEDIA_ROOT, path)
    if os.path.exists(full_path) and os.path.isfile(full_path):
        try:
            os.remove(full_path)
        except Exception:
            pass

@receiver(pre_save, sender=Book)
def delete_old_file_on_change(sender, instance, **kwargs):
    if not instance.pk:
        return
    try:
        old = Book.objects.get(pk=instance.pk)
    except Book.DoesNotExist:
        return

    file_fields = ['file_pdf', 'file_epub', 'file_fb2', 'cover']
    for field in file_fields:
        old_file = getattr(old, field)
        new_file = getattr(instance, field)
        if old_file and old_file != new_file:
            delete_file_if_exists(old_file.name)

@receiver(post_delete, sender=Book)
def delete_files_on_delete(sender, instance, **kwargs):
    file_fields = ['file_pdf', 'file_epub', 'file_fb2', 'cover']
    for field in file_fields:
        f = getattr(instance, field)
        if f:
            delete_file_if_exists(f.name)

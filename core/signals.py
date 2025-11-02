from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from .models import BorrowRequest, Book
from django.utils import timezone

@receiver(post_save, sender=BorrowRequest)
def handle_borrow_status_change(sender, instance, created, **kwargs):
    # run only when status becomes APPROVED or RETURNED
    if not created:
        try:
            old = BorrowRequest.objects.get(pk=instance.pk)
        except BorrowRequest.DoesNotExist:
            old = None
        # This simplistic approach often requires tracking previous state.

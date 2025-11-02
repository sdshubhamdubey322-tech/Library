from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

PENDING = 'PENDING'
APPROVED = 'APPROVED'
REJECTED = 'REJECTED'
RETURNED = 'RETURNED'
STATUS_CHOICES = [
    (PENDING, 'Pending'),
    (APPROVED, 'Approved'),
    (REJECTED, 'Rejected'),
    (RETURNED, 'Returned'),
]

STUDENT = 'STUDENT'
LIBRARIAN = 'LIBRARIAN'
ROLE_CHOICES = [
    (STUDENT, 'Student'),
    (LIBRARIAN, 'Librarian'),
]

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='user_profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=STUDENT)

    def is_librarian(self):
        return self.role == LIBRARIAN
    
    def __str__(self):
        return self.user.username

class Author(models.Model):
    name    = models.CharField(max_length=255)
    bio     = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name

class Genre(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

class Book(models.Model):
    title               = models.CharField(max_length=255)
    author              = models.ForeignKey(Author, on_delete=models.CASCADE, related_name='books')
    genres              = models.ManyToManyField(Genre, related_name='books', blank=True)
    ISBN                = models.CharField(max_length=20, unique=True)
    available_copies    = models.PositiveIntegerField(default=1)
    total_copies        = models.PositiveIntegerField(default=1)

    def __str__(self):
        return self.title

class BorrowRequest(models.Model):

    PENDING = 'PENDING'
    APPROVED = 'APPROVED'
    REJECTED = 'REJECTED'
    RETURNED = 'RETURNED'
    STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (APPROVED, 'Approved'),
        (REJECTED, 'Rejected'),
        (RETURNED, 'Returned'),
    ]
    

    book            = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='borrow_requests')
    user            = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='borrow_requests')
    status          = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PENDING)
    requested_at    = models.DateTimeField(default=timezone.now)
    approved_at     = models.DateTimeField(null=True, blank=True)
    returned_at     = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-requested_at']

class BookReview(models.Model):
    user        = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='reviews')
    book        = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reviews')
    rating      = models.PositiveSmallIntegerField()  # 1-5
    comment     = models.TextField(blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'book')  # one review per user per book

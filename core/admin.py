from django.contrib import admin
from .models import Author, Genre, Book, BorrowRequest, BookReview, UserProfile

admin.site.register(UserProfile)
admin.site.register(Author)
admin.site.register(Genre)
admin.site.register(Book)
admin.site.register(BorrowRequest)
admin.site.register(BookReview)

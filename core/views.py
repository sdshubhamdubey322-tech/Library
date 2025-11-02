from django.shortcuts import render
from django.db import models
from rest_framework import viewsets, generics, status, filters
from django.utils import timezone
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404
from django.db import transaction
from .models import Author, Genre, Book, BorrowRequest, BookReview
from .serializers import (
    UserRegisterSerializer, AuthorSerializer, GenreSerializer,
    BookListSerializer, BookDetailSerializer, BookCreateUpdateSerializer,
    BorrowRequestSerializer, BorrowRequestDetailSerializer, BookReviewSerializer
)
from .permissions import IsLibrarian, IsOwnerOrReadOnly
from .throttles import BorrowPerDayThrottle

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .serializers import LoginSerializer



class LoginView(APIView):
    authentication_classes = []  # Allow anonymous
    permission_classes = []      # No auth required

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.validated_data, status=status.HTTP_200_OK)

# Auth registration
class RegisterView(generics.CreateAPIView):
    permission_classes = [AllowAny]
    serializer_class = UserRegisterSerializer

# Authors
class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer

    def get_permissions(self):
        if self.request.method in ['POST','PUT','PATCH','DELETE']:
            return [IsAuthenticated(), IsLibrarian()]
        return [IsAuthenticated()]

# Genres
class GenreViewSet(viewsets.ModelViewSet):
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer

    def get_permissions(self):
        if self.request.method in ['POST','PUT','PATCH','DELETE']:
            return [IsAuthenticated(), IsLibrarian()]
        return [IsAuthenticated()]

# Books
class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.all().prefetch_related('genres','author')
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['author','genres','ISBN']
    search_fields = ['title','ISBN','author__name','genres__name']
    ordering_fields = ['title','available_copies','total_copies']
    pagination_class = None  # global pagination handles it; set None if desired per-view

    def get_serializer_class(self):
        if self.action in ['list']:
            return BookListSerializer
        if self.action in ['retrieve']:
            return BookDetailSerializer
        return BookCreateUpdateSerializer

    def get_permissions(self):
        if self.action in ['create','update','partial_update','destroy']:
            return [IsAuthenticated(), IsLibrarian()]
        return [IsAuthenticated()]

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated], url_path='reviews')
    def add_review(self, request, pk=None):
        book = self.get_object()
        serializer = BookReviewSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save(book=book)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# Borrow Requests
class BorrowRequestViewSet(viewsets.GenericViewSet,
                           generics.ListCreateAPIView):
    queryset = BorrowRequest.objects.all().select_related('book','user')
    serializer_class = BorrowRequestSerializer
    permission_classes = [IsAuthenticated]

    # throttle_classes = [BorrowPerDayThrottle]

    def get_queryset(self):
        # students see only their requests; librarians can see all
        user = self.request.user
        if user.user_profile.is_librarian():
            return BorrowRequest.objects.all()
        return BorrowRequest.objects.filter(user=user.user_profile)

    def perform_create(self, serializer):
        user = self.request.user
        # only students can create borrow requests
        if user.user_profile.is_librarian():
            raise PermissionError("Librarians cannot request to borrow.")
        # Prevent requesting if no available copies
        book = serializer.validated_data['book']
        if book.available_copies <= 0:
            raise serializers.ValidationError("No available copies.")
        serializer.save(user=user.user_profile)

    @action(detail=True, methods=['patch'], permission_classes=[IsAuthenticated, IsLibrarian])
    def approve(self, request, pk=None):
        br = get_object_or_404(BorrowRequest, pk=pk)
        if br.status != BorrowRequest.PENDING:
            return Response({'detail': 'Request not pending'}, status=400)
        with transaction.atomic():
            book = br.book
            if book.available_copies <= 0:
                return Response({'detail':'No available copies'}, status=400)
            book.available_copies -= 1
            book.save()
            br.status = BorrowRequest.APPROVED
            br.approved_at = timezone.now()
            br.save()
        # optional: send notification email here
        return Response({'detail':'Approved'})

    @action(detail=True, methods=['patch'], permission_classes=[IsAuthenticated, IsLibrarian])
    def reject(self, request, pk=None):
        br = get_object_or_404(BorrowRequest, pk=pk)
        if br.status != BorrowRequest.PENDING:
            return Response({'detail': 'Request not pending'}, status=400)
        br.status = BorrowRequest.REJECTED
        br.save()
        # optional: send notification
        return Response({'detail':'Rejected'})

    @action(detail=True, methods=['patch'], permission_classes=[IsAuthenticated])
    def return_book(self, request, pk=None):
        br = get_object_or_404(BorrowRequest, pk=pk)
        # Only librarian or the same user can mark as returned
        if not (request.user.user_profile.is_librarian() or br.user == request.user):
            return Response({'detail': 'Not permitted'}, status=403)
        if br.status != BorrowRequest.APPROVED:
            return Response({'detail': 'Cannot return unless approved'}, status=400)
        with transaction.atomic():
            br.status = BorrowRequest.RETURNED
            br.returned_at = timezone.now()
            br.save()
            book = br.book
            book.available_copies = models.F('available_copies') + 1
            book.save()
        return Response({'detail':'Returned'})

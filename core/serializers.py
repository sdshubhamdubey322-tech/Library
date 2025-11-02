from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Author, Genre, Book, BorrowRequest, BookReview, UserProfile
from django.contrib.auth.models import User

# User = get_user_model()

from django.contrib.auth import authenticate
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        username = data['username']
        password = data['password']

        # Authenticate user
        print(username, password)
        user = authenticate(username=username, password=password)

        if not user:
            raise serializers.ValidationError("Invalid username or password")

        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)

        return {
            "id": user.id,
            "username": user.username,
            "role": user.user_profile.role,              # ← Here is your role
            "access": str(refresh.access_token),
            "refresh": str(refresh),
        }


class UserRegisterSerializer(serializers.ModelSerializer):
    username = serializers.CharField(write_only=True)
    email = serializers.EmailField(write_only=True)
    password = serializers.CharField(write_only=True, min_length=6)
    first_name = serializers.CharField(write_only=True, required=False)
    last_name = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = UserProfile
        fields = ('id', 'username', 'email', 'password', 'first_name', 'last_name', 'role')

    def create(self, validated_data):
        role = validated_data.pop('role')
        password = validated_data.pop('password')

        # Create User
        user = User(
            username=validated_data.pop('username'),
            email=validated_data.pop('email'),
            first_name=validated_data.pop('first_name', ''),
            last_name=validated_data.pop('last_name', '')
        )
        user.set_password(password)
        user.save()

        # Create Profile
        profile = UserProfile.objects.create(user=user, role=role)
        return profile


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ['id','name','bio']

class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ['id','name']

class BookListSerializer(serializers.ModelSerializer):
    author = serializers.StringRelatedField()
    genres = serializers.StringRelatedField(many=True)

    class Meta:
        model = Book
        fields = ['id','title','author','genres','ISBN','available_copies','total_copies']

class BookDetailSerializer(serializers.ModelSerializer):
    author = AuthorSerializer()
    genres = GenreSerializer(many=True)
    class Meta:
        model = Book
        fields = ['id','title','author','genres','ISBN','available_copies','total_copies']

class BookCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Book
        fields = ['id','title','author','genres','ISBN','available_copies','total_copies']

class BorrowRequestSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    book = serializers.PrimaryKeyRelatedField(queryset=Book.objects.all())

    class Meta:
        model = BorrowRequest
        fields = ['id','book','user','status','requested_at','approved_at','returned_at']
        read_only_fields = ['status','requested_at','approved_at','returned_at']

class BorrowRequestDetailSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField()
    book = BookListSerializer()
    class Meta:
        model = BorrowRequest
        fields = '__all__'

class BookReviewSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = BookReview
        fields = ['id','user','book','rating','comment','created_at']
        read_only_fields = ['user','created_at']

    def validate_rating(self, value):
        if not (1 <= value <= 5):
            raise serializers.ValidationError("Rating must be 1-5.")
        return value

    def create(self, validated_data):
        request = self.context.get('request')
        validated_data['user'] = request.user
        return super().create(validated_data)

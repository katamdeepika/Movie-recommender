from django.db import models
from django.contrib.auth.models import AbstractBaseUser

# Assuming you already have a User model
class User(models.Model):
    username = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    password = models.CharField(max_length=255)

    def __str__(self):
        return self.username


# Favourites model
class Favourite(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='favourites')
    tmdb_id = models.IntegerField()  # TMDB movie ID
    title = models.CharField(max_length=200)
    poster_path = models.URLField(blank=True, null=True)
    overview = models.TextField(blank=True, null=True)
    rating = models.FloatField(blank=True, null=True)
    release_date = models.CharField(max_length=50, blank=True, null=True)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'tmdb_id')  # Prevent duplicates

    def __str__(self):
        return f"{self.user.username} - {self.title}"

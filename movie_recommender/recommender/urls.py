from django.urls import path
from . import views


urlpatterns = [
    path('', views.landing, name='landing'),         # Landing page
    path('home/', views.home, name='home'),          # Recommendation page
    path('recommend/', views.recommend_movies, name='recommend_movies'),  # optional
    path('signup/', views.signup, name='signup'),
    path('signin/', views.signin, name='signin'),
    # path('add-favourite/<int:tmdb_id>/', views.add_favourite, name='add_favourite'),
    # path('add-favourite-ajax/<int:tmdb_id>/', views.add_favourite_ajax, name='add_favourite_ajax'),
    path('add_favourite_ajax/<int:tmdb_id>/', views.add_favourite_ajax, name='add_favourite_ajax'),
    path('favourites/', views.favourites, name='favourites'), 

]

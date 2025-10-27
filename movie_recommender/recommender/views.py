
import os
from django.shortcuts import render, redirect
from .models import User
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from .models import Favourite
from django.conf import settings
import requests
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# CSV file paths
MOVIES_CSV = os.path.join(BASE_DIR, 'data', 'movies_metadata.csv')
RATINGS_CSV = os.path.join(BASE_DIR, 'data', 'ratings_small.csv')

# Load CSVs
movies_df = pd.read_csv(MOVIES_CSV, low_memory=False)
ratings_df = pd.read_csv(RATINGS_CSV)

# Prepare recommendation data
ratings_df['movieId'] = pd.to_numeric(ratings_df['movieId'], errors='coerce')
movies_df['id'] = pd.to_numeric(movies_df['id'], errors='coerce')

# Keep only movies that exist in ratings
movies_df = movies_df[movies_df['id'].isin(ratings_df['movieId'].unique())]
ratings_df = ratings_df[ratings_df['movieId'].isin(movies_df['id'].unique())]

# Build pivot table and cosine similarity
movie_user_matrix = ratings_df.pivot_table(index='userId', columns='movieId', values='rating').fillna(0)
cosine_sim = cosine_similarity(movie_user_matrix.T)

# Mapping movieId to DataFrame index
movie_id_to_index = pd.Series(movies_df.index, index=movies_df['id'])

# Clean and map movie titles
movies_df['clean_title'] = movies_df['title'].str.strip().str.lower()
movie_title_to_id = pd.Series(movies_df['id'].values, index=movies_df['clean_title'])


def landing(request):
    return render(request, 'landing.html')


def home(request):
    recommendations = []
    return render(request, 'home.html', {'recommendations': recommendations})

def recommend_movies(request):
    query = (request.GET.get('movie') or "").strip().lower()
    recommendations = []

    if query:
        movie_id = movie_title_to_id.get(query)
        if not movie_id:
            matches = movies_df[movies_df['clean_title'].str.contains(query)]
            if not matches.empty:
                movie_id = matches.iloc[0]['id']

        if movie_id:
            try:
                col_idx = list(movie_user_matrix.columns).index(movie_id)
            except ValueError:
                recommendations = []
            else:
                sim_scores = list(enumerate(cosine_sim[col_idx]))
                sim_scores = sorted(sim_scores, key=lambda x: x[1], reverse=True)
                top_movies = sim_scores[1:6]  # top 5 similar movies

                for i in top_movies:
                    movie_csv = movies_df.loc[movie_id_to_index[movie_user_matrix.columns[i[0]]]]
                    tmdb_id = movie_csv['id']  # Map CSV ID to TMDb ID if needed
                    # Fetch TMDb details
                    tmdb_url = f"https://api.themoviedb.org/3/movie/{tmdb_id}?api_key={settings.TMDB_API_KEY}&language=en-US"
                    resp = requests.get(tmdb_url).json()

                    recommendations.append({
                        "title": resp.get("title", movie_csv['title']),
                        "tmdb_id": resp.get("id", tmdb_id),
                        "poster_path": f"https://image.tmdb.org/t/p/w500{resp.get('poster_path')}" if resp.get('poster_path') else "",
                        "overview": resp.get("overview", ""),
                        "rating": resp.get("vote_average", 0),
                        "release_date": resp.get("release_date", "")
                    })
        else:
            recommendations = []

    return render(request, 'home.html', {'recommendations': recommendations})


def signup(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, "Passwords do not match")
            return redirect('signup')

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered")
            return redirect('signup')

        # Hash the password
        hashed_password = make_password(password)

        # Create user
        user = User(username=username, email=email, phone=phone, password=hashed_password)
        user.save()
        messages.success(request, "Account created successfully! You can sign in now.")
        return redirect('signin')

    return render(request, 'signup.html')


def signin(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        try:
            user = User.objects.get(email=email)
            if check_password(password, user.password):
                # ✅ Set session
                request.session['user_id'] = user.id
                messages.success(request, f"Welcome back, {user.username}!")
                return redirect('home')
            else:
                messages.error(request, "Invalid email or password")
                return redirect('signin')
        except User.DoesNotExist:
            messages.error(request, "Invalid email or password")
            return redirect('signin')
    return render(request, 'signin.html')




def add_favourite_ajax(request, tmdb_id):
    if not request.session.get('user_id'):
        return JsonResponse({'message': 'Please log in first'}, status=403)

    user = User.objects.get(id=request.session['user_id'])

    # Fetch movie details from TMDb
    url = f"https://api.themoviedb.org/3/movie/{tmdb_id}?api_key={settings.TMDB_API_KEY}&language=en-US"
    response = requests.get(url).json()

    fav, created = Favourite.objects.get_or_create(
        user=user,
        tmdb_id=tmdb_id,
        defaults={
            'title': response.get('title'),
            'poster_path': f"https://image.tmdb.org/t/p/w500{response.get('poster_path')}" if response.get('poster_path') else None,
            'overview': response.get('overview'),
            'rating': response.get('vote_average'),
            'release_date': response.get('release_date')
        }
    )

    if created:
        msg = f"{response.get('title')} added to favourites!"
    else:
        msg = f"{response.get('title')} is already in favourites."

    return JsonResponse({'message': msg})

def favourites(request):
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, "Please log in first!")
        return redirect('signin')

    user = User.objects.get(id=user_id)
    fav_movies = Favourite.objects.filter(user=user).order_by('-id')  # latest first

    return render(request, 'favourites.html', {'favourites': fav_movies})


import pandas as pd
import ast
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ----------------- Load datasets -----------------
movies = pd.read_csv('../movies_metadata.csv', low_memory=False)
credits = pd.read_csv('../credits.csv')
keywords = pd.read_csv('../keywords.csv')

print("Movies dataset shape:", movies.shape)
print("Credits dataset shape:", credits.shape)
print("Keywords dataset shape:", keywords.shape)

# ----------------- Functions to clean JSON-like columns -----------------
def parse_features(obj):
    try:
        return [i['name'] for i in ast.literal_eval(obj)]
    except:
        return []

def parse_cast(obj):
    try:
        return [i['name'] for i in ast.literal_eval(obj)[:3]]  # top 3 cast
    except:
        return []

def parse_crew(obj):
    try:
        for i in ast.literal_eval(obj):
            if i['job'] == 'Director':
                return [i['name']]
        return []
    except:
        return []

# ----------------- Ensure numeric IDs for merging -----------------
movies['id'] = pd.to_numeric(movies['id'], errors='coerce')
credits['id'] = pd.to_numeric(credits['id'], errors='coerce')
keywords['id'] = pd.to_numeric(keywords['id'], errors='coerce')

# ----------------- Merge datasets -----------------
movies = movies.merge(keywords, on='id', how='left')
movies = movies.merge(credits, on='id', how='left')

# ----------------- Apply parsing functions -----------------
movies['genres'] = movies['genres'].apply(parse_features)
movies['keywords'] = movies['keywords'].apply(parse_features)
movies['cast'] = movies['cast'].apply(parse_cast)
movies['crew'] = movies['crew'].apply(parse_crew)
movies['overview'] = movies['overview'].fillna('')

# ----------------- Create tags column -----------------
movies['tags'] = movies['overview'] + " " + \
                 movies['genres'].apply(lambda x: " ".join(x)) + " " + \
                 movies['keywords'].apply(lambda x: " ".join(x)) + " " + \
                 movies['cast'].apply(lambda x: " ".join(x)) + " " + \
                 movies['crew'].apply(lambda x: " ".join(x))

new_df = movies[['id', 'title', 'tags']]

print("\n✅ Data preprocessed. Sample tags:")
print(new_df[['title', 'tags']].head(3))

# ----------------- Vectorization & similarity -----------------
cv = CountVectorizer(max_features=5000, stop_words='english')
vectors = cv.fit_transform(new_df['tags'])  # keep sparse to save memory

similarity = cosine_similarity(vectors, dense_output=False)  # sparse cosine similarity

# ----------------- Recommendation function -----------------
def recommend(movie):
    movie = movie.lower()
    titles = new_df['title'].str.lower()
    if movie not in titles.values:
        print("❌ Movie not found in dataset!")
        return
    index = titles[titles == movie].index[0]
    distances = similarity[index].toarray().flatten()  # convert sparse row to array
    movie_list = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:6]
    print(f"\n🎬 Top 5 movies similar to '{movie.title()}':")
    for i in movie_list:
        print("👉", new_df.iloc[i[0]].title)

# ----------------- Test recommendations -----------------
recommend('Avatar')
recommend('Toy Story')

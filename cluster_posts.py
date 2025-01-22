import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
import os
import json
from datetime import datetime
from dotenv import load_dotenv
from supabase import create_client

# Load environment variables
load_dotenv()

# Download required NLTK data
nltk.download('punkt')
nltk.download('stopwords')
nltk.download('averaged_perceptron_tagger')

class RedditPostClusterer:
    def __init__(self, n_clusters=5):
        """Initialize the clusterer with the number of desired clusters."""
        self.n_clusters = n_clusters
        self.vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            ngram_range=(1, 2)
        )
        self.kmeans = KMeans(
            n_clusters=n_clusters,
            random_state=42
        )
        self.pca = PCA(n_components=2)
        
        # Initialize Supabase client
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        if not supabase_url or not supabase_key:
            raise ValueError("Supabase credentials not found in .env file")
        self.supabase = create_client(supabase_url, supabase_key)
        
    def preprocess_text(self, text):
        """Clean and preprocess text data."""
        if not isinstance(text, str):
            return ""
            
        # Tokenize
        tokens = word_tokenize(text.lower())
        
        # Remove stopwords and non-alphabetic tokens
        stop_words = set(stopwords.words('english'))
        tokens = [t for t in tokens if t.isalpha() and t not in stop_words]
        
        return " ".join(tokens)
        
    def combine_text_fields(self, post):
        """Combine relevant text fields for clustering."""
        text_parts = []
        if post.get('title'):
            text_parts.append(post['title'])
        if post.get('selftext'):
            text_parts.append(post['selftext'])
        
        return " ".join(text_parts)
        
    def get_cluster_keywords(self, tfidf_matrix, feature_names, cluster_id, top_n=10):
        """Get the top keywords that characterize a cluster."""
        # Get the centroid of the cluster
        centroid = self.kmeans.cluster_centers_[cluster_id]
        
        # Get the indices of the top features for this cluster
        top_indices = centroid.argsort()[-top_n:][::-1]
        
        # Get the feature names and their weights
        keywords = [(feature_names[i], centroid[i]) for i in top_indices]
        
        return keywords
        
    def cluster_posts(self, subreddit=None):
        """
        Cluster Reddit posts from Supabase and save results locally.
        
        Args:
            subreddit: Optional subreddit name to filter posts
            
        Returns:
            DataFrame with cluster assignments and visualization data
        """
        # Fetch posts from Supabase
        if subreddit:
            response = self.supabase.from_('reddit_posts').select('*').eq('subreddit', subreddit).execute()
        else:
            response = self.supabase.from_('reddit_posts').select('*').execute()
        
        posts = response.data
        
        if not posts:
            raise ValueError("No posts found in Supabase")
            
        # Convert to DataFrame
        df = pd.DataFrame(posts)
        
        # Combine and preprocess text
        df['processed_text'] = df.apply(lambda x: self.preprocess_text(self.combine_text_fields(x)), axis=1)
        
        # Create TF-IDF matrix
        tfidf_matrix = self.vectorizer.fit_transform(df['processed_text'])
        
        # Perform clustering
        cluster_labels = self.kmeans.fit_predict(tfidf_matrix)
        df['cluster'] = cluster_labels
        
        # Get cluster keywords
        feature_names = self.vectorizer.get_feature_names_out()
        cluster_keywords = {}
        for i in range(self.n_clusters):
            keywords = self.get_cluster_keywords(tfidf_matrix, feature_names, i)
            cluster_keywords[f"Cluster {i}"] = keywords
            
        # Reduce dimensionality for visualization
        coords = self.pca.fit_transform(tfidf_matrix.toarray())
        df['x_coord'] = coords[:, 0]
        df['y_coord'] = coords[:, 1]
        
        # Save results locally
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_dir = 'results'
        os.makedirs(results_dir, exist_ok=True)
        
        # Save clustered data
        subreddit_str = subreddit if subreddit else 'all'
        output_path = os.path.join(results_dir, f'clustered_posts_{subreddit_str}_{timestamp}.csv')
        df.to_csv(output_path, index=False)
        
        # Save cluster keywords
        keywords_path = os.path.join(results_dir, f'cluster_keywords_{subreddit_str}_{timestamp}.json')
        with open(keywords_path, 'w') as f:
            json.dump({
                'metadata': {
                    'timestamp': timestamp,
                    'subreddit': subreddit,
                    'n_clusters': self.n_clusters,
                    'total_posts': len(df)
                },
                'clusters': cluster_keywords
            }, f, indent=2)
            
        print(f"\nClustering Results:")
        print(f"Number of posts in each cluster:")
        print(df['cluster'].value_counts())
        
        print(f"\nTop keywords for each cluster:")
        for cluster, keywords in cluster_keywords.items():
            print(f"\n{cluster}:")
            for keyword, weight in keywords:
                print(f"  - {keyword}: {weight:.4f}")
                
        print(f"\nResults saved to:")
        print(f"- Clustered posts: {output_path}")
        print(f"- Cluster keywords: {keywords_path}")
        
        return df, cluster_keywords

def main():
    # Example usage
    n_clusters = int(input("Enter the number of clusters (default: 5): ") or "5")
    subreddit = input("Enter subreddit name to cluster (or press Enter for all): ").strip() or None
    
    clusterer = RedditPostClusterer(n_clusters=n_clusters)
    df, keywords = clusterer.cluster_posts(subreddit=subreddit)
    
if __name__ == "__main__":
    main()

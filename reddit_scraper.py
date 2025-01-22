import os
import praw
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
import csv
from supabase import create_client

# Load environment variables
load_dotenv()

class RedditScraper:
    def __init__(self):
        """Initialize the Reddit scraper with API credentials."""
        self.reddit = praw.Reddit(
            client_id=os.getenv('REDDIT_CLIENT_ID'),
            client_secret=os.getenv('REDDIT_CLIENT_SECRET'),
            user_agent="script:reddit_scraper:v1.0"
        )
        
        # Initialize Supabase client
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        if supabase_url and supabase_key:
            self.supabase = create_client(supabase_url, supabase_key)
        else:
            print("Warning: Supabase credentials not found. Data will only be saved to CSV.")
            self.supabase = None

    def get_csv_filename(self, subreddit_name):
        """Generate CSV filename with timestamp."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        os.makedirs('results', exist_ok=True)
        return os.path.join('results', f'{subreddit_name}_{timestamp}.csv')

    def save_to_supabase(self, post_data):
        """Save post data to Supabase table."""
        if not self.supabase:
            return
            
        try:
            # Insert data into the reddit_posts table
            self.supabase.table('reddit_posts').insert(post_data).execute()
        except Exception as e:
            print(f"Error saving to Supabase: {str(e)}")

    def scrape_subreddit(self, subreddit_name, limit=None):
        """
        Scrape top posts of all time from a specified subreddit and save to CSV and Supabase.
        
        Args:
            subreddit_name (str): Name of the subreddit to scrape
            limit (int, optional): Maximum number of posts to scrape. None for no limit
        """
        subreddit = self.reddit.subreddit(subreddit_name)
        posts_processed = 0
        filename = self.get_csv_filename(subreddit_name)
        
        # Define the fields we want to save
        fields = ['id', 'title', 'author', 'score', 'upvote_ratio', 'created_utc',
                 'num_comments', 'url', 'selftext', 'is_self', 'permalink', 'comments',
                 'subreddit']  # Added subreddit field
        
        print(f'Saving data to {filename}')
        
        # Open CSV file and write header
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            
            # Get top posts of all time
            for post in subreddit.top(time_filter='all', limit=None):
                if limit and posts_processed >= limit:
                    break
                    
                try:
                    # Get post comments
                    post.comments.replace_more(limit=0)
                    # Clean and join comments, replacing newlines with spaces
                    comments = [' '.join(comment.body.split()) for comment in post.comments.list()]
                    comments_str = '|'.join(comments)
                    
                    # Clean post text fields
                    title = ' '.join(post.title.split()) if post.title else ''
                    selftext = ' '.join(post.selftext.split()) if post.selftext else ''
                    
                    # Create post data dictionary
                    post_data = {
                        'id': post.id,
                        'title': title,
                        'author': str(post.author),
                        'score': post.score,
                        'upvote_ratio': post.upvote_ratio,
                        'created_utc': datetime.fromtimestamp(post.created_utc).isoformat(),
                        'num_comments': post.num_comments,
                        'url': post.url,
                        'selftext': selftext,
                        'is_self': post.is_self,
                        'permalink': f'https://reddit.com{post.permalink}',
                        'comments': comments_str,
                        'subreddit': subreddit_name
                    }
                    
                    # Write the post data immediately to CSV
                    writer.writerow(post_data)
                    f.flush()  # Ensure data is written to disk
                    
                    # Save to Supabase
                    self.save_to_supabase(post_data)
                    
                    posts_processed += 1
                    if posts_processed % 10 == 0:
                        print(f'Processed {posts_processed} posts...')
                        
                except Exception as e:
                    print(f"Error processing post {post.id}: {str(e)}")
                    continue

        print(f'Finished processing {posts_processed} posts')
        print(f'Data saved to {filename}')

def main():
    # Example usage
    scraper = RedditScraper()
    
    # Get subreddit name from user
    subreddit_name = input("Enter subreddit name (without r/): ")
    
    # Get number of posts to scrape
    try:
        limit = int(input("Enter number of posts to scrape (0 for no limit): "))
        limit = None if limit == 0 else limit
    except ValueError:
        limit = None
    
    try:
        # Scrape the data
        print(f"Scraping r/{subreddit_name}...")
        scraper.scrape_subreddit(subreddit_name, limit=limit)
        
    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    main()

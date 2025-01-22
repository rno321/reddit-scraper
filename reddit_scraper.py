import os
import praw
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
import csv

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

    def scrape_subreddit(self, subreddit_name, limit=None):
        """
        Scrape top posts of all time from a specified subreddit.
        
        Args:
            subreddit_name (str): Name of the subreddit to scrape
            limit (int, optional): Maximum number of posts to scrape. None for no limit
        
        Returns:
            pandas.DataFrame: DataFrame containing the scraped data
        """
        subreddit = self.reddit.subreddit(subreddit_name)
        data = []
        posts_processed = 0
        
        # Get top posts of all time
        for post in subreddit.top(time_filter='all', limit=None):
            if limit and posts_processed >= limit:
                break
                
            try:
                # Get post comments
                post.comments.replace_more(limit=0)  # Remove MoreComments objects
                # Clean and join comments, replacing newlines with spaces
                comments = [' '.join(comment.body.split()) for comment in post.comments.list()]
                comments_str = '|'.join(comments)  # Join comments with pipe separator
                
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
                    'comments': comments_str
                }
                data.append(post_data)
                posts_processed += 1
                
                if posts_processed % 10 == 0:
                    print(f'Processed {posts_processed} posts...')
                    
            except Exception as e:
                print(f"Error processing post {post.id}: {str(e)}")
                continue

        print(f'Finished processing {posts_processed} posts')
        # Convert to DataFrame
        df = pd.DataFrame(data)
        return df

    def save_to_csv(self, df, subreddit_name):
        """Save the scraped data to a CSV file in the results folder."""
        # Create results directory if it doesn't exist
        os.makedirs('results', exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = os.path.join('results', f'{subreddit_name}_{timestamp}.csv')
        df.to_csv(filename, index=False, encoding='utf-8', quoting=csv.QUOTE_ALL)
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
        df = scraper.scrape_subreddit(subreddit_name, limit=limit)
        
        # Save the data
        scraper.save_to_csv(df, subreddit_name)
        
    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    main()

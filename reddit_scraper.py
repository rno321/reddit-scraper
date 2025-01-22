import os
import praw
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv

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

    def scrape_subreddit(self, subreddit_name, limit=None, sort='hot'):
        """
        Scrape posts from a specified subreddit.
        
        Args:
            subreddit_name (str): Name of the subreddit to scrape
            limit (int, optional): Maximum number of posts to scrape. None for no limit
            sort (str): Sort type ('hot', 'new', 'top', 'rising')
        
        Returns:
            pandas.DataFrame: DataFrame containing the scraped data
        """
        subreddit = self.reddit.subreddit(subreddit_name)
        
        # Get the appropriate listing based on sort type
        if sort == 'hot':
            posts = subreddit.hot(limit=limit)
        elif sort == 'new':
            posts = subreddit.new(limit=limit)
        elif sort == 'top':
            posts = subreddit.top(limit=limit)
        elif sort == 'rising':
            posts = subreddit.rising(limit=limit)
        else:
            raise ValueError("Sort must be one of: 'hot', 'new', 'top', 'rising'")

        # List to store post data
        data = []
        
        for post in posts:
            # Get post comments
            post.comments.replace_more(limit=0)  # Remove MoreComments objects
            comments = [comment.body for comment in post.comments.list()]
            
            # Create post data dictionary
            post_data = {
                'id': post.id,
                'title': post.title,
                'author': str(post.author),
                'score': post.score,
                'upvote_ratio': post.upvote_ratio,
                'created_utc': datetime.fromtimestamp(post.created_utc).isoformat(),
                'num_comments': post.num_comments,
                'url': post.url,
                'selftext': post.selftext,
                'is_self': post.is_self,
                'permalink': f'https://reddit.com{post.permalink}',
                'comments': comments
            }
            data.append(post_data)

        # Convert to DataFrame
        df = pd.DataFrame(data)
        return df

    def save_to_csv(self, df, subreddit_name):
        """Save the scraped data to a CSV file in the results folder."""
        # Create results directory if it doesn't exist
        os.makedirs('results', exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = os.path.join('results', f'{subreddit_name}_{timestamp}.csv')
        df.to_csv(filename, index=False, encoding='utf-8')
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
    
    # Get sort type
    sort_type = input("Enter sort type (hot/new/top/rising) [default: hot]: ").lower() or 'hot'
    
    try:
        # Scrape the data
        print(f"Scraping r/{subreddit_name}...")
        df = scraper.scrape_subreddit(subreddit_name, limit=limit, sort=sort_type)
        
        # Save the data
        scraper.save_to_csv(df, subreddit_name)
        
    except Exception as e:
        print(f"An error occurred: {str(e)}")

if __name__ == "__main__":
    main()

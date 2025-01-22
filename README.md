# Reddit Scraper

A Python script to scrape data from any subreddit using the Reddit API.

## Features

- Scrape posts from any public subreddit
- Collect post details including title, author, score, comments, and more
- Sort posts by hot, new, top, or rising
- Export data to CSV format
- Secure credential management using environment variables

## Setup

1. First, install the required dependencies:
```bash
pip install -r requirements.txt
```

2. Create a Reddit API application:
   - Go to https://www.reddit.com/prefs/apps
   - Click "create application"
   - Select "script"
   - Fill in the required information
   - Note down your client_id and client_secret

3. Create a `.env` file based on `.env.template` and fill in your Reddit API credentials:
```
REDDIT_CLIENT_ID=your_client_id_here
REDDIT_CLIENT_SECRET=your_client_secret_here
REDDIT_USER_AGENT=python:your_app_name:v1.0 (by /u/your_username)
```

## Usage

Run the script:
```bash
python reddit_scraper.py
```

Follow the prompts to:
1. Enter the subreddit name (without r/)
2. Specify the number of posts to scrape (0 for no limit)
3. Choose the sort type (hot/new/top/rising)

The script will create a CSV file with the scraped data in the current directory.

## Output Format

The script saves the following data for each post:
- Post ID
- Title
- Author
- Score
- Upvote ratio
- Creation timestamp
- Number of comments
- URL
- Self text (if any)
- Post type (self post or link)
- Reddit permalink
- Comments

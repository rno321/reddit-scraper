import os
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
from supabase import create_client

# Load environment variables
load_dotenv()

class QuestionFilter:
    def __init__(self):
        """Initialize the question filter."""
        # Common question words and phrases
        self.question_words = {
            'what', 'why', 'how', 'where', 'when', 'who', 'which', 'whose',
            'can', 'could', 'would', 'should', 'will', 'does', 'do', 'did',
            'is', 'are', 'was', 'were', 'has', 'have', 'had', 'anyone', 
            'anybody', 'help'
        }
        
        # Initialize Supabase client
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_KEY')
        if not supabase_url or not supabase_key:
            raise ValueError("Supabase credentials not found in .env file")
        self.supabase = create_client(supabase_url, supabase_key)
        
    def is_question(self, text):
        """
        Check if the text contains a question.
        
        Args:
            text (str): Text to analyze
            
        Returns:
            bool: True if text contains a question, False otherwise
        """
        if not isinstance(text, str):
            return False
            
        # Convert to lowercase for easier matching
        text = text.lower()
        
        # Check for question marks
        if '?' in text:
            return True
            
        words = text.split()
        if not words:
            return False
            
        # Check if sentence starts with a question word
        first_word = words[0]
        if first_word in self.question_words:
            return True
            
        # Check for question-like structures (e.g., "Can someone help")
        if len(words) >= 2:
            first_two = ' '.join(words[:2])
            if any(phrase in first_two for phrase in [
                'can you', 'could you', 'would you', 'does anyone',
                'can anyone', 'has anyone', 'is there', 'are there',
                'need help', 'looking for'
            ]):
                return True
                
        return False
        
    def filter_questions(self, subreddit=None):
        """
        Filter question posts from Supabase.
        
        Args:
            subreddit: Optional subreddit name to filter posts
            
        Returns:
            DataFrame with question posts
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
        
        # Identify questions from titles and self-text
        df['is_question_title'] = df['title'].apply(self.is_question)
        df['is_question_selftext'] = df['selftext'].apply(self.is_question)
        df['is_question'] = df['is_question_title'] | df['is_question_selftext']
        
        # Filter question posts
        questions_df = df[df['is_question']].copy()
        
        # Add confidence score based on multiple factors
        questions_df['question_confidence'] = questions_df.apply(self.calculate_confidence, axis=1)
        
        # Sort by confidence
        questions_df = questions_df.sort_values('question_confidence', ascending=False)
        
        # Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_dir = 'results'
        os.makedirs(results_dir, exist_ok=True)
        
        # Save to CSV
        subreddit_str = subreddit if subreddit else 'all'
        output_path = os.path.join(results_dir, f'question_posts_{subreddit_str}_{timestamp}.csv')
        questions_df.to_csv(output_path, index=False)
        
        # Print summary
        total_posts = len(df)
        question_posts = len(questions_df)
        print(f"\nQuestion Post Analysis:")
        print(f"Total posts analyzed: {total_posts}")
        print(f"Question posts found: {question_posts} ({question_posts/total_posts*100:.1f}%)")
        print(f"\nTop question indicators:")
        print("- Question mark in title:", sum(df['title'].str.contains('\?', na=False)))
        print("- Question mark in text:", sum(df['selftext'].str.contains('\?', na=False)))
        print("- Starts with question word:", sum(df['title'].str.lower().str.split().str[0].isin(self.question_words)))
        
        print(f"\nResults saved to: {output_path}")
        
        return questions_df
        
    def calculate_confidence(self, row):
        """Calculate confidence score for a question post."""
        score = 0
        
        # Question mark is a strong indicator
        if '?' in str(row['title']):
            score += 0.5
        if '?' in str(row['selftext']):
            score += 0.3
            
        # Starting with question word
        title_words = str(row['title']).lower().split()
        if title_words and title_words[0] in self.question_words:
            score += 0.4
            
        # Question-like phrases
        if any(phrase in str(row['title']).lower() for phrase in [
            'can you', 'could you', 'would you', 'does anyone',
            'can anyone', 'has anyone', 'need help', 'looking for'
        ]):
            score += 0.3
            
        # Normalize to 0-1 range
        return min(score, 1.0)

def main():
    # Example usage
    subreddit = input("Enter subreddit name to filter questions (or press Enter for all): ").strip() or None
    
    filter = QuestionFilter()
    questions_df = filter.filter_questions(subreddit=subreddit)
    
    # Display some example questions
    print("\nExample Questions (sorted by confidence):")
    for _, row in questions_df.head().iterrows():
        print(f"\nTitle: {row['title']}")
        print(f"Confidence: {row['question_confidence']:.2f}")
        print("-" * 80)
    
if __name__ == "__main__":
    main()

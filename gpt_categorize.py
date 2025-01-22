import os
import json
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI
import time
import re

# Load environment variables
load_dotenv()

class QuestionCategorizer:
    def __init__(self):
        """Initialize the GPT-4 question categorizer."""
        openai_key = os.getenv('OPENAI_API_KEY')
        if not openai_key:
            raise ValueError("OpenAI API key not found in .env file")
            
        self.client = OpenAI(api_key=openai_key)
        
    def clean_text(self, text):
        """Clean text by removing markdown, HTML, and extra whitespace."""
        if not isinstance(text, str):
            return ""
            
        # Remove markdown links [text](url)
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
        
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        
        # Remove multiple newlines and whitespace
        text = re.sub(r'\n\s*\n', '\n', text)
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
        
    def get_category(self, title, selftext=""):
        """
        Use GPT-4 to categorize a question.
        
        Args:
            title (str): Question title
            selftext (str): Question body text
            
        Returns:
            dict: Category information including main category, subcategory, and confidence
        """
        # Clean and truncate text
        title = self.clean_text(title)
        selftext = self.clean_text(selftext)
        
        # Truncate content if too long (keeping full title)
        if len(selftext) > 1500:  # Roughly 500 tokens
            selftext = selftext[:1500] + "..."
            
        # Combine title and text
        full_text = f"Title: {title}\n"
        if selftext:
            full_text += f"Content: {selftext}\n"
            
        # Create the prompt with emphasis on both title and content
        prompt = f"""Analyze this Reddit post and categorize it. Pay attention to both the title and content for context. The post is:

{full_text}

When categorizing, consider:
1. The main question or issue in the title
2. Additional context and details in the content
3. Any specific technologies or tools mentioned
4. The type of help or information being requested

Provide your response in this JSON format:
{{
    "main_category": "The main category of the question",
    "sub_category": "A more specific subcategory",
    "confidence": A number between 0 and 1 indicating your confidence,
    "reasoning": "Brief explanation of why you chose these categories, mentioning key points from both title and content"
}}

For main categories, choose from:
- Technical Support (for specific technical issues or errors)
- How-to Question (for learning how to do something)
- Feature Request (for suggesting new features)
- Bug Report (for reporting potential bugs)
- Integration Question (for connecting with other tools)
- Best Practices (for advice on proper usage)
- Comparison (for comparing tools or approaches)
- General Discussion (for open-ended topics)
- Other (if none of the above fit)

Keep the response strictly in the specified JSON format."""

        try:
            # Get GPT-4 response
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that categorizes questions about software and technology."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3  # Lower temperature for more consistent categorization
            )
            
            # Parse the JSON response
            category_data = json.loads(response.choices[0].message.content)
            return category_data
            
        except Exception as e:
            print(f"Error getting category: {str(e)}")
            return {
                "main_category": "Error",
                "sub_category": "Error",
                "confidence": 0,
                "reasoning": str(e)
            }
            
    def categorize_questions(self, csv_path, batch_size=25):
        """
        Categorize questions from a CSV file.
        
        Args:
            csv_path (str): Path to CSV file containing questions
            batch_size (int): Number of questions to process at once before saving
        """
        # Read questions
        df = pd.read_csv(csv_path)
        total_questions = len(df)
        
        print(f"Found {total_questions} questions to categorize")
        
        # Add category columns if they don't exist
        if 'gpt_main_category' not in df.columns:
            df['gpt_main_category'] = None
            df['gpt_sub_category'] = None
            df['gpt_confidence'] = None
            df['gpt_reasoning'] = None
            
        # Get timestamp for output files
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Process questions in batches
        for i in range(0, total_questions, batch_size):
            batch = df.iloc[i:i + batch_size]
            print(f"\nProcessing batch {i//batch_size + 1} of {(total_questions + batch_size - 1)//batch_size}")
            
            for idx, row in batch.iterrows():
                if pd.isna(df.at[idx, 'gpt_main_category']):
                    print(f"Categorizing question {idx + 1}/{total_questions}: {row['title'][:100]}...")
                    
                    # Get category from GPT-4
                    category_data = self.get_category(row['title'], row.get('selftext', ''))
                    
                    # Update DataFrame
                    df.at[idx, 'gpt_main_category'] = category_data['main_category']
                    df.at[idx, 'gpt_sub_category'] = category_data['sub_category']
                    df.at[idx, 'gpt_confidence'] = category_data['confidence']
                    df.at[idx, 'gpt_reasoning'] = category_data['reasoning']
                    
                    # Add a small delay to avoid rate limits
                    time.sleep(0.5)
            
            # Save progress after each batch
            output_path = os.path.join('results', f'categorized_questions_{timestamp}.csv')
            df.to_csv(output_path, index=False)
            print(f"Progress saved to: {output_path}")
            
        # Generate category summary
        summary = df['gpt_main_category'].value_counts()
        
        print("\nCategory Summary:")
        for category, count in summary.items():
            print(f"{category}: {count} questions ({count/total_questions*100:.1f}%)")
            
        # Save detailed category analysis
        analysis_path = os.path.join('results', f'category_analysis_{timestamp}.json')
        analysis = {
            'total_questions': total_questions,
            'category_counts': summary.to_dict(),
            'subcategory_analysis': {}
        }
        
        # Analyze subcategories for each main category
        for main_cat in df['gpt_main_category'].unique():
            sub_cats = df[df['gpt_main_category'] == main_cat]['gpt_sub_category'].value_counts()
            analysis['subcategory_analysis'][main_cat] = {
                'count': int(summary[main_cat]),
                'percentage': float(summary[main_cat]/total_questions*100),
                'subcategories': sub_cats.to_dict()
            }
            
        with open(analysis_path, 'w') as f:
            json.dump(analysis, f, indent=2)
            
        print(f"\nDetailed analysis saved to: {analysis_path}")
        print(f"Categorized questions saved to: {output_path}")
        
        return df, analysis

def main():
    # Check if OpenAI API key is set
    if not os.getenv('OPENAI_API_KEY'):
        print("Please set your OpenAI API key in the .env file:")
        print("OPENAI_API_KEY=your_api_key_here")
        return
        
    # Get input file
    csv_file = input("Enter the path to your questions CSV file: ")
    if not os.path.exists(csv_file):
        print(f"File not found: {csv_file}")
        return
        
    # Get batch size
    batch_size = int(input("Enter batch size (default: 25): ") or "25")
    
    # Initialize and run categorizer
    categorizer = QuestionCategorizer()
    df, analysis = categorizer.categorize_questions(csv_file, batch_size=batch_size)
    
if __name__ == "__main__":
    main()

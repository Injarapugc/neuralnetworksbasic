import requests
from bs4 import BeautifulSoup
import pymongo
import pandas as pd
import math
#pip install requests beautifulsoup4 pymongo pandas
# --- Configuration ---
MONGO_URI = "mongodb+srv://scraper_user:dbcAU6VniQrAYG9I@cluster0.au2rixl.mongodb.net/?appName=Cluster0" # Replace with your actual URI
DB_NAME = "web_scraping_assignment"
COLLECTION_NAME = "quotes"
#
class QuotesScraper:
    def __init__(self):
        # Using a Session to maintain cookies/login state across all requests
        self.session = requests.Session()
        self.base_url = "https://quotes.toscrape.com"
        self.all_extracted_data = []

    def task_1_login(self):
        print("Task 1: Logging in...")
        login_url = f"{self.base_url}/login"
        
        # 1. GET request to fetch the CSRF token required for login
        response = self.session.get(login_url)
        soup = BeautifulSoup(response.text, 'html.parser')
        csrf_token = soup.find('input', {'name': 'csrf_token'})['value']
        
        # 2. POST request to authenticate
        payload = {
            'csrf_token': csrf_token,
            'username': 'admin',
            'password': 'admin'
        }
        self.session.post(login_url, data=payload)
        print("Login successful. Session maintained.")

    def task_2_pagination(self):
        print("Task 2: Extracting paginated data (First 10 pages)...")
        
        for page_num in range(1, 11):
            page_url = f"{self.base_url}/page/{page_num}/"
            response = self.session.get(page_url)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            quotes = soup.find_all('div', class_='quote')
            for quote in quotes:
                text = quote.find('span', class_='text').text.strip()
                author = quote.find('small', class_='author').text.strip()
                tags = [tag.text for tag in quote.find_all('a', class_='tag')]
                
                self.all_extracted_data.append({
                    'Quote text': text,
                    'Author': author,
                    'Tags': ", ".join(tags),
                    'Type': 'Paginated',
                    'URL': page_url
                })
        print(f"Extracted {len(self.all_extracted_data)} quotes from pagination.")

    def task_3_lazy_loading(self):
        print("Task 3: Extracting lazy-loaded data via API...")
        # Bypassing Selenium by directly hitting the JSON API the infinite scroll uses
        
        page_num = 1
        has_next = True
        lazy_quotes_count = 0
        
        while has_next and lazy_quotes_count < 500:
            api_url = f"{self.base_url}/api/quotes?page={page_num}"
            response = self.session.get(api_url).json()
            
            for quote in response['quotes']:
                if lazy_quotes_count >= 500:
                    break
                    
                self.all_extracted_data.append({
                    'Quote text': quote['text'],
                    'Author': quote['author']['name'],
                    'Tags': ", ".join(quote['tags']),
                    'Type': 'Lazy loading',
                    'URL': api_url
                })
                lazy_quotes_count += 1
                
            has_next = response['has_next']
            page_num += 1
            
        print(f"Extracted {lazy_quotes_count} quotes from infinite scroll.")

    def output_requirements(self):
        print("Handling Output Requirements...")
        
        # 1. Store in MongoDB in chunks
        print("Connecting to MongoDB Atlas...")
        client = pymongo.MongoClient(MONGO_URI)
        db = client[DB_NAME]
        collection = db[COLLECTION_NAME]
        
        # Clear existing data for clean run (optional)
        collection.delete_many({}) 
        
        # Chunking logic to minimize database connection overhead
        chunk_size = 100
        total_records = len(self.all_extracted_data)
        num_chunks = math.ceil(total_records / chunk_size)
        
        print(f"Inserting {total_records} records in {num_chunks} chunks...")
        for i in range(0, total_records, chunk_size):
            chunk = self.all_extracted_data[i : i + chunk_size]
            collection.insert_many(chunk)
            
        print("Data successfully saved to MongoDB.")
        
        # 2. Generate CSV from the extracted data
        print("Generating CSV file...")
        df = pd.DataFrame(self.all_extracted_data)
        df.to_csv('extracted_quotes.csv', index=False, encoding='utf-8')
        print("Saved to 'extracted_quotes.csv'.")

if __name__ == "__main__":
    # Initialize and run the scraper
    scraper = QuotesScraper()
    scraper.task_1_login()
    scraper.task_2_pagination()
    scraper.task_3_lazy_loading()
    scraper.output_requirements()
    print("Assignment completed successfully!")
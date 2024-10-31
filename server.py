import os
import logging
from dotenv import load_dotenv
from flask import Flask, render_template, jsonify
import pandas as pd
from google.oauth2 import service_account
from googleapiclient.discovery import build
from typing import Optional, Dict, List, Tuple

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Google Sheets API setup
SCOPES = ['https://www.googleapis.com/auth/spreadsheets.readonly']
SPREADSHEET_ID = os.getenv('GOOGLE_SHEETS_ID')
RANGE_NAME = os.getenv('GOOGLE_SHEETS_RANGE')
CREDENTIALS_PATH = 'credentials/credentials.json'

def process_papers_data(df: pd.DataFrame) -> List[Dict]:
    """
    Process the papers data into a structured format
    """
    try:
        logger.debug("Starting to process papers data")
        logger.debug(f"Columns in DataFrame: {df.columns.tolist()}")
        
        # Initialize the structure for papers
        papers = []
        
        # Get the response columns (Paper 1 Responses, Paper 2 Responses, etc.)
        paper_columns = [col for col in df.columns if 'Responses' in col]
        logger.debug(f"Found paper columns: {paper_columns}")
        
        # For each paper column
        for i, paper_col in enumerate(paper_columns, 1):
            paper_data = {}
            
            # Get all fields for this paper
            for _, row in df.iterrows():
                try:
                    # Use 'Field' instead of 'Name of the field'
                    field_name = row.get('Field')
                    field_type = row.get('Response options (format, open-text, numeric, CV)')
                    response = row.get(paper_col)
                    
                    if pd.notna(field_name) and pd.notna(response):
                        paper_data[str(field_name)] = {
                            'value': str(response),
                            'type': str(field_type) if pd.notna(field_type) else 'unknown'
                        }
                        logger.debug(f"Processed field: {field_name} for paper {i}")
                except Exception as row_error:
                    logger.error(f"Error processing row: {row_error}")
                    continue
            
            if paper_data:
                papers.append({
                    'paper_number': i,
                    'fields': paper_data
                })
                logger.debug(f"Added paper {i} with {len(paper_data)} fields")
        
        logger.debug(f"Processed {len(papers)} papers successfully")
        return papers
        
    except Exception as e:
        logger.error(f"Error in process_papers_data: {str(e)}", exc_info=True)
        raise

def get_google_sheets_data() -> Optional[List[Dict]]:
    """
    Fetch and process data from Google Sheets
    """
    try:
        logger.debug("Creating credentials")
        creds = service_account.Credentials.from_service_account_file(
            CREDENTIALS_PATH, scopes=SCOPES)
        
        logger.debug("Building sheets service")
        service = build('sheets', 'v4', credentials=creds)
        sheet = service.spreadsheets()
        
        logger.debug(f"Fetching data from sheet {SPREADSHEET_ID}, range {RANGE_NAME}")
        result = sheet.values().get(
            spreadsheetId=SPREADSHEET_ID,
            range=RANGE_NAME
        ).execute()
        
        values = result.get('values', [])
        logger.debug(f"Retrieved {len(values)} rows of data")
        
        if not values:
            logger.warning("No data found in sheet")
            return None
            
        # Convert to pandas DataFrame
        df = pd.DataFrame(values[1:], columns=values[0])
        logger.debug(f"Created DataFrame with shape {df.shape}")
        
        # Process the data into structured format
        papers_data = process_papers_data(df)
        return papers_data
        
    except Exception as e:
        logger.error(f"Error in get_google_sheets_data: {str(e)}", exc_info=True)
        return None

@app.route('/')
@app.route('/index')
def index():
    """Serve the main application page"""
    return render_template('index.html')

@app.route('/api/papers')
def get_papers():
    """API endpoint to fetch processed papers data"""
    try:
        papers_data = get_google_sheets_data()
        if papers_data is None:
            return jsonify({'error': 'No data found'}), 404
        
        if len(papers_data) == 0:
            return jsonify({'error': 'No papers processed'}), 404
            
        return jsonify(papers_data)
        
    except Exception as e:
        logger.error(f"Error in get_papers endpoint: {str(e)}", exc_info=True)
        return jsonify({
            'error': 'Internal server error',
            'details': str(e)
        }), 500

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 3000))
    app.run(host='0.0.0.0', port=port, debug=True)
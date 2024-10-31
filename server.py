import os
from dotenv import load_dotenv
from flask import Flask, render_template, jsonify, Response, stream_with_context
import pandas as pd
from google.oauth2 import service_account
from googleapiclient.discovery import build
import json
from typing import Optional, Dict, Any, Union

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)

# Google Sheets API setup
SCOPES = ['https://www.googleapis.com/auth/spreadsheets.readonly']
SPREADSHEET_ID = os.getenv('GOOGLE_SHEETS_ID')
RANGE_NAME = os.getenv('GOOGLE_SHEETS_RANGE')
CREDENTIALS_PATH = 'credentials/credentials.json'

def get_google_sheets_data() -> Optional[pd.DataFrame]:
    """
    Fetch data from Google Sheets using service account credentials
    """
    try:
        creds = service_account.Credentials.from_service_account_file(
            CREDENTIALS_PATH, scopes=SCOPES)

        service = build('sheets', 'v4', credentials=creds)
        sheet = service.spreadsheets()

        result = sheet.values().get(
            spreadsheetId=SPREADSHEET_ID,
            range=RANGE_NAME
        ).execute()

        values = result.get('values', [])
        
        if not values:
            return None
            
        # Convert to pandas DataFrame
        df = pd.DataFrame(values[1:], columns=values[0])
        return df

    except Exception as e:
        print(f"Error accessing Google Sheets: {e}")
        return None

@app.route('/')
def index():
    """Serve the main application page"""
    return render_template('index.html')

@app.route('/api/data')
def get_data():
    """API endpoint to fetch Google Sheets data"""
    try:
        df = get_google_sheets_data()
        if df is None:
            return jsonify({'error': 'Failed to fetch data'}), 500
        
        # Convert DataFrame to dictionary and return as regular JSON
        data = df.to_dict(orient='records')
        return jsonify(data)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'})

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Not found'}), 404

@app.errorhandler(500)
def server_error(e):
    return jsonify({'error': 'Internal server error'}), 500

def validate_env_vars() -> bool:
    """Validate required environment variables"""
    required_vars = ['GOOGLE_SHEETS_ID', 'GOOGLE_SHEETS_RANGE']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print("Missing required environment variables:", missing_vars)
        return False
    return True

if __name__ == '__main__':
    # Validate environment variables
    if not validate_env_vars():
        print("Missing required environment variables. Exiting.")
        exit(1)

    # Ensure credentials directory exists
    os.makedirs('credentials', exist_ok=True)
    
    # Check if credentials file exists
    if not os.path.exists(CREDENTIALS_PATH):
        print(f"Warning: Credentials file not found at {CREDENTIALS_PATH}")
    
    # Get port from environment or use default
    port = int(os.environ.get("PORT", 3000))
    app.run(host='0.0.0.0', port=port, debug=True)
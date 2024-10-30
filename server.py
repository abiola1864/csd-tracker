import os
from flask import Flask, render_template, jsonify
import pandas as pd
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from google.oauth2 import service_account
import json

app = Flask(__name__)

# Google Sheets API setup
SCOPES = ['https://www.googleapis.com/auth/spreadsheets.readonly']
SPREADSHEET_ID = os.getenv('GOOGLE_SHEETS_ID')
RANGE_NAME = os.getenv('GOOGLE_SHEETS_RANGE')
CREDENTIALS_PATH = 'credentials/credentials.json'



def get_google_sheets_data():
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
        print("Error accessing Google Sheets: {}".format(e))  # Updated line
        return None

# Rest of the code remains the same as in the first artifact...

if __name__ == '__main__':
    # Glitch expects the app to listen on port 3000
    port = int(os.environ.get("PORT", 3000))
    app.run(host='0.0.0.0', port=port)
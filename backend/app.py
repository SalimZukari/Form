from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
from flask_httpauth import HTTPBasicAuth
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import os
from flask import render_template
import io
import matplotlib.pyplot as plt
import base64
import numpy as np
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import csv
from flask import Response

load_dotenv()

auth = HTTPBasicAuth()

users = {
    os.environ['ADMIN_USERNAME']: generate_password_hash(os.environ['ADMIN_PASSWORD'])
}

@auth.verify_password
def verify_password(username, password):
    if username in users and check_password_hash(users.get(username), password):
        return username

app = Flask(__name__)
limiter = Limiter(get_remote_address, app = app, default_limits=["200 per day", "50 per hour"])
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'data.db')
CORS(app)

# Initialize the database
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            Name TEXT,
            Age TEXT,
            Gender TEXT,
            Color TEXT,
            Workout TEXT,
            Number TEXT
        )
    ''')
    conn.commit()
    conn.close()

# Basic route to test server is running
@app.route('/')
@auth.login_required
def home():
    return 'Form backend is live!'


@app.route('/download_csv')
@auth.login_required
def download_csv():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT * FROM responses')
    rows = c.fetchall()
    column_names = [header[0] for header in c.description]
    conn.close()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(column_names)
    writer.writerows(rows)
    response = Response(buf.getvalue(), 
                        mimetype='text/csv',
                        headers = {'Content-Disposition': 'attachment; filename=responses.csv'})
    return response

    
@app.route('/responses')
@auth.login_required
def view_responses():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT * FROM responses')
    rows = c.fetchall()
    column_names = [header[0] for header in c.description]

    genders = [row[3] for row in rows]
    colors = [row[4] for row in rows]
    workouts = [row[5] for row in rows]

    gender_chart = pie_chart(genders)
    color_chart = pie_chart(colors)
    workout_chart = pie_chart(workouts)

    conn.close()
    
    
    results = []
    for row in rows:
        row = list(row)
        results.append(row)
        

    return render_template(
        'template.html',
        data=results,
        columns=column_names,
        gender_chart=gender_chart,
        color_chart=color_chart,
        workout_chart=workout_chart
    )




@app.route('/submit', methods=['POST'])
@limiter.limit("10/minute")
def submit():
    data = request.json
    if not data:
        return jsonify({'error': 'No JSON received'}), 400
    
    is_valid, error_response, status_code = validate_data(data)
    if not is_valid:
        return error_response, status_code

    name = data.get('question1', '')
    age = data.get('question2', '')
    gender = data.get('question3', '')
    color = data.get('question4', '')
    workout = data.get('question5', '')
    number = ', '.join(data.get('question6', []))


    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        INSERT INTO responses (Name, Age, Gender, Color, Workout, Number)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (name, age, gender, color, workout, number))
    conn.commit()
    conn.close()

    return jsonify({'message': 'Data saved successfully!'}), 200


def pie_chart(data):
    if not data:
        return None
    count = {}

    for item in data:
        if item in count:
            count[item] += 1
        else:
            count[item] = 1
    y = np.array(list(count.values()))
    labels = list(count.keys())
    plt.figure(figsize=(3,3))
    plt.pie(y, labels=labels, textprops={'fontsize': 10})
    plt.axis('equal')
    
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)
    plt.close()
    
    
    image_base64 = base64.b64encode(buf.read()).decode('utf-8')
    return image_base64

def validate_data(data):
    name = data.get('question1', '')
    age = data.get('question2', '')
    gender = data.get('question3', '')
    color = data.get('question4', '')
    workout = data.get('question5', '')
    numbers = data.get('question6', [])

    if len(name) < 2 or len(name) > 20:
        return False, jsonify({'error': f'Invalid name length: {len(name)}'}), 400
    
    try:
        int_age = int(age)
    except (ValueError, TypeError):
        return False, jsonify({'error': f'Invalid age value: {age}'}), 400
    if int_age < 0 or int_age > 120:
            return False, jsonify({'error': f'Invalid age value: {age}'}), 400
    
    Valid_genders = {"Man", "Woman"}
    if gender not in Valid_genders:
        return False, jsonify({'error': f'Invalid gender value: {gender}'}), 400
    
    Valid_colors = {"Red", "Blue", "Green"}
    if color not in Valid_colors:
        return False, jsonify({'error': f'Invalid color value: {color}'}), 400
    
    Valid_workouts = {"Daily", "Weekly", "Rarely"}
    if workout not in Valid_workouts:
        return False, jsonify({'error': f'Invalid workout value: {workout}'}), 400
    
    Valid_numbers = {str(i) for i in range(10)}
    for num in numbers:
        if num not in Valid_numbers:
            return False, jsonify({'error': f'Invalid number value: {num}'}), 400
    
    return True, None, None


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
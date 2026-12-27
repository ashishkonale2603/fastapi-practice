from fastapi import FastAPI, Path, HTTPException
import json

app=FastAPI()

@app.get('/')
def home():
    return 'Welcome to Home Page'

@app.get('/greet')
def hello():
    return 'Hello guys!'

def load_data():
    with open('students.json','r') as f:
        return json.load(f)

@app.get('/students')
def students():
    return load_data()

@app.get('/students/{student_id}')
def get_student(student_id: str =Path(...,description='Enter student ID', example=['S001'])):
    data=load_data()

    if student_id not in data:
        raise HTTPException(404,detail=f"Student with ID '{student_id}' not found")

    return data[student_id]

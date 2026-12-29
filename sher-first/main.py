from fastapi import FastAPI, Path, HTTPException, Query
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
def get_student(student_id: str =Path(...,description='Enter student ID', examples=['S001'])):
    data=load_data()

    if student_id not in data:
        raise HTTPException(404,detail=f"Student with ID '{student_id}' not found")

    return data[student_id]

SORT_FIELDS=['age', 'marks', 'name']
SORT_ORDER=['asc','desc']
@app.get('/sort')
def sort_students(
    sort_by: str=Query(None, description='Sort by name, age or marks', examples=['age']), 
    order_by: str=Query("asc", description='asc or desc', examples=['desc'])):

    if sort_by not in SORT_FIELDS:
        raise HTTPException(404, detail='Enter correct sort field')

    if order_by not in SORT_ORDER:
            raise HTTPException(404, detail='Enter correct sort order')

    data=load_data()

    student = []
    for student_id , info in data.items():
        info['id'] = student_id
        student.append(info)

    reverse = (order_by=="desc")
    sorted_students = sorted(student, key=lambda s: s[sort_by],reverse=reverse)

    return sorted_students

@app.get('/filter')
def filter_students(course: str = Query(None, description='Enter course', examples=['Python'])):
    data=load_data()

    if course is None:
        return data

    filtered_data={}

    for student_id, info in data.items():
        if info['course'].lower()==course.lower():
            filtered_data[student_id]=info

    return filtered_data

@app.get('/paginate')
def paginate_students(
        page: int = Query(1, ge=1, description='Enter page Number'),
        limit: int = Query(2, ge=1, description='Enter Limit for page')
    ):
    data=load_data()

    student = []
    for student_id , info in data.items():
        info['id'] = student_id
        student.append(info)

    start=(page-1) * limit
    end=start + limit

    page_student = student[start:end]

    return {
        "page": page,
        "limit": limit,
        "students":page_student,
        "total_students": len(student)
    }
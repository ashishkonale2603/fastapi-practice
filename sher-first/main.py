from fastapi import FastAPI, Path, HTTPException, Query
from pydantic import BaseModel, Field, field_validator, computed_field, EmailStr
from fastapi.middleware.cors import CORSMiddleware
import json

app=FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_headers=["*"],
    allow_methods=["*"]
)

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


# Pydantic
class Student(BaseModel):
    id      : str = Field(..., examples=["S001"])
    name    : str = Field(..., min_length=2, max_length=50)
    age     : int = Field(..., gt=0, le=100)
    course  : str = Field(..., max_length=50)
    marks   : int = Field(..., ge=0, le=100)
    email   : EmailStr

    #Custom Rule : Name must contain only letters and spaces
    @field_validator("name")#name=Kabir singh
    @classmethod
    def check_name(cls, value):
        if not value.replace(" ", "").isalpha():
            raise ValueError("Name must contain only letters and spaces")
        
        return value.title()

    @computed_field
    @property
    def grade(self) -> str:
        if self.marks >= 90:
            return "A+"
        elif self.marks >= 80:
            return "A"
        elif self.marks >= 70:
            return "B"
        elif self.marks >= 60:
            return "C"
        else:
            return "F"

def save_data(data):
    with open('students.json','w') as f:
            json.dump(data,f)

@app.post('/create')
def create_student(student: Student):
    data=load_data()
    data[student.id]=student.model_dump(exclude='id')
    save_data(data)

    return {"message":"Student created"}

class StudentUpdate(BaseModel):
    name    : str | None = Field(None, min_length=2, max_length=50)
    age     : int | None = Field(None, gt=0, lt=100)
    course  : str | None = Field(None, max_length=50)
    marks   : int | None = Field(None, ge=0, le=100)
    email   : EmailStr | None = None


@app.put("/update/{student_id}")
def update_student(
    student_update : StudentUpdate,
    student_id : str = Path(..., description="The Id of the student", examples=["S001"])#student_id="S001"
):
    data = load_data()

    if student_id not in data:
        raise HTTPException(
            status_code=404,
            detail=f"Student with Id '{student_id}' not found"
        )

    existing = data[student_id]
    update = student_update.model_dump(exclude_unset=True)

    for key, value in update.items():
        existing[key] = value

    student = Student(id=student_id, **existing)

    data[student_id] = student.model_dump(exclude=["id", "grade"])
    save_data(data)

    return {"Message": "Student Updated Successfully", "student":student}

@app.delete('/delete/{student_id}')
def delete_student(
    student_id : str = Path(..., description="The Id of the student", examples=["S001"])
):
    data = load_data()

    if student_id not in data:
        raise HTTPException(
            status_code=404,
            detail=f"Student with id '{student_id}' not found"
        )

    del data[student_id]
    save_data(data)

    return {"message": f"Student '{student_id}' deleted successfully"}
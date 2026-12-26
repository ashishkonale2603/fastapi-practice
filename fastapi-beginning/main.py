from fastapi import FastAPI, Path, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field
from typing import Annotated, Literal, Optional
import aiofiles
import json

app=FastAPI()

class Patient(BaseModel):

    id: Annotated[str, Field(..., description="ID of the Patient")]
    name: Annotated[str, Field(..., description="Name of the Patient")]
    city: Annotated[str, Field(..., description="City of the Patient")]
    age: Annotated[int, Field(..., gt=0, lt=120,  description="Age of the Patient")]
    gender: Annotated[Literal['male', 'female', 'others'], Field(..., description="Gender of the Patient")]
    height: Annotated[float, Field(..., gt=0, description="Height of the Patient in Mtr")]
    weight: Annotated[float, Field(..., gt=0, description="Weight of the Patient in Kg")]

    @computed_field
    @property
    def bmi(self)-> float:
        bmi=round(self.weight/(self.height**2), 2)
        return bmi

    @computed_field
    @property
    def verdict(self)-> str:
        if self.bmi < 18.5:
            return 'Underweight'
        elif self.bmi < 25:
            return 'Normal'
        elif self.bmi < 30:
            return 'Overweight'
        else:
            return 'Obese'


class PatientUpdate(BaseModel):
    name: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    age: Annotated[Optional[int], Field(default=None, gt=0)]
    gender: Annotated[Optional[Literal['male','female','others']], Field(default=None)]
    height: Annotated[Optional[float], Field(default=None, gt=0)]
    weight: Annotated[Optional[float], Field(default=None, gt=0)]

async def load_data():
    async with aiofiles.open("patients.json",mode='r') as f:
        content=await f.read()
    return json.loads(content)

async def save_data(data):
    async with aiofiles.open('patients.json',mode='w') as f:
        await f.write(json.dumps(data))

@app.get("/")
async def hello():
    return {'message':'Patient Management System'}

@app.get("/about")
async def about():
    return {'message':'A fully functional API to manage your patient records'}

@app.get("/view")
async def view():
    data=await load_data()
    return data

@app.get("/patient/{patient_id}")
async def view_patient(patient_id: str = Path(..., description="ID of the patient", example="P001")):
    data=await load_data()
    if patient_id in data:
        return data[patient_id]
    raise HTTPException(status_code=404, detail="Patient not found...")

@app.get("/sort")
async def sort_patients(sort_by: str = Query(..., description="Sort on the basis of Height, Weight, BMI"), order: str=Query("asc", description="Sort in asc or desc", )):
    valid_fields=['height', 'weight', 'bmi']

    if sort_by not in valid_fields:
        raise HTTPException(status_code=404, detail=f"Invalid field select from {valid_fields}")

    if order not in ['asc', 'desc']:
        raise HTTPException(status_code=404, detail="Invalid select between asc and desc")

    sort_order=''
    if order=="desc":
        sort_order=True
    else:
        sort_order=False

    data=await load_data()

    sorted_data=sorted(data.values(), key=lambda x: x.get(sort_by,0), reverse=sort_order)

    return sorted_data

@app.post('/create')
async def create_patient(patient: Patient):
    data=await load_data()
    if patient.id in data:
        raise HTTPException(status_code=400, detail='Patient already exist')

    data[patient.id]=patient.model_dump(exclude=['id'])

    await save_data(data)
    
    return JSONResponse(status_code=201, content={'message':'Patient created successfully'})

@app.delete('/delete/{patient_id}')
async def delete_patient(patient_id):
    data=await load_data()

    if patient_id not in data:
            raise HTTPException(status_code=400, detail='Patient not found')

    del data[patient_id]
    await save_data(data)

    return JSONResponse(status_code=200, content={'message':'patient deleted'})

@app.put('/edit/{patient_id}')
async def update_patient(patient_id: str, patient_update: PatientUpdate):
    data=await load_data()

    if patient_id not in data:
        raise HTTPException(status_code=400, detail='Patient not found')

    existing_patient_info = data[patient_id]

    updated_patient_info=patient_update.model_dump(exclude_unset=True)

    for key, value in updated_patient_info.items():
        existing_patient_info[key]=value

    existing_patient_info['id']=patient_id
    patient_pydantic_obj= Patient(**existing_patient_info)

    existing_patient_info= patient_pydantic_obj.model_dump(exclude='id')

    data[patient_id]=existing_patient_info
    await save_data(data)

    return JSONResponse(status_code=200, content={'message':'patient updated'})
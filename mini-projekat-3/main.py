from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI(title="Mini projekat 3 - Task API", version="1.0.0")


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)


class Task(TaskCreate):
    id: int


tasks: list[Task] = []
next_task_id = 1


@app.get("/tasks", response_model=list[Task], tags=["tasks"])
def get_tasks() -> list[Task]:
    return tasks


@app.post("/tasks", response_model=Task, status_code=status.HTTP_201_CREATED, tags=["tasks"])
def create_task(task_data: TaskCreate) -> Task:
    global next_task_id
    clean_title = task_data.title.strip()
    if not clean_title:
        raise HTTPException(status_code=422, detail="Naziv ne smije biti prazan.")
    if any(task.title.casefold() == clean_title.casefold() for task in tasks):
        raise HTTPException(status_code=409, detail="Zadatak sa ovim nazivom vec postoji.")
    new_task = Task(
        id=next_task_id,
        title=clean_title,
        description=task_data.description.strip(),
    )
    tasks.append(new_task)
    next_task_id += 1
    return new_task

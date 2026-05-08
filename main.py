from fastapi import FastAPI, Depends, UploadFile, File, Form, Request, Response, Cookie
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import os, shutil, hashlib

import models
from database import SessionLocal, engine

# Створюємо таблиціpython -m uvicorn main:app --reload
models.Base.metadata.create_all(bind=engine)

app = FastAPI()

# Дозволяємо сайту бачити папку з картинками
if not os.path.exists("uploads"): os.makedirs("uploads")
app.mount("/static_uploads", StaticFiles(directory="uploads"), name="uploads")

# Налаштовуємо шаблони
templates = Jinja2Templates(directory="templates")

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

def hash_password(password: str):
    return hashlib.sha256(password.encode()).hexdigest()

@app.get("/", response_class=HTMLResponse)
async def main_page(request: Request, db: Session = Depends(get_db), user_id: str = Cookie(None)):
    # Дістаємо всі фото з бази
    photos = db.query(models.Photo).all()
    
    # ПРАВИЛЬНИЙ ПОРЯДОК: спочатку request, потім назва файлу, потім контекст
    return templates.TemplateResponse(
        request=request, 
        name="index.html", 
        context={"user_id": user_id, "photos": photos}
    )

@app.post("/register")
def register_user(response: Response, username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    hashed_pwd = hash_password(password)
    new_user = models.User(username=username, hashed_password=hashed_pwd)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Зберігаємо ID користувача в Куки на 1 день
    response = HTMLResponse(content=f"<h2>Вітаємо, {username}!</h2><a href='/'>Перейти до фото</a>")
    response.set_cookie(key="user_id", value=str(new_user.id))
    return response

@app.post("/upload")
async def upload_photo(user_id: int = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    file_path = f"uploads/{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    new_photo = models.Photo(filename=file.filename, owner_id=user_id)
    db.add(new_photo)
    db.commit()
    
    # Повертаємо на головну
    return HTMLResponse(content="<h2>Готово!</h2><a href='/'>Назад до галереї</a>")
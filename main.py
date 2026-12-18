import os, shutil
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session
from fastapi.responses import HTMLResponse
from fastapi.openapi.docs import get_swagger_ui_html

import models
from database import engine, get_db
from auth import hash_password, verify_password, create_token, get_current_user

models.Base.metadata.create_all(bind=engine)
app = FastAPI(docs_url=None)

os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

class UserData(BaseModel):
    username: str
    password: str
    role: str = "user"

class PostData(BaseModel):
    title: str
    content: str

@app.post("/register")
def register(user: UserData, db: Session = Depends(get_db)):
    if db.query(models.User).filter_by(username=user.username).first():
        raise HTTPException(400, "Username already exists")
    new_user = models.User(username=user.username, password=hash_password(user.password), role=user.role)
    db.add(new_user)
    db.commit()
    return {"msg": "Registered"}

@app.post("/login")
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(username=form.username).first()
    if not user or not verify_password(form.password, user.password):
        raise HTTPException(401, "Wrong login details")
    token = create_token({"sub": user.username, "role": user.role})
    return {"access_token": token, "token_type": "bearer"}

@app.post("/upload-avatar")
def upload_avatar(file: UploadFile = File(...), user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    path = f"uploads/{user.username}_{file.filename}"
    with open(path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    user.avatar = path
    db.commit()
    return {"msg": "Uploaded", "path": path}

@app.post("/posts")
def create_post(post: PostData, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    new_post = models.Post(title=post.title, content=post.content, user_id=user.id)
    db.add(new_post)
    db.commit()
    db.refresh(new_post)
    return new_post

@app.get("/posts")
def get_posts(skip: int = 0, limit: int = 5, db: Session = Depends(get_db)):
    return db.query(models.Post).offset(skip).limit(limit).all()

@app.put("/posts/{post_id}")
def update_post(post_id: int, data: PostData, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    post = db.query(models.Post).filter_by(id=post_id).first()
    if not post:
        raise HTTPException(404, "Not found")
    if post.user_id != user.id and user.role != "admin":
        raise HTTPException(403, "Not allowed")
    post.title = data.title
    post.content = data.content
    db.commit()
    return {"msg": "Updated"}

@app.delete("/posts/{post_id}")
def delete_post(post_id: int, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    post = db.query(models.Post).filter_by(id=post_id).first()
    if not post:
        raise HTTPException(404, "Not found")
    if post.user_id != user.id and user.role != "admin":
        raise HTTPException(403, "Not allowed")
    db.delete(post)
    db.commit()
    return {"msg": "Deleted"}

@app.get("/health")
def health():
    return {"status": "ok"}
@app.get("/docs", include_in_schema=False)
def custom_docs():
    html = get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title="Blog API Docs",
        swagger_ui_parameters={"persistAuthorization": True},
    ).body.decode()

    toggle = """
    <style>
        body.dark { background: #121212 !important; }
        body.dark .swagger-ui { filter: invert(88%) hue-rotate(180deg); }
        #theme-btn {
            position: fixed; top: 15px; right: 20px; z-index: 9999;
            padding: 8px 14px; border: none; border-radius: 6px;
            background: #222; color: #fff; cursor: pointer; font-weight: bold;
        }
        body.dark #theme-btn { background: #f5f5f5; color: #111; }
    </style>
    <button id="theme-btn" onclick="toggleTheme()">🌙 Dark Mode</button>
    <script>
        function applyTheme(mode) {
            if (mode === 'dark') {
                document.body.classList.add('dark');
                document.getElementById('theme-btn').innerText = '☀️ Day Mode';
            } else {
                document.body.classList.remove('dark');
                document.getElementById('theme-btn').innerText = '🌙 Dark Mode';
            }
        }
        function toggleTheme() {
            const isDark = document.body.classList.contains('dark');
            const next = isDark ? 'light' : 'dark';
            localStorage.setItem('theme', next);
            applyTheme(next);
        }
        applyTheme(localStorage.getItem('theme') || 'light');
    </script>
    """
    return HTMLResponse(html.replace("</body>", toggle + "</body>"))
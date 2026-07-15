from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
import os

# Identify the database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./scores.db")

# Create engine and session
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database model
class PlayerScore(Base):
    __tablename__ = "player_scores"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(String, unique=True, index=True)
    score = Column(Integer, default=0)

# Initialize database
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Star Blaster Backend")

# Pydantic schema for validation
class ScoreCreate(BaseModel):
    player_id: str
    score: int

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/api/scores")
def update_score(score_data: ScoreCreate, db: Session = Depends(get_db)):
    player_score = db.query(PlayerScore).filter(PlayerScore.player_id == score_data.player_id).first()
    if player_score:
        # Update existing score if the new score is higher
        if score_data.score > player_score.score:
            player_score.score = score_data.score
    else:
        # Create new score entry
        player_score = PlayerScore(player_id=score_data.player_id, score=score_data.score)
        db.add(player_score)
    db.commit()
    db.refresh(player_score)
    return {"message": "Score updated successfully", "data": {"player_id": player_score.player_id, "score": player_score.score}}

@app.get("/api/scores/{player_id}")
def get_score(player_id: str, db: Session = Depends(get_db)):
    player_score = db.query(PlayerScore).filter(PlayerScore.player_id == player_id).first()
    if not player_score:
        raise HTTPException(status_code=404, detail="Player not found")
    return {"player_id": player_score.player_id, "score": player_score.score}

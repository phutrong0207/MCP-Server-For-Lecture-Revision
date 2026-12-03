from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
NOTES_DIR = PROJECT_ROOT/"notes"
DB_DIR = PROJECT_ROOT/"chroma_db"
COLLECTION_NAME = "trongs_Lecture_notes"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100
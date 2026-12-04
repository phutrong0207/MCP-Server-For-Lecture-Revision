from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
NOTES_DIR = PROJECT_ROOT/"notes"
DB_DIR = PROJECT_ROOT/"chroma_db"
COLLECTION_NAME = "trongs_lecture_notes"
CHUNK_SIZE = 800 #A few paragraph: enough context, but still focused
CHUNK_OVERLAP = 100 # 100 overlap so sentences cut between chunks still appear in one
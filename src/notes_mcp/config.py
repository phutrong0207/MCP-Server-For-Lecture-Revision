"""Settings for the project: folder paths and chunking values.

All other files import this one, so there is only one place to change settings.
"""

from pathlib import Path

# Full path to the project folder.
# __file__ = this file (config.py). .resolve() makes it a full path.
# .parents[0] = notes_mcp, .parents[1] = src, .parents[2] = project folder.
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Folder with my lecture notes (one subfolder per module, e.g. notes/advanced-ai/).
NOTES_DIR = PROJECT_ROOT/"notes"

# Folder where ChromaDB saves the vector database on disk.
DB_DIR = PROJECT_ROOT/"chroma_db"

# Name of the collection (like a table) inside ChromaDB that stores all chunks.
COLLECTION_NAME = "trongs_lecture_notes"

# Number of characters in each chunk.
CHUNK_SIZE = 800 #A few paragraph: enough context, but still focused

# Number of characters repeated between two neighbouring chunks.
# Must be smaller than CHUNK_SIZE, otherwise split_text() never moves forward.
CHUNK_OVERLAP = 100 # 100 overlap so sentences cut between chunks still appear in one

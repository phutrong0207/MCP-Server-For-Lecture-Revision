"""Read lecture notes (PDF and PPTX), split them into chunks and save them in ChromaDB.

Run from the project folder:  python src/notes_mcp/ingest.py
Run it again after adding new notes. upsert updates old chunks instead of duplicating them.
"""

import chromadb                     # vector database
import config                       # my settings (paths, chunk size, ...)
import logging                      # used to hide noisy warnings from pypdf
from pypdf import PdfReader         # reads text from PDF files
from pptx import Presentation       # reads text from PowerPoint files (package: python-pptx)

# Only show pypdf errors. This hides harmless warnings like "Ignoring wrong pointing object".
logging.getLogger("pypdf").setLevel(logging.ERROR)

def read_pdf(path):
    """Read a PDF file.

    path: path to the .pdf file.
    Returns a list of (page_number, text) tuples. Page numbers start at 1.
    """
    allText = []                        # list of (page number, text) for every page
    pages = PdfReader(path).pages       # all pages in the PDF
    for pageNum, page in enumerate(pages, start=1):   # pageNum = 1, 2, 3, ...
        text = page.extract_text()      # text on this page (can be None if no text)
        allText.append((pageNum, text or "")) #return empty string if the page contains only images
    return allText

def read_pptx(path):
    """Read a PowerPoint (.pptx) file.

    path: path to the .pptx file.
    Returns a list of (slide_number, text) tuples. Slide numbers start at 1.
    """
    allText = []                        # list of (slide number, text) for every slide
    slides = Presentation(path).slides  # all slides in the presentation
    for slideNum, slide in enumerate(slides, start = 1):   # slideNum = 1, 2, 3, ...
        shapesInSlide = slide.shapes    # everything on the slide (text boxes, images, ...)
        text = ""                       # all text on this slide, built up shape by shape
        for shape in shapesInSlide:
            if shape.has_text_frame:    # only shapes that can hold text
                text += shape.text + "\n"   # new line so text from different shapes doesn't stick together
        allText.append((slideNum, text))
    return allText

def split_text(text, size = config.CHUNK_SIZE, overlap = config.CHUNK_OVERLAP):
    """Split text into chunks of `size` characters.

    Neighbouring chunks share `overlap` characters, so a sentence cut at a
    boundary still appears whole in one chunk. overlap must be smaller than size.
    Returns a list of strings (the chunks).
    """
    splitted = []                       # list of chunks to return
    i = 0                               # start position of the current chunk
    while i < len(text):
        chunk = text[i:i+size]          # take `size` characters starting at i
        i += size - overlap             # move forward, but step back by `overlap`
        splitted.append(chunk)
    return splitted

def main():
    """Read every PDF/PPTX in NOTES_DIR, split it into chunks and save them in ChromaDB."""
    # 1. Connect to the database and open (or create) the collection
    client = chromadb.PersistentClient(path=str(config.DB_DIR))   # connection saved to chroma_db/
    collection = client.get_or_create_collection(config.COLLECTION_NAME)   # the "table" for chunks

    total_chunks = 0                    # counts how many chunks were saved

    # 2. Look at every file in notes/ and all its subfolders
    for path in config.NOTES_DIR.rglob("*"):   # path = one file or folder inside notes/

        # 3. Choose the right reader based on the file type
        if path.suffix.lower() == ".pdf":
            pages = read_pdf(path)      # pages = list of (page number, text)
        elif path.suffix.lower() == ".pptx":
            pages = read_pptx(path)
        else:
            continue  # skip anything that isn't a PDF or PowerPoint

        # 4. The folder the file is in = the module name
        module = path.parent.name       # e.g. notes/advanced-ai/week1.pdf -> "advanced-ai"

        # 5. Go through each page/slide
        for page_num, text in pages:
            text = text.strip()         # remove spaces/new lines at the start and end
            if not text:
                continue  # skip empty pages

            # 6. Split the page into chunks and save each one
            for chunk_num, chunk in enumerate(split_text(text)):   # chunk_num = 0, 1, 2, ...
                collection.upsert(
                    # unique id, e.g. "advanced-ai-week1.pdf-p3-c0"
                    ids=[f"{module}-{path.name}-p{page_num}-c{chunk_num}"],
                    # the chunk text (Chroma turns it into an embedding automatically)
                    documents=[chunk],
                    # extra info used for filtering and showing sources
                    metadatas=[{"module": module, "file": path.name, "page": page_num}],
                )
                total_chunks += 1

        # 7. Show progress
        print(f"Loaded {path.name} ({module})")

    print(f"Done! {total_chunks} chunks saved.")


# Only run main() when this file is run directly, not when it is imported (e.g. by tests).
if __name__ == "__main__":
    main()

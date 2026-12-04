import chromadb
import config
import logging
from pypdf import PdfReader
from pptx import Presentation
logging.getLogger("pypdf").setLevel(logging.ERROR)

def read_pdf(path):
    allText = []
    pages = PdfReader(path).pages
    for pageNum, page in enumerate(pages, start=1):
        text = page.extract_text()
        allText.append((pageNum, text or "")) #return empty string if the page contains only images
    return allText

def read_pptx(path):
    allText = []
    slides = Presentation(path).slides
    for slideNum, slide in enumerate(slides, start = 1):
        shapesInSlide = slide.shapes
        text = ""
        for shape in shapesInSlide:
            if shape.has_text_frame:
                text += shape.text + "\n"
        allText.append((slideNum, text))
    return allText

def split_text(text, size = config.CHUNK_SIZE, overlap = config.CHUNK_OVERLAP):
    splitted = []
    i = 0
    while i < len(text):
        chunk = text[i:i+size]
        i += size - overlap
        splitted.append(chunk)
    return splitted

def main():
    # 1. Connect to the database and open (or create) the collection
    client = chromadb.PersistentClient(path=str(config.DB_DIR))
    collection = client.get_or_create_collection(config.COLLECTION_NAME)

    total_chunks = 0

    # 2. Look at every file in notes/ and all its subfolders
    for path in config.NOTES_DIR.rglob("*"):

        # 3. Choose the right reader based on the file type
        if path.suffix.lower() == ".pdf":
            pages = read_pdf(path)
        elif path.suffix.lower() == ".pptx":
            pages = read_pptx(path)
        else:
            continue  # skip anything that isn't a PDF or PowerPoint

        # 4. The folder the file is in = the module name
        module = path.parent.name

        # 5. Go through each page/slide
        for page_num, text in pages:
            text = text.strip()
            if not text:
                continue  # skip empty pages

            # 6. Split the page into chunks and save each one
            for chunk_num, chunk in enumerate(split_text(text)):
                collection.upsert(
                    ids=[f"{module}-{path.name}-p{page_num}-c{chunk_num}"],
                    documents=[chunk],
                    metadatas=[{"module": module, "file": path.name, "page": page_num}],
                )
                total_chunks += 1

        # 7. Show progress
        print(f"Loaded {path.name} ({module})")

    print(f"Done! {total_chunks} chunks saved.")


if __name__ == "__main__":
    main()
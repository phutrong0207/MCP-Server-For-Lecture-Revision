# CLAUDE.md – Lecture Notes MCP Server

This file gives Claude (and any reader) the context for this project: what it is, why it exists,
the decisions made so far, the current progress, and how I want help.

---

## 1. About me and how to help

- I'm Trong, a second-year Computer Science (Year in Industry) student at the University of Liverpool.
  English is my second language (Vietnamese is my first).
- I'm building this project **myself** to learn and to show on my CV for 2027 software / AI placements
  (e.g. Engelhart's AI & Agentic Platform placement, which uses MCP servers, RAG and vector databases).
- **Do NOT write full code for me or edit my files without asking.**
  - Explain concepts in **simple, short English**.
  - Give **steps, hints and links to docs**, not finished solutions.
  - **Review** my code like a senior developer: point out bugs and explain *why*, but let me fix them.
  - If I'm stuck, give a **smaller hint** first. Only give code if I explicitly ask for it.
- I should be able to explain every line in an interview.

---

## 2. What the project is

An **MCP (Model Context Protocol) server** that lets Claude **search my lecture notes** (PDF and
PowerPoint) using **RAG (Retrieval-Augmented Generation)**.

Example: I ask Claude *"Explain TCP's three-way handshake using my Computer Networks notes"*, and
Claude calls my `search_notes` tool, gets the most relevant chunks (with module, file and page),
and answers using them.

### Why not just upload files to Claude?
- A year of notes is too large to upload into every chat (context window limits).
- Uploaded files only exist in one chat; this database is saved and reusable.
- Only the most relevant chunks are sent, so answers are more precise, faster and cheaper,
  with exact sources (module / file / page).
- It's the same pattern companies use to give AI agents access to large document sets.

---

## 3. Key concepts (my own understanding)

- **MCP:** a standard way to connect an AI app to tools and data. The **host app** (e.g. Claude
  Desktop / Claude Code) asks the **server** what tools it has (names + docstrings + type hints).
  The **model** decides which tool to use; the host sends the request to the server; the
  **server runs its own code** and returns the result; the model uses it to answer.
  - Model = the "brain" (decides, writes text, can't run code).
  - Host app = the "body" (connects to servers, runs tool calls, can ask the user for approval).
  - Client = the host's connection to one server.
  - Messages use JSON-RPC; this project uses **stdio** (local) transport.
- **RAG:** split documents into **chunks** → turn each chunk into an **embedding** (numbers that
  represent meaning) → store in a **vector database** → for a question, find the most similar
  chunks and give them to the model.
- **Why split into chunks:** one embedding can only capture one meaning well; embedding models
  have a length limit; Claude only needs the relevant parts; chunks keep exact page sources.
- **Chunk size / overlap:** size = characters per chunk; overlap = characters repeated between
  neighbouring chunks so sentences cut at a boundary still appear whole in one chunk.
  The start moves forward by `size - overlap` each time, so overlap **must be smaller than size**
  (otherwise the loop never moves forward → infinite loop).
- **ChromaDB:** `PersistentClient(path=...)` = connection saved to a folder (`chroma_db/`);
  a **collection** = like a table. `upsert` = insert, or update if the id already exists, so
  re-running ingest doesn't create duplicates. Chroma creates the embeddings automatically
  with a small built-in model.

---

## 4. Project structure

```
MCP Server For Lecture Revision/
├── venv/                  # virtual environment (ignored by Git)
├── notes/                 # my lecture PDFs/PPTX, one subfolder per module (ignored by Git)
│   └── <module-name>/     # e.g. advanced-ai/ — folder name = module name
├── chroma_db/             # vector database, created by ingest.py (ignored by Git)
├── src/
│   └── notes_mcp/
│       ├── __init__.py
│       ├── config.py      # paths and settings
│       ├── ingest.py      # read notes → split → save to Chroma
│       └── server.py      # MCP server with tools
├── tests/                 # pytest tests (to do)
├── docs/                  # screenshots / diagrams for README (to do)
├── .gitignore             # venv/, __pycache__/, *.pyc, .env, notes/, chroma_db/
├── requirements.txt       # from `pip freeze`
├── CLAUDE.md
└── README.md
```

- `notes/` is **not uploaded** because lecture slides belong to the university.
- Files are run directly from the project folder, e.g. `python src/notes_mcp/ingest.py`,
  so modules import each other with plain `import config`.

---

## 5. Setup

- Windows, VS Code, PowerShell, GitHub Desktop.
- Folder names contain spaces → use quotes in the terminal, e.g. `cd "MCP Server For Lecture Revision"`.
- Virtual environment: `python -m venv venv`, activate with `venv\Scripts\activate`.
- Libraries: `pip install "mcp[cli]" chromadb pypdf python-pptx`, then `pip freeze > requirements.txt`.
  - Note: install `python-pptx`, but import it as `from pptx import Presentation`.
- In VS Code, select the interpreter inside `venv` (Ctrl+Shift+P → "Python: Select Interpreter").

---

## 6. Design decisions

| Decision | Choice | Reason |
|---|---|---|
| Vector DB | ChromaDB (local, persistent) | Free, simple, creates embeddings automatically |
| File types | PDF (`pypdf`) and PPTX (`python-pptx`) | My lecture notes come in both formats |
| Module name | Name of the file's parent folder in `notes/` | Lets the server filter and cite by module |
| Chunk size | 800 characters | A few paragraphs: enough context, still focused |
| Chunk overlap | 100 characters | Keeps sentences cut at a boundary in one chunk |
| Chunk id | `module-filename-p{page}-c{chunk}` | Unique even if two modules have the same file name |
| Saving | `collection.upsert` | Re-running ingest updates instead of duplicating |
| Metadata | `module`, `file`, `page` | For filtering and showing sources |
| Settings | All in `config.py` | One place to change paths/values |
| PDF warnings | `logging.getLogger("pypdf").setLevel(logging.ERROR)` | Hide harmless "Ignoring wrong pointing object" warnings |

---

## 7. Current progress

### `config.py` — done (written by me)
- `PROJECT_ROOT = Path(__file__).resolve().parents[2]` (config.py → notes_mcp → src → project folder)
- `NOTES_DIR`, `DB_DIR`, `COLLECTION_NAME`, `CHUNK_SIZE = 800`, `CHUNK_OVERLAP = 100`
- Review notes: add spaces around `/`, add comments explaining the values, lowercase collection name.

### `ingest.py` — mostly done
- `read_pdf(path)` — written by me. Returns a list of `(page_number, text)`.
  Must call `page.extract_text()` **with brackets** and use `or ""` for image-only pages.
- `read_pptx(path)` — written by me. Returns a list of `(slide_number, text)`.
  **To fix:** join text from different shapes with `"\n"` (currently they get stuck together).
- `split_text(text, size, overlap)` — written by me, uses slicing. Works.
  **Optional fix:** stop when a chunk already reaches the end of the text
  (e.g. `"abcdefghij", 4, 1` currently gives a useless last chunk `'j'`).
- `main()` — **provided by Claude** at my request. Connects to Chroma, loops over
  `NOTES_DIR.rglob("*")`, picks the reader by `.suffix`, skips empty pages, splits text,
  and upserts each chunk with id + metadata. I need to fully understand it.
- Style to improve across files: snake_case names, docstrings.

### `server.py` — next (I will write it)
- `mcp = FastMCP("lecture-notes")`, connect to the same Chroma collection.
- Tool `search_notes(question, module="", n_results=5)`: `collection.query(query_texts=[question],
  n_results=..., where={"module": module} if module else None)`; results are lists of lists
  (`results["documents"][0]`, `results["metadatas"][0]`); return a list of dicts
  with module, file, page and text (use `zip`).
- Tool `list_modules()`: `collection.get(include=["metadatas"])`, unique module names, sorted.
- `if __name__ == "__main__": mcp.run()`
- ⚠️ **Never use `print()` in server.py** — it uses stdout to talk to the host and prints break it.

---

## 8. Next steps

1. Run `python src/notes_mcp/ingest.py` and check `chroma_db/` appears; test a query.
2. Write `server.py` myself; test with `mcp dev src/notes_mcp/server.py` (Inspector → Connect → Tools).
3. Connect to Claude Desktop (Settings → Developer → Edit Config) using full paths to
   `venv\Scripts\python.exe` and `server.py` (double backslashes in JSON), then restart the app.
   Or Claude Code: `claude mcp add lecture-notes -- "<venv python>" "<path to server.py>"`.
4. Tune chunk size if results are poor (delete `chroma_db/` and re-run ingest).
5. Write pytest tests (e.g. `split_text`, readers, search).
6. Write README: what it is, what MCP/RAG are (one line each), tools, how to run, screenshot.
7. Optional extras: `quiz_me(topic)` tool, `add_notes`, PowerPoint speaker notes, Docker.
8. Commit after each step with clear messages (small commits show my real process).
9. Add to CV and LinkedIn once it works.

Target: core server working within about a week; CV-ready by mid-December 2026.

---

## 9. CV line (once finished)

> **Lecture Notes MCP Server** | Python, MCP, ChromaDB, RAG
> Built an MCP server that lets Claude search my lecture notes (PDF and PowerPoint) using
> retrieval-augmented generation, returning relevant passages with module and page sources.

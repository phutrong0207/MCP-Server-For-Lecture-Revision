# Lecture Notes MCP Server

An **MCP server** that lets Claude search my university lecture notes (PDF and PowerPoint)
using **RAG**, and answer questions with the exact **module, file and page** they came from.

> *"Explain TCP's three-way handshake using my Computer Networks notes."*
> → Claude calls `search_notes`, gets the most relevant passages from my slides, and answers using them, with sources.

## Demo

**Asking about a module.** Claude calls `search_notes` and summarises COMP219 from my own slides:

![Claude Desktop using search_notes to explain what the COMP219 module is about](docs/demo-comp219.png)

**Behind the answer: the tool call.** Expanding the call shows the request Claude sent (`module` + `question`)
and the chunks the server returned. Each chunk has its source `module`, `file` and `page`:

![Expanded search_notes call showing the request and the first returned chunks with module, file and page](docs/demo-comp219-2.png)

![More chunks returned by search_notes, each with its module, file and page](docs/demo-comp219-3.png)

**Listing lecture notes.** Claude uses the server to list every COMP207 lecture file with its main topics:

![Claude Desktop using the lecture-notes server to list all COMP207 lecture notes](docs/demo-comp207.png)

**Tech:** Python · MCP (Model Context Protocol) · ChromaDB · pypdf · python-pptx

---

## Why

- A year of lecture notes is far too big to upload into every chat.
- Uploaded files only live in one conversation. This database is saved and reused.
- Only the most relevant chunks are sent to Claude, so answers are more focused and come with sources.

This is the same pattern companies use to give AI agents access to large document collections.

## Key ideas

- **MCP** is a standard way to connect an AI app (like Claude) to tools and data. The app starts
  this server, asks what tools it has, and calls them when the model decides they are useful.
- **RAG (Retrieval-Augmented Generation)** finds the most relevant pieces of your documents first,
  then gives them to the model to answer from.

## How it works

```
notes/<module>/*.pdf, *.pptx
        │
        ▼  ingest.py
  read text per page/slide → split into 800-char chunks (100-char overlap)
        │
        ▼
  ChromaDB (chroma_db/)  ← stores each chunk + its embedding + {module, file, page}
        │
        ▼  server.py (MCP, stdio)
  Claude ──search_notes("TCP handshake")──▶ most similar chunks with sources
```

1. **Ingest:** `ingest.py` reads every PDF and PPTX in `notes/`. The name of the subfolder
   becomes the **module** name. Text is split into overlapping chunks and saved to ChromaDB with
   `upsert`, so running it again updates chunks instead of duplicating them.
2. **Embed:** ChromaDB turns each chunk into an embedding with its built-in model.
3. **Search:** when Claude calls a tool, the server embeds the question and returns the
   chunks with the closest meaning.

## Tools

| Tool | What it does |
|---|---|
| `search_notes(question, module="", n_results=5)` | Returns the chunks most related to `question`, each with `text`, `module`, `file` and `page`. Pass `module` to search one module only. |
| `list_modules()` | Returns all module names in the database, sorted A to Z. |

## Project structure

```
├── notes/                 # lecture notes, one subfolder per module (not uploaded)
├── chroma_db/             # vector database, created by ingest.py (not uploaded)
├── src/notes_mcp/
│   ├── config.py          # paths, collection name, chunk size and overlap
│   ├── ingest.py          # read notes → split → save to ChromaDB
│   └── server.py          # MCP server with the tools
├── requirements.txt
└── README.md
```

`notes/` is not in the repo because the lecture slides belong to the university.

## Setup

Requires Python 3.10+ (developed on Windows with Python 3.13).

```powershell
git clone https://github.com/phutrong0207/MCP-Server-For-Lecture-Revision.git
cd MCP-Server-For-Lecture-Revision-main
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 1. Add your notes

Put your files in `notes/`, one folder per module:

```
notes/
├── COMP201/
│   ├── week1.pdf
│   └── week2.pptx
└── COMP211/
    └── lecture3.pdf
```

### 2. Build the database

```powershell
python src/notes_mcp/ingest.py
```

Run this again whenever you add new notes. To start fresh (e.g. after changing the chunk size in
`config.py`), delete `chroma_db/` and run it again.

### 3. Test the server (optional)

```powershell
mcp dev src/notes_mcp/server.py
```

This opens the MCP Inspector in your browser: **Connect → Tools** and try `list_modules`.

## Connect to Claude

Claude starts the server itself, so you only tell it **which Python** to use and **where `server.py` is**.
Use full paths. In JSON, write every `\` as `\\`.

### Claude Code

Create `.mcp.json` in the project folder:

```json
{
  "mcpServers": {
    "lecture-notes": {
      "command": "C:\\path\\to\\project\\venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\project\\src\\notes_mcp\\server.py"]
    }
  }
}
```

Or, if you have the Claude Code CLI:

```powershell
claude mcp add lecture-notes -- "<path to venv python>" "<path to server.py>"
```

Check with `/mcp` inside Claude Code.

### Claude Desktop

**Settings → Developer → Edit Config**, then add the same `"mcpServers"` block to
`claude_desktop_config.json` (as a key in the existing top-level object, not a second `{ }`).
Fully quit Claude Desktop from the system tray and reopen it.

### Try it

- *"What modules are in my lecture notes?"*
- *"Using my COMP211 notes, explain how TCP's three-way handshake works."*

## Troubleshooting

| Problem | Fix |
|---|---|
| "Connection closed" / server failed | Run `venv\Scripts\python.exe src\notes_mcp\server.py` yourself to see the error. Usually a missing library, i.e. the wrong Python in the config. |
| Search returns nothing | Run `ingest.py` first, and check `chroma_db/` exists. |
| Server breaks after editing | Never use `print()` in `server.py`: stdout is used to talk to Claude. |
| Claude Desktop logs | `%APPDATA%\Claude\logs\mcp-server-lecture-notes.log` |

## Design decisions

| Decision | Choice | Reason |
|---|---|---|
| Vector database | ChromaDB (local, persistent) | Free, simple, creates embeddings automatically |
| Chunk size | 800 characters | A few paragraphs: enough context, still focused |
| Chunk overlap | 100 characters | A sentence cut at a boundary still appears whole in one chunk |
| Chunk id | `module-file-p{page}-c{chunk}` | Unique even if two modules have a file with the same name |
| Saving | `upsert` | Re-running ingest updates instead of duplicating |
| Transport | stdio | Runs locally; no network or API keys needed |

## Next steps

### New tools

- [ ] `get_lecture(file, module="")`: read the full text of one lecture in page order, e.g. to summarise it
- [ ] `get_pages(file, start, end, module="")`: read a range of pages, to see the context around a search result
- [ ] `list_files(module)`: list every file in a module (lectures, exams, coursework, textbooks) with its lecture number
- [ ] `list_lectures(module)`: list only the lectures, in order, for questions like *"what was the latest lecture?"*
- [ ] `quiz_me(topic)`: generate revision questions

### Better `search_notes`

- [ ] **Hybrid search:** combine meaning search with exact-word (BM25) search, so exact terms like "2PL" are found too
- [ ] **A match score (0 to 1)** on each result, so Claude can ignore weak matches
- [ ] **More filters:** `first_lecture` / `last_lecture`, slide `title`, and `since` (file date)
- [ ] **More metadata per chunk:** slide title, lecture number and file date

### Other

- [ ] pytest tests for `split_text`, the readers and search
- [ ] Include PowerPoint speaker notes and tables
- [ ] Clear error messages Claude can act on (e.g. "No file called X, use list_files to get the exact name")

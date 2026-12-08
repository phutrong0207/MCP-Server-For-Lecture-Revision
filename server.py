"""MCP server that lets Claude search my lecture notes stored in ChromaDB.

Run ingest.py first so the database has data.
Test with:  mcp dev src/notes_mcp/server.py
Warning: never use print() here. stdout is used to talk to the host app.
"""

from mcp.server.mcpserver import MCPServer   # class that creates an MCP server
import chromadb                              # vector database
import config                                # my settings (paths, collection name)

# The MCP server. "lecture-notes" is the name the host app (Claude) sees.
mcp = MCPServer("lecture-notes")
# Connection to the same database folder that ingest.py saved to.
client = chromadb.PersistentClient(path=str(config.DB_DIR))
# The collection (like a table) that holds all the chunks.
collection = client.get_or_create_collection(config.COLLECTION_NAME)


# @mcp.tool() registers the function as a tool. Claude reads its name,
# type hints and docstring to decide when and how to call it.
@mcp.tool()
def search_notes(question: str, module: str = "", n_results: int = 5) -> list[dict]:
    """Search my lecture notes for the chunks most related to a question.

    question: what to search for.
    module: optional module name to search only that module (see list_modules). Empty = all modules.
    n_results: how many chunks to return.
    Returns a list of dicts with the chunk text and its module, file and page.
    """
    # Chroma filter: only keep chunks whose metadata "module" equals `module`.
    moduleFilter = {
        "module" : module
    }
    # Find the chunks with meaning closest to the question.
    # If module is empty, use no filter (where=None) and search all modules.
    results = collection.query(query_texts=[question], n_results=n_results, where = moduleFilter if moduleFilter["module"] else None)
    chunkListDetail = []                # list of results to return to Claude
    # Results are lists of lists (one inner list per question), so take [0] for our one question.
    for chunk, metadata in zip(results["documents"][0], results["metadatas"][0]):
        # chunk = text of one chunk, metadata = {"module": ..., "file": ..., "page": ...}
        metadataDict = {
            "text" : chunk
        }
        # Copy module, file and page into the same dict as the text.
        for key, value in metadata.items():
            metadataDict[key] = value
        chunkListDetail.append(metadataDict)
    return chunkListDetail

@mcp.tool()
def list_modules() -> list[str]:
    """List the names of all modules in my lecture notes, sorted A to Z."""
    names = set()                       # a set keeps each module name only once
    results = collection.get(include=["metadatas"])   # metadata of every chunk (no text)
    for metadata in results["metadatas"]:
        names.add(metadata["module"])
    return sorted(names)

# Start the server (stdio transport) only when this file is run directly.
if __name__ == "__main__":
    mcp.run()

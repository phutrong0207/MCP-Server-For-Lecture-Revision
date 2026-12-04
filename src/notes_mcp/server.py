from mcp.server.mcpserver import MCPServer
import chromadb
import config

mcp = MCPServer("lecture-notes")
client = chromadb.PersistentClient(path=str(config.DB_DIR))
collection = client.get_or_create_collection(config.COLLECTION_NAME)


@mcp.tool()
def search_notes(question: str, module: str = "", n_results: int = 5) -> list[dict]:
    moduleFilter = {
        "module" : module
    }
    results = collection.query(query_texts=[question], n_results=n_results, where = moduleFilter if moduleFilter["module"] else None)
    chunkListDetail = []
    for chunk, metadata in zip(results["documents"][0], results["metadatas"][0]):
        metadataDict = {
            "text" : chunk
        }
        for key, value in metadata.items():
            metadataDict[key] = value
        chunkListDetail.append(metadataDict)
    return chunkListDetail

@mcp.tool()
def list_modules() -> list[str]:
    names = set()
    results = collection.get(include=["metadatas"])
    for metadata in results["metadatas"]:
        names.add(metadata["module"])
    return sorted(names)

if __name__ == "__main__":
    mcp.run()
from langchain_core.tools import tool

# Minimal agentic foundation: deterministic tool wrappers around existing RAG services.
# This keeps behavior reliable while exposing clear tool boundaries for future LangChain agents.


def build_course_tools(*, rag_service, db, conversation, user_id, notebook_title: str):
    @tool("search_course_materials")
    def search_course_materials(query: str) -> str:
        """Retrieve relevant chunks from the current course materials for a question."""
        # Use the existing retrieval path by asking the RAG service to answer in grounded mode.
        msg = rag_service.teach(db, conversation, user_id, query, "chat")
        return msg.message_content or ""

    @tool("get_course_information")
    def get_course_information(_: str = "") -> str:
        """Return basic information about the current course/notebook context."""
        return f"Course: {notebook_title}"

    return [search_course_materials, get_course_information]

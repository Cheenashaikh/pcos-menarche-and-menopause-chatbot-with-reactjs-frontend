

from model import model
from state import stateChatbot
from langgraph.prebuilt import ToolNode
from langchain_community.tools import DuckDuckGoSearchResults
from test import chain

search = DuckDuckGoSearchResults(output_format="list")
tools = [search]
model_with_tools = model.bind_tools(tools)
tools_node = ToolNode(tools)


def chat_node(state: stateChatbot):
    user_message = state["messages"][-1].content
    response_data = chain(user_message)

    # --- Extract text safely from AIMessage / dict / str ---
    if hasattr(response_data, "content"):  # AIMessage object
        answer_text = str(response_data.content)
        sources = []
    elif isinstance(response_data, dict):
        answer_text = str(response_data.get("answer", ""))
        sources = response_data.get("sources", [])
    else:
        answer_text = str(response_data)
        sources = []

    # --- Detect if we need web search ---
    text_lower = answer_text.lower()
    needs_search = (
        "i will perform a web search" in text_lower
        or "no specific information" in text_lower
        or len(answer_text.strip()) < 100
    )

    if needs_search:
        # Perform DuckDuckGo search
        web_results = search.run(user_message)

        # --- Parse web results safely ---
        if isinstance(web_results, list):
            search_context = "\n".join(
                [f"{r.get('title', '')}: {r.get('link', '')}" for r in web_results if isinstance(r, dict)]
            )
        else:
            search_context = str(web_results)

        # Ask model again using search results
        refined_prompt = (
            f"Based on the following latest web results, answer accurately:\n\n"
            f"{search_context}\n\nQuestion: {user_message}"
        )

        web_response = chain(refined_prompt)

        # Extract text again safely
        if hasattr(web_response, "content"):
            answer_text = str(web_response.content)
        elif isinstance(web_response, dict):
            answer_text = str(web_response.get("answer", ""))
        else:
            answer_text = str(web_response)

        sources = [
            r.get("link", "") for r in web_results if isinstance(r, dict) and "link" in r
        ]

    # --- Combine final message ---
    sources_text = (
        "\n\n**Sources:**\n" + "\n".join([f"- {src}" for src in sources if src])
        if sources else ""
    )

    # ✅ Always convert to string before stripping
    full_response = f"{str(answer_text).strip()}{sources_text}"

    return {
        "messages": [
            {
                "role": "assistant",
                "content": full_response,
            }
        ]
    }

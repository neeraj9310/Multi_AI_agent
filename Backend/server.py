import json
import os
import traceback

from flask import Flask, Response, request, send_from_directory

from agents import build_reader_agent, build_search_agent, writer_chain, critic_chain

app = Flask(__name__)

# Frontend directory path (works both locally and on Render)
FRONTEND_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "Frontend"
)


def sse(payload: dict) -> str:
    """Format one Server-Sent Event."""
    return f"data: {json.dumps(payload)}\n\n"


def run_pipeline_stream(topic: str):
    """Same steps as pipeline.py, but yields progress after every step."""
    try:
        # Step 1 - search agent
        yield sse({"type": "stage", "stage": "search", "status": "running"})
        search_agent = build_search_agent()
        search_result = search_agent.invoke({
            "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
        })
        search_results = search_result["messages"][-1].content
        yield sse({"type": "result", "stage": "search", "content": search_results})

        # Step 2 - reader agent
        yield sse({"type": "stage", "stage": "reader", "status": "running"})
        reader_agent = build_reader_agent()
        reader_result = reader_agent.invoke({
            "messages": [("user",
                f"Based on the following search results about '{topic}', "
                f"pick the most relevant URL and scrape it for deeper content.\n\n"
                f"Search Results:\n{search_results[:800]}"
            )]
        })
        scraped_content = reader_result["messages"][-1].content
        yield sse({"type": "result", "stage": "reader", "content": scraped_content})

        # Step 3 - writer chain
        yield sse({"type": "stage", "stage": "writer", "status": "running"})
        research_combined = (
            f"SEARCH RESULTS : \n {search_results} \n\n"
            f"DETAILED SCRAPED CONTENT : \n {scraped_content}"
        )
        report = writer_chain.invoke({"topic": topic, "research": research_combined})
        yield sse({"type": "result", "stage": "writer", "content": report})

        # Step 4 - critic chain
        yield sse({"type": "stage", "stage": "critic", "status": "running"})
        feedback = critic_chain.invoke({"report": report})
        yield sse({"type": "result", "stage": "critic", "content": feedback})

        yield sse({"type": "done"})
    except Exception as exc:
        traceback.print_exc()
        yield sse({"type": "error", "message": f"{type(exc).__name__}: {exc}"})


@app.get("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.get("/api/research")
def research():
    topic = (request.args.get("topic") or "").strip()
    if not topic:
        return {"error": "Missing topic"}, 400
    return Response(
        run_pipeline_stream(topic),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


if __name__ == "__main__":
    # threaded=True lets the page keep its stream open while you use other tabs
    # Use PORT env var for Render/Heroku, default to 5000 locally
    port = int(os.environ.get("PORT", 5000))
    # Bind to 0.0.0.0 for production (Render), 127.0.0.1 for local dev
    host = "0.0.0.0" if os.environ.get("PORT") else "127.0.0.1"
    app.run(host=host, port=port, debug=False, threaded=True)

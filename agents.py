import os
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

# Robust auto-loading of .env relative to the location of this file
current_dir = os.path.dirname(os.path.abspath(__file__))
for env_path in [os.path.join(current_dir, ".env"), os.path.join(current_dir, "..", ".env")]:
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    os.environ[key.strip()] = val.strip().strip("'\"")

# Align Gemini keys so LangChain detects either GOOGLE_API_KEY or GEMINI_API_KEY
if "GEMINI_API_KEY" in os.environ and "GOOGLE_API_KEY" not in os.environ:
    os.environ["GOOGLE_API_KEY"] = os.environ["GEMINI_API_KEY"]


class SummarizerAgents:
    def __init__(self, model_name: str = "gemini-2.0-flash-lite", temperature: float = 0.2):
        self.llm = ChatGoogleGenerativeAI(

            model=model_name,
            temperature=temperature,
            streaming=True
        )

    async def analyst_node(self, state):
        """Filters webpage clutter and establishes a structural outline."""
        prompt = [
            SystemMessage(content=(
                "You are a web parsing intelligence agent. Strip navigation clutter, boilerplate footer text, "
                "and ads. Provide a crisp, structured structural map containing the primary core themes."
            )),
            HumanMessage(content=f"Source Web Content:\n{state['source_text'][:10000]}")
        ]
        response = await self.llm.ainvoke(prompt)
        return {"blueprint": response.content, "iteration_count": 0}

    async def writer_node(self, state):
        """Produces the final executive brief. Handles feedback loop modifications."""
        feedback = f"\n\nAdjust your response based on this critique: {state.get('critique_notes', '')}" if state.get("critique_notes") else ""
        
        prompt = [
            SystemMessage(content=(
                "You are an Executive Editorial Writer. Build a polished, magazine-standard summary from the structural map. "
                "Use clean Markdown headings (###), bold crucial phrases, and bullet points. Do not mention blueprints or feedback."
            )),
            HumanMessage(content=f"Structural Map:\n{state['blueprint']}\n\nFull Context:\n{state['source_text'][:10000]}{feedback}")
        ]
        response = await self.llm.ainvoke(prompt, config={"tags": ["writer_llm_stream"]})
        return {"summary": response.content, "iteration_count": state.get("iteration_count", 0) + 1}

    async def critiquer_node(self, state):
        """Automated QA. Inspects output completeness against source texts."""
        prompt = [
            SystemMessage(content=(
                "You are a senior proofreader. Compare the summary with the source text. "
                "If key insights or numbers are missing, reply with specific guidance. "
                "If it is acceptable and accurate, reply exactly with the single word: 'APPROVED'."
            )),
            HumanMessage(content=f"Source Context:\n{state['source_text'][:4000]}\n\nDraft Summary:\n{state['summary']}")
        ]
        response = await self.llm.ainvoke(prompt)
        return {"critique_notes": response.content}

    async def recommender_node(self, state):
        """Generates 2-3 recommended topics for further learning based on the summary/source."""
        prompt = [
            SystemMessage(content=(
                "You are an educational advisor. Based on the webpage summary and context, "
                "suggest exactly 2 to 3 specific topics or questions that the user should explore next to gain deeper knowledge. "
                "Return the topics as a simple list, one per line, starting with a bullet point '- '. "
                "Keep each topic short (under 10 words)."
            )),
            HumanMessage(content=f"Summary:\n{state['summary']}\n\nSource Text Snippet:\n{state['source_text'][:4000]}")
        ]
        response = await self.llm.ainvoke(prompt)
        topics = []
        for line in response.content.split("\n"):
            line = line.strip()
            if line.startswith("-") or line.startswith("*"):
                topic = line.lstrip("-* ").strip()
                if topic:
                    topics.append(topic)
        if not topics:
            topics = ["Explore related concepts", "Key background history", "Future implications"]
        return {"recommendations": topics[:3]}


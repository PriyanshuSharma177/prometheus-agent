"""
PROMETHEUS — LangGraph Workflow

Wires the individual agents into a directed graph. Each agent reads the
shared PrometheusState, does its work, and writes its outputs back.

Current state (Week 9):
    ENTRY → error_parser → code_traversal → END

Will grow over Weeks 10–11:
    ENTRY → error_parser → code_traversal → git_history
          → similar_incidents → fix_suggestion → postmortem_writer → END
"""
import time
from typing import Optional

from langgraph.graph import StateGraph, END

from agents.state import PrometheusState
from agents.error_parser_agent import make_error_parser_agent
from agents.code_traversal_agent import make_code_traversal_agent
from agents.git_history_agent import make_git_history_agent
from agents.similar_incidents_agent import make_similar_incidents_agent
from agents.fix_suggestion_agent import make_fix_suggestion_agent
from agents.postmortem_writer_agent import make_postmortem_writer_agent


class PrometheusWorkflow:
    """Builds and runs the agent graph."""

    def __init__(self,
                 code_retriever=None,
                 git_retriever=None,
                 postmortem_retriever=None,
                 stackoverflow_retriever=None,
                 llm=None):
        self.code_retriever = code_retriever
        self.git_retriever = git_retriever
        self.postmortem_retriever = postmortem_retriever
        self.stackoverflow_retriever = stackoverflow_retriever
        self.llm = llm
        self._compiled = None

    def build(self):
        """Construct the StateGraph with all 6 agents."""
        graph = StateGraph(PrometheusState)

        # ---- Agent 1: Error Parser ----
        graph.add_node(
            "error_parser",
            make_error_parser_agent(llm=self.llm),
        )

        # ---- Agent 2: Code Traversal ----
        graph.add_node(
            "code_traversal",
            make_code_traversal_agent(
                code_retriever=self.code_retriever,
                llm=self.llm,
            ),
        )

        # ---- Agent 3: Git History ----
        graph.add_node(
            "git_history",
            make_git_history_agent(
                git_retriever=self.git_retriever,
                llm=self.llm,
            ),
        )

        # ---- Agent 4: Similar Incidents ----
        graph.add_node(
            "similar_incidents",
            make_similar_incidents_agent(
                postmortem_retriever=self.postmortem_retriever,
                stackoverflow_retriever=self.stackoverflow_retriever,
                llm=self.llm,
            ),
        )

        # ---- Agent 5: Fix Suggestion ----
        graph.add_node(
            "fix_suggestion",
            make_fix_suggestion_agent(llm=self.llm),
        )

        # ---- Agent 6: Postmortem Writer ----
        graph.add_node(
            "postmortem_writer",
            make_postmortem_writer_agent(llm=self.llm),
        )

        # ---- Edges (linear pipeline) ----
        graph.set_entry_point("error_parser")
        graph.add_edge("error_parser", "code_traversal")
        graph.add_edge("code_traversal", "git_history")
        graph.add_edge("git_history", "similar_incidents")
        graph.add_edge("similar_incidents", "fix_suggestion")
        graph.add_edge("fix_suggestion", "postmortem_writer")
        graph.add_edge("postmortem_writer", END)

        self._compiled = graph.compile()
        return self._compiled

    def run(self,
            error_text: str = "",
            image_bytes: Optional[bytes] = None,
            incident_time: Optional[int] = None,
            use_ocr: bool = True,
            use_vision: bool = False,
            hours_back: float = 72) -> dict:
        """Execute the workflow end to end."""
        if self._compiled is None:
            self.build()

        initial_state: PrometheusState = {
            "raw_error_text": error_text or "",
            "image_bytes": image_bytes,
            "incident_time": int(incident_time or time.time()),
            "hours_back": hours_back,
            "use_ocr": use_ocr,
            "use_vision": use_vision,
            "agent_log": [],
            "errors": [],
            "agent_outputs": {},
        }

        start = time.time()
        final_state = self._compiled.invoke(initial_state)
        final_state["_duration_seconds"] = round(time.time() - start, 2)
        return final_state

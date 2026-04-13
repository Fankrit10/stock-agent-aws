"""LangGraph ReAct agent implementation."""
from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.graph.message import add_messages
from .llm import get_llm
from .tools.langchain_tools import LANGCHAIN_TOOLS
from .config import config
import logging

logger = logging.getLogger(__name__)

# Define the agent state
class AgentState(TypedDict):
    """State of the agent."""
    messages: Annotated[Sequence[BaseMessage], add_messages]
    iterations: int

def should_continue(state: AgentState) -> str:
    """
    Determine if the agent should continue or end.
    
    Args:
        state: Current agent state
        
    Returns:
        "tools" if should use tools, "end" if should finish
    """
    messages = state["messages"]
    last_message = messages[-1]
    iterations = state.get("iterations", 0)
    
    # Check max iterations
    if iterations >= config.max_iterations:
        logger.warning(f"Max iterations ({config.max_iterations}) reached")
        return "end"
    
    # If the LLM makes a tool call, route to tools
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    
    # Otherwise, end
    return "end"

def call_model(state: AgentState) -> AgentState:
    """
    Call the LLM with the current state.
    
    Args:
        state: Current agent state
        
    Returns:
        Updated state with LLM response
    """
    messages = state["messages"]
    iterations = state.get("iterations", 0)
    
    logger.info(f"Calling LLM (iteration {iterations + 1})")
    
    # Get LLM with tools
    llm = get_llm(streaming=False)
    llm_with_tools = llm.bind_tools(LANGCHAIN_TOOLS)
    
    # Call LLM
    response = llm_with_tools.invoke(messages)
    
    # Update state
    return {
        "messages": [response],
        "iterations": iterations + 1
    }

def create_agent_graph():
    """
    Create the LangGraph ReAct agent.
    
    Returns:
        Compiled LangGraph
    """
    # Create the graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("agent", call_model)
    workflow.add_node("tools", ToolNode(LANGCHAIN_TOOLS))
    
    # Set entry point
    workflow.set_entry_point("agent")
    
    # Add conditional edges
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "end": END
        }
    )
    
    # Add edge from tools back to agent
    workflow.add_edge("tools", "agent")
    
    # Compile the graph
    app = workflow.compile()
    
    logger.info("Agent graph created successfully")
    
    return app

# Create global agent instance
agent_graph = create_agent_graph()

async def run_agent(query: str, stream: bool = True):
    """
    Run the agent with a query.
    
    Args:
        query: User query
        stream: Enable streaming
        
    Yields:
        Agent events if streaming, otherwise returns final result
    """
    initial_state = {
        "messages": [HumanMessage(content=query)],
        "iterations": 0
    }
    
    if stream:
        # Stream events
        async for event in agent_graph.astream(initial_state, stream_mode="values"):
            yield event
    else:
        # Run without streaming
        result = await agent_graph.ainvoke(initial_state)
        yield result

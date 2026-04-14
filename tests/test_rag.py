"""
Test suite for RAG functionality.
"""
import asyncio
from agent.graph import create_agent_graph
from agent.config import AgentConfig

async def test_rag_queries():
    """Test agent with RAG queries."""
    
    # Test queries from requirements
    queries = [
        "What is the total amount of office space Amazon owned in North America in 2024?",
        "I'm researching AMZN give me the current price and any relevant information about their AI business",
        "What were Amazon's Q3 2025 earnings?",
        "Tell me about Amazon's AWS revenue growth",
    ]
    
    print("=" * 60)
    print("RAG Test Suite")
    print("=" * 60)
    print()
    
    # Create agent
    config = AgentConfig()
    graph = create_agent_graph()
    
    results = []
    
    for i, query in enumerate(queries, 1):
        print(f"Test {i}/{len(queries)}")
        print("=" * 60)
        print(f"Query: {query}")
        print("-" * 60)
        
        try:
            # Run agent
            state = {"messages": [("user", query)]}
            
            final_state = None
            iteration = 0

            # stream_mode="values" yields the full state after each node;
            # the last emitted event IS the final state — no "__end__" key.
            async for event in graph.astream(state, stream_mode="values"):
                iteration += 1
                final_state = event  # keep overwriting; last one = final
            
            # Get response
            if final_state and final_state["messages"]:
                last_message = final_state["messages"][-1]
                response = last_message.content if hasattr(last_message, 'content') else str(last_message)
                
                print(f"\nResponse ({iteration} iterations):")
                print("-" * 60)
                print(response[:500] + ("..." if len(response) > 500 else ""))
                print()
                
                # Check if RAG tool was used
                used_rag = False
                for msg in final_state["messages"]:
                    if hasattr(msg, 'tool_calls') and msg.tool_calls:
                        for tool_call in msg.tool_calls:
                            if 'search_financial_documents' in tool_call.get('name', ''):
                                used_rag = True
                                break
                
                status = "✓ PASSED"
                if used_rag:
                    status += " (used RAG)"
                
                results.append({
                    "query": query,
                    "status": "passed",
                    "used_rag": used_rag,
                    "iterations": iteration
                })
                
                print(status)
                
            else:
                print("✗ FAILED: No response")
                results.append({
                    "query": query,
                    "status": "failed",
                    "used_rag": False,
                    "iterations": iteration
                })
        
        except Exception as e:
            print(f"✗ FAILED: {e}")
            results.append({
                "query": query,
                "status": "error",
                "error": str(e)
            })
        
        print()
    
    # Summary
    print("=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(1 for r in results if r["status"] == "passed")
    used_rag = sum(1 for r in results if r.get("used_rag", False))
    
    for i, result in enumerate(results, 1):
        status_icon = "✓" if result["status"] == "passed" else "✗"
        rag_icon = "📚" if result.get("used_rag", False) else ""
        print(f"{status_icon} Test {i}: {result['status'].upper()} {rag_icon}")
    
    print()
    print(f"Passed: {passed}/{len(queries)}")
    print(f"Used RAG: {used_rag}/{len(queries)}")
    print()
    
    if passed == len(queries):
        print("✅ ALL TESTS PASSED!")
    else:
        print("⚠️  Some tests failed")
    
    return passed == len(queries)

if __name__ == "__main__":
    success = asyncio.run(test_rag_queries())
    exit(0 if success else 1)

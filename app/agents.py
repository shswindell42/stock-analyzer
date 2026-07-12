import os
import logging
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agents")

# Global client cache
_project_client = None

def get_project_client():
    """Initializes and returns the AIProjectClient using Entra authentication."""
    global _project_client
    if _project_client is not None:
        return _project_client
        
    conn_str = os.environ.get("AZURE_AI_PROJECT_CONNECTION_STRING")
    if not conn_str:
        logger.warning("AZURE_AI_PROJECT_CONNECTION_STRING environment variable not set. Running in fallback mode.")
        return None
        
    try:
        credential = DefaultAzureCredential()
        _project_client = AIProjectClient(
            credential=credential,
            endpoint=conn_str
        )
        logger.info("Successfully initialized Azure AI Project Client.")
        return _project_client
    except Exception as e:
        logger.error(f"Error initializing Azure AI Project Client: {e}", exc_info=True)
        return None


def run_agent_workflow(client, agent, agent_version, user_message: str) -> str:
    """Executes a message thread on an agent and polls the run until completion."""
    chat_client = client.get_openai_client()

    response = chat_client.responses.create(
        input=[{ "role":"user", "content": user_message}],
        extra_body={"agent_reference": { "name": agent, "version": agent_version, "type": "agent_reference"}}
    )
    
    return response.output_text    
                

# --- Fallback Generators ---
def _generate_fallback_summary(ticker: str, metrics: dict) -> str:
    summary_signal = metrics.get("summary_signal", "HOLD")
    rsi_14 = metrics.get("rsi_14", 50.0)
    rsi_signal = metrics.get("rsi_signal", "NEUTRAL")
    sma_signal = metrics.get("sma_signal", "NEUTRAL")
    macd_signal_type = metrics.get("macd_signal_type", "NEUTRAL")
    
    return (
        f"[DEMO AI SUMMARY] Technical analysis for {ticker} shows an aggregate rating of {summary_signal}. "
        f"Momentum is currently {rsi_signal} with a 14-day RSI of {rsi_14:.1f}. "
        f"The Moving Average trend shows a {sma_signal} bias, while the MACD crossover indicators signal a "
        f"{macd_signal_type} sentiment. Overall, key momentum oscillators suggest a period of consolidation."
    )

def _generate_fallback_bull_bear(ticker: str, company_name: str) -> str:
    return (
        f"### Bull Case\n"
        f"* **Market Leadership**: {company_name} ({ticker}) maintains a strong competitive moat and dominant positioning in its core market.\n"
        f"* **Financial Health**: Robust balance sheet structure with healthy gross margins and cash reserves ready to finance expansion.\n"
        f"* **Growth Catalysts**: Emerging product adoption and scalable service ecosystem represent clear runway vectors.\n\n"
        f"### Bear Case\n"
        f"* **Valuation Headwinds**: Elevated price-to-earnings ratios price in high growth expectations, leaving little room for execution missteps.\n"
        f"* **Regulatory & Compliance Risks**: Escalating compliance requirements and global policy changes could press margins.\n"
        f"* **Competitive Pressures**: Rising competition from agile market entrants may trigger price compression dynamics."
    )

# --- Public API Functions ---
def get_indicator_summary(ticker: str, metrics: dict) -> str:
    """Gets technical signal summaries from Azure AI Agent service or fallbacks."""
    client = get_project_client()
    if not client:
        return _generate_fallback_summary(ticker, metrics)
        
    try:
        agent = "indicator-summarizer"
        agent_version = "2"        
        user_message = (
            f"Please summarize the technical indicators for ticker: {ticker}.\n"
            f"Summary Signal: {metrics.get('summary_signal')}\n"
            f"RSI(14): {metrics.get('rsi_14'):.2f} ({metrics.get('rsi_signal')})\n"
            f"SMA(20): {metrics.get('sma_20')}\n"
            f"SMA(50): {metrics.get('sma_50')} (SMA Crossover Signal: {metrics.get('sma_signal')})\n"
            f"MACD Line: {metrics.get('macd')}\n"
            f"MACD Signal: {metrics.get('macd_signal')}\n"
            f"MACD Hist: {metrics.get('macd_hist')} (MACD Signal: {metrics.get('macd_signal_type')})"
        )
        
        return run_agent_workflow(client, agent, agent_version, user_message)
    except Exception as e:
        logger.error(f"Error running indicator summarizer agent for {ticker}: {e}")
        return _generate_fallback_summary(ticker, metrics)

def get_bull_bear_case(ticker: str, company_name: str) -> str:
    """Gets bull and bear arguments from Azure AI Agent service or fallbacks."""
    client = get_project_client()
    if not client:
        return _generate_fallback_bull_bear(ticker, company_name)
        
    try:
        agent = "stock-researcher"        
        agent_version = "2"
        user_message = f"Please provide a bull and bear case for the stock {ticker} ({company_name}). Detail at least 3 strong bullet points for each case."
        
        return run_agent_workflow(client, agent, agent_version, user_message)
    except Exception as e:
        logger.error(f"Error running stock researcher agent for {ticker}: {e}")
        return _generate_fallback_bull_bear(ticker, company_name)

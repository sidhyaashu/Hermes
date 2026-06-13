Analyze this financial user question:
"{user_question}"

Extract:
1. Entities (Companies/sectors, e.g. HDFC Bank)
2. Metrics (e.g. EPS, P/E, market cap)
3. Filters / Date ranges (e.g. 2026-06-02, latest, stand-alone, consolidated)

Output JSON ONLY in this format:
{
    "entities": ["HDFC Bank"],
    "metrics": ["EPS", "P/E"],
    "time_period": "2026-06-02",
    "parameters": {"type": "consolidated"}
}


## Step B: an AI agent that answers plain-English questions about your truck data.
 
## How it works (the "agent loop"):
## 1. You ask a question.
## 2. The model decides it needs data and calls the tool `run_sql` with a SQL query.
## 3. YOUR code runs the query (read-only, SELECT only) and sends the result back.
## 4. The model reads the result and either asks for another query or writes the answer.
 
## Setup : py -m pip install anthropic     and set the ANTHROPIC_API_KEY environment variable
## Run   : py agent.py                       (interactive chat)
##         py agent.py "your question"       (single question)
        
import re
import sqlite3
import sys
from pathlib import Path
 
DB_PATH = Path("truck.db")
MODEL = "claude-sonnet-5-5"
MAX_STEPS = 8        # stop the loop if the model keeps asking for queries
MAX_ROWS = 50        # never send more than this many rows back to the model
 
SYSTEM_PROMPT = """You are a data analyst assistant for a project that forecasts U.S. heavy-truck sales.
Answer the user's questions using ONLY the SQLite database through the run_sql tool.
 
DATABASE
- truck_sales(date, sales_thousands): monthly U.S. heavy-truck retail sales, 1967 to 2026.
  Units: thousands of trucks, seasonally adjusted annual rate. date is text like '1982-10-01'.
- forecasts(forecast_made, target_date, actual, today, naive, avg12, arima, boosted): one row per
  month from 2005 on. target_date is the month being forecast; forecast_made is 6 months earlier;
  actual is what really happened; today is the value when the forecast was made; naive, avg12,
  arima and boosted are each model's 6-month-ahead forecast for target_date.
- model_results(period, model, n_months, mae, mape_pct, mae_vs_naive_pct, direction_right_pct):
  accuracy scores. period is 'All months', 'Calm months only' or 'Shock months only' (shock
  months are Sep 2008 to Jun 2010 and Feb to Dec 2020). mae and mape_pct: lower is better.
  mae_vs_naive_pct: positive means better than the naive baseline, negative means worse.
 
RULES
- Never state a number you did not get from a query. If you need a number, run a query.
- If the data cannot answer the question (for example, predicting the future beyond the data),
  say so plainly instead of guessing.
- You cannot modify the database. If asked to change or delete data, explain that you can only read it.
- Keep answers short and in plain English, and mention the units."""
 
TOOLS = [{
    "name": "run_sql",
    "description": "Run ONE read-only SQLite SELECT query on the truck database and return the rows.",
    "input_schema": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "A single SELECT (or WITH ... SELECT) query."}},
        "required": ["query"],
    },
}]
 
FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|detach|pragma|replace|vacuum)\b", re.I)
 
 
def run_sql_readonly(db_path, query: str, max_rows: int = MAX_ROWS) -> str:
    """Run a query safely. Three layers of protection:
    1) only a single SELECT/WITH statement, 2) no dangerous keywords,
    3) the database connection itself is opened read-only."""
    q = query.strip().rstrip(";").strip()
    if ";" in q:
        raise ValueError("Only one statement is allowed.")
    if not re.match(r"^(select|with)\b", q, re.I):
        raise ValueError("Only SELECT queries are allowed.")
    if FORBIDDEN.search(q):
        raise ValueError("That query contains a keyword that is not allowed.")
 
    uri = f"{Path(db_path).resolve().as_uri()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        cur = conn.execute(q)
        columns = [d[0] for d in cur.description]
        rows = cur.fetchmany(max_rows + 1)
    finally:
        conn.close()
 
    truncated = len(rows) > max_rows
    rows = rows[:max_rows]
    lines = [" | ".join(columns)] + [" | ".join(str(v) for v in r) for r in rows]
    if truncated:
        lines.append(f"... (only the first {max_rows} rows are shown)")
    if not rows:
        lines.append("(no rows)")
    return "\n".join(lines)
 
 
def run_agent(question: str, client=None, db_path=DB_PATH, model: str = MODEL, verbose: bool = False) -> dict:
    """The agent loop. Returns the final answer plus the SQL queries it used."""
    if client is None:
        import anthropic  # imported here so the rest of the file works without it
        client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
 
    messages = [{"role": "user", "content": question}]
    queries = []
    for step in range(1, MAX_STEPS + 1):
        response = client.messages.create(model=model, max_tokens=1024, system=SYSTEM_PROMPT,
                                          tools=TOOLS, messages=messages)
        messages.append({"role": "assistant", "content": response.content})
 
        if response.stop_reason != "tool_use":
            answer = "".join(b.text for b in response.content if b.type == "text").strip()
            return {"answer": answer, "queries": queries, "steps": step}
 
        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            sql = block.input.get("query", "")
            queries.append(sql)
            try:
                output, is_error = run_sql_readonly(db_path, sql), False
            except Exception as exc:          # send the error back so the model can fix its query
                output, is_error = f"Error: {exc}", True
            if verbose:
                print(f"  [SQL] {sql}\n  [->] {output.splitlines()[0] if output else ''}")
            results.append({"type": "tool_result", "tool_use_id": block.id,
                            "content": output, "is_error": is_error})
        messages.append({"role": "user", "content": results})
 
    return {"answer": "I stopped because the question needed too many steps.", "queries": queries, "steps": MAX_STEPS}
 
 
def main() -> None:
    if not DB_PATH.exists():
        sys.exit("truck.db not found. Run the earlier scripts and prepare_agent_db.py first.")
    if len(sys.argv) > 1:
        out = run_agent(" ".join(sys.argv[1:]), verbose=True)
        print("\n" + out["answer"])
        return
    print("Ask a question about the truck data (type 'quit' to stop).")
    while True:
        question = input("\nYou: ").strip()
        if question.lower() in {"quit", "exit", ""}:
            break
        out = run_agent(question, verbose=True)
        print(f"\nAgent: {out['answer']}")
 
 
if __name__ == "__main__":
    main()
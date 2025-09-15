"""
Simple Automation Script for ChatGPT Micro-Cap Trading

This script integrates with the existing trading_script.py to provide
automated LLM-based trading decisions.

Usage:
    python simple_automation.py --api-key YOUR_KEY
"""

import json
import os
import re
import argparse
from pathlib import Path
from textwrap import dedent
from typing import Dict, List, Any
import pandas as pd

# Import existing trading functions
from trading_script import (
    process_portfolio, daily_results, load_latest_portfolio_state,
    set_data_dir, PORTFOLIO_CSV, TRADE_LOG_CSV, last_trading_date
)

try:
    import openai
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


def generate_trading_prompt(portfolio_df: pd.DataFrame, cash: float, total_equity: float) -> str:
    """Generate a trading prompt with current portfolio data"""
    
    # Format holdings
    if portfolio_df.empty:
        holdings_text = "No current holdings"
    else:
        holdings_text = portfolio_df.to_string(index=False)
    
    # Get current date
    today = last_trading_date().date().isoformat()
    
    prompt = dedent(
        f"""
        You are a professional portfolio analyst tasked with managing a live micro-cap equity portfolio.
        Use the latest data below (as of {today}) to determine the best course of action.

        [ Holdings ]
        {holdings_text}

        [ Snapshot ]
        Cash Available: ${cash:,.2f}
        Total Equity: ${total_equity:,.2f}

        Trading Constraints:
        - Deploy only the ${cash:,.2f} cash shown here. Do not assume margin or additional capital.
        - Focus on readily tradable U.S.-listed micro-cap stocks (market cap under $300M when initiating positions).
        - Long-only exposure with full-share orders. Options, derivatives, leverage, and shorting are disallowed.
        - Apply prudent position sizing and specify stop-loss levels on every new or adjusted long position.
        - You may hold, trim, add, exit, or open new positions, provided the above rules are satisfied.

        Tasks:
        1. Deliver a concise market and portfolio analysis that justifies your decisions.
        2. Recommend actionable trades or explicitly state that no trades are advised.
        3. Ensure each recommendation respects liquidity and risk management best practices.

        Response formatting requirements:
        - Reply with valid JSON only; no narrative outside of the JSON object.
        - Use the exact schema below and provide numeric values for price, shares, stop_loss, and confidence.
        - Include stop_loss for buy actions (set to null if truly not applicable). For sell or hold actions, stop_loss may be null.
        - If no trades are recommended, return an empty array for "trades".

        {{
            "analysis": "Brief market analysis",
            "trades": [
                {{
                    "action": "buy",
                    "ticker": "SYMBOL",
                    "shares": 100,
                    "price": 25.50,
                    "stop_loss": 20.00,
                    "reason": "Brief rationale"
                }}
            ],
            "confidence": 0.8
        }}

        Output only the JSON object. Do not include markdown, explanations, or commentary outside the JSON structure.
        """
    )
    
    return prompt


def call_openai_api(prompt: str, api_key: str, model: str = "gpt-4") -> str:
    """Call OpenAI API and return response"""
    if not HAS_OPENAI:
        raise ImportError("openai package not installed. Run: pip install openai")
    
    client = openai.OpenAI(api_key=api_key)
    
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a professional portfolio analyst. Always respond with valid JSON in the exact format requested."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=1500
        )
        return response.choices[0].message.content
    except Exception as e:
        return f'{{"error": "API call failed: {e}"}}'


def parse_llm_response(response: str) -> Dict[str, Any]:
    """Parse LLM response and extract trading decisions"""
    try:
        # Try to extract JSON from response
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            json_str = json_match.group()
            return json.loads(json_str)
        else:
            return json.loads(response)
    except json.JSONDecodeError as e:
        print(f"Failed to parse LLM response: {e}")
        print(f"Raw response: {response}")
        return {"error": "Failed to parse response", "raw_response": response}


def execute_automated_trades(trades: List[Dict[str, Any]], portfolio_df: pd.DataFrame, cash: float) -> tuple[pd.DataFrame, float]:
    """Execute trades recommended by LLM"""
    
    print(f"\n=== Executing {len(trades)} LLM-recommended trades ===")
    
    for trade in trades:
        action = trade.get('action', '').lower()
        ticker = trade.get('ticker', '').upper()
        shares = float(trade.get('shares', 0))
        price = float(trade.get('price', 0))
        stop_loss = float(trade.get('stop_loss', 0))
        reason = trade.get('reason', 'LLM recommendation')
        
        if action == 'buy':
            if shares > 0 and price > 0 and ticker:
                cost = shares * price
                if cost <= cash:
                    print(f"BUY: {shares} shares of {ticker} at ${price:.2f} (stop: ${stop_loss:.2f}) - {reason}")
                    # Here you would call the actual buy function from trading_script
                    # For now, just simulate the trade
                    cash -= cost
                    print(f"  Simulated: Cash reduced by ${cost:.2f}, new balance: ${cash:.2f}")
                else:
                    print(f"BUY REJECTED: {ticker} - Insufficient cash (need ${cost:.2f}, have ${cash:.2f})")
            else:
                print(f"INVALID BUY ORDER: {trade}")
        
        elif action == 'sell':
            if shares > 0 and price > 0 and ticker:
                proceeds = shares * price
                print(f"SELL: {shares} shares of {ticker} at ${price:.2f} - {reason}")
                # Here you would call the actual sell function from trading_script
                # For now, just simulate the trade
                cash += proceeds
                print(f"  Simulated: Cash increased by ${proceeds:.2f}, new balance: ${cash:.2f}")
            else:
                print(f"INVALID SELL ORDER: {trade}")
        
        elif action == 'hold':
            print(f"HOLD: {ticker} - {reason}")
        
        else:
            print(f"UNKNOWN ACTION: {action} for {ticker}")
    
    return portfolio_df, cash


def run_automated_trading(api_key: str, model: str = "gpt-4", data_dir: str = "Start Your Own", dry_run: bool = False):
    """Run the automated trading process"""
    
    print("=== Automated Trading System ===")
    
    # Set up data directory
    data_path = Path(data_dir)
    set_data_dir(data_path)
    
    # Load current portfolio
    portfolio_file = data_path / "chatgpt_portfolio_update.csv"
    if portfolio_file.exists():
        portfolio_df, cash = load_latest_portfolio_state(str(portfolio_file))
    else:
        portfolio_df = pd.DataFrame(columns=["ticker", "shares", "stop_loss", "buy_price", "cost_basis"])
        cash = 10000.0  # Default starting cash
    
    # Calculate total equity (simplified)
    total_value = portfolio_df['cost_basis'].sum() if not portfolio_df.empty and 'cost_basis' in portfolio_df.columns else 0.0
    total_equity = cash + total_value
    
    print(f"Portfolio loaded: ${cash:,.2f} cash, ${total_equity:,.2f} total equity")
    
    # Generate prompt
    prompt = generate_trading_prompt(portfolio_df, cash, total_equity)
    print(f"\nGenerated prompt ({len(prompt)} characters)")
    
    # Call LLM
    print("Calling LLM for trading recommendations...")
    response = call_openai_api(prompt, api_key, model)
    print(f"Received response ({len(response)} characters)")
    
    # Parse response
    parsed_response = parse_llm_response(response)
    
    if "error" in parsed_response:
        print(f"Error: {parsed_response['error']}")
        return
    
    # Display analysis
    analysis = parsed_response.get('analysis', 'No analysis provided')
    confidence = parsed_response.get('confidence', 0.0)
    trades = parsed_response.get('trades', [])
    
    print(f"\n=== LLM Analysis ===")
    print(f"Analysis: {analysis}")
    print(f"Confidence: {confidence:.1%}")
    print(f"Recommended trades: {len(trades)}")
    
    # Execute trades
    if trades and not dry_run:
        portfolio_df, cash = execute_automated_trades(trades, portfolio_df, cash)
    elif trades and dry_run:
        print(f"\n=== DRY RUN - Would execute {len(trades)} trades ===")
        for trade in trades:
            print(f"  {trade.get('action', 'unknown').upper()}: {trade.get('shares', 0)} shares of {trade.get('ticker', 'unknown')} at ${trade.get('price', 0):.2f}")
    else:
        print("No trades recommended")
    
    # Save the LLM response for review
    response_file = data_path / "llm_responses.jsonl"
    with open(response_file, "a") as f:
        f.write(json.dumps({
            "timestamp": pd.Timestamp.now().isoformat(),
            "response": parsed_response,
            "raw_response": response
        }) + "\n")
    
    print(f"\n=== Analysis Complete ===")
    print(f"Response saved to: {response_file}")


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="Simple Automated Trading")
    parser.add_argument("--api-key", help="OpenAI API key (or set OPENAI_API_KEY env var)")
    parser.add_argument("--model", default="gpt-4", help="OpenAI model to use")
    parser.add_argument("--data-dir", default="Start Your Own", help="Data directory")
    parser.add_argument("--dry-run", action="store_true", help="Don't execute trades, just show recommendations")
    
    args = parser.parse_args()
    
    # Get API key
    api_key = args.api_key or os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Error: OpenAI API key required. Set OPENAI_API_KEY env var or use --api-key")
        return
    
    # Run automated trading
    run_automated_trading(
        api_key=api_key,
        model=args.model,
        data_dir=args.data_dir,
        dry_run=args.dry_run
    )


if __name__ == "__main__":
    main()